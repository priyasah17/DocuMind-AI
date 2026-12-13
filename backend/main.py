
import asyncio
import shutil
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from uuid import uuid4, UUID

import pymupdf
from fastapi import (
    FastAPI,
    UploadFile,
    File,
    HTTPException,
    Header,
    Depends,
)
from pydantic import BaseModel

from backend.services.pdf_service import extract_text_from_pdf
from backend.services.chunk_service import chunk_pages
from backend.services.vector_service import create_vector_store
from backend.services.search_service import search_documents
from backend.services.llm_service import generate_answer

from backend.services.session_service import (
    create_session_token,
    verify_session_token,
)

from backend.services.document_access import (
    initialize_database,
    register_document,
    verify_document_access,
    get_session_documents,
    remove_document_metadata,
    get_expired_documents,
)


# --------------------------------------------------
# Paths and configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

UPLOAD_DIR = BASE_DIR / "data" / "uploads"
INDEX_DIR = BASE_DIR / "data" / "indexes"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
INDEX_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

CLEANUP_INTERVAL_SECONDS = 60

DOCUMENT_TTL_SECONDS = 2 * 60 * 60


# --------------------------------------------------
# Database initialization
# --------------------------------------------------

initialize_database()


# --------------------------------------------------
# Automatic expired document cleanup
# --------------------------------------------------

def cleanup_expired_documents():
    """Delete expired PDFs, FAISS indexes, and ownership records."""

    expired_ids = get_expired_documents()

    deleted_count = 0

    for document_id in expired_ids:
        try:
            # Validate the ID before constructing file paths.
            document_id = str(UUID(document_id))

            pdf_path = UPLOAD_DIR / f"{document_id}.pdf"
            index_path = INDEX_DIR / document_id

            if pdf_path.exists():
                pdf_path.unlink()

            if index_path.exists():
                if index_path.is_dir():
                    shutil.rmtree(index_path)
                else:
                    index_path.unlink()

            # Remove the ownership record only after file cleanup.
            if not pdf_path.exists() and not index_path.exists():
                remove_document_metadata(document_id)
                deleted_count += 1

        except (OSError, ValueError):
            # Keep the record so cleanup can retry later.
            continue

    return deleted_count


async def expired_document_cleanup_loop():
    """Run expired document cleanup periodically."""

    while True:
        try:
            await asyncio.to_thread(cleanup_expired_documents)
        except Exception:
            # Keep the application running if cleanup encounters an error.
            pass

        await asyncio.sleep(CLEANUP_INTERVAL_SECONDS)


# --------------------------------------------------
# FastAPI lifespan
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    cleanup_task = asyncio.create_task(
        expired_document_cleanup_loop()
    )

    try:
        yield

    finally:
        cleanup_task.cancel()

        with suppress(asyncio.CancelledError):
            await cleanup_task


# --------------------------------------------------
# FastAPI application
# --------------------------------------------------

app = FastAPI(
    title="DocuMind AI",
    description="Multi-Document Intelligence System using RAG",
    version="2.0.0",
    lifespan=lifespan,
)


# --------------------------------------------------
# Anonymous visitor authentication
# --------------------------------------------------

def get_current_session(
    authorization: str | None = Header(default=None),
) -> str:
    """Verify the visitor's anonymous session token."""

    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Session required. Please start a new session.",
        )

    scheme, separator, token = authorization.partition(" ")

    if (
        not separator
        or scheme.lower() != "bearer"
        or not token.strip()
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid authorization header.",
        )

    try:
        return verify_session_token(token.strip())

    except ValueError:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired session. Please start a new session.",
        ) from None


@app.post("/session")
def create_anonymous_session():
    """Create a new anonymous visitor session."""

    return create_session_token()


# --------------------------------------------------
# Request models
# --------------------------------------------------

class SearchRequest(BaseModel):
    document_id: str
    query: str
    k: int = 3


class MultiDocumentSearchRequest(BaseModel):
    document_ids: list[str]
    query: str
    k: int = 3


# --------------------------------------------------
# Helper functions
# --------------------------------------------------

def validate_query(query: str, k: int):
    if not query or not query.strip():
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty.",
        )

    if not 1 <= k <= 20:
        raise HTTPException(
            status_code=400,
            detail="k must be between 1 and 20.",
        )


def normalize_document_id(document_id: str) -> str:
    try:
        return str(UUID(document_id))

    except (ValueError, TypeError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid document ID.",
        )


def get_index_path(document_id: str) -> Path:
    document_id = normalize_document_id(document_id)
    return INDEX_DIR / document_id


def get_document_path(document_id: str) -> Path:
    document_id = normalize_document_id(document_id)
    return UPLOAD_DIR / f"{document_id}.pdf"


def search_one_document(
    document_id: str,
    query: str,
    k: int,
    session_id: str,
):
    """Search only documents owned by the current visitor."""

    document_id = normalize_document_id(document_id)

    if not verify_document_access(document_id, session_id):
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    index_path = get_index_path(document_id)

    if not index_path.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Document index not found.",
        )

    return search_documents(
        document_id=document_id,
        query=query,
        k=k,
    )


def get_result_content(result: dict) -> str:
    return str(
        result.get(
            "content",
            result.get("text", result.get("page_content", "")),
        )
    )


def build_context(results: list[dict]) -> str:
    context_parts = []

    for result in results:
        filename = result.get(
            "filename",
            "Unknown document",
        )

        page = result.get(
            "page_number",
            result.get("page", "Unknown"),
        )

        content = get_result_content(result)

        context_parts.append(
            f"Filename: {filename}\n"
            f"Page: {page}\n"
            f"Content: {content}"
        )

    return "\n\n".join(context_parts)


# --------------------------------------------------
# Root and health
# --------------------------------------------------

@app.get("/")
def read_root():
    return {
        "message": "Welcome to DocuMind AI",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "DocuMind AI",
    }


# --------------------------------------------------
# Upload and process PDFs
# --------------------------------------------------

@app.post("/documents/upload")
async def upload_documents(
    files: list[UploadFile] = File(...),
    session_id: str = Depends(get_current_session),
):
    if not files:
        raise HTTPException(
            status_code=400,
            detail="Please upload at least one PDF.",
        )

    results = []

    for file in files:
        document_id = str(uuid4())

        pdf_path = UPLOAD_DIR / f"{document_id}.pdf"
        index_path = INDEX_DIR / document_id

        try:
            if not file.filename:
                raise HTTPException(
                    status_code=400,
                    detail="Filename is missing.",
                )

            if Path(file.filename).suffix.lower() != ".pdf":
                raise HTTPException(
                    status_code=400,
                    detail="Only PDF files are allowed.",
                )

            pdf_bytes = await file.read()

            if not pdf_bytes:
                raise HTTPException(
                    status_code=400,
                    detail="The uploaded PDF is empty.",
                )

            if len(pdf_bytes) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail="PDF exceeds the 20 MB limit.",
                )

            # Validate the PDF.
            try:
                with pymupdf.open(
                    stream=pdf_bytes,
                    filetype="pdf",
                ) as pdf:
                    page_count = len(pdf)

            except Exception:
                raise HTTPException(
                    status_code=400,
                    detail="The uploaded file is not a readable PDF.",
                ) from None

            if page_count == 0:
                raise HTTPException(
                    status_code=400,
                    detail="The PDF contains no pages.",
                )

            # Save the PDF.
            pdf_path.write_bytes(pdf_bytes)

            # Extract text.
            pages = extract_text_from_pdf(str(pdf_path))

            if not pages:
                raise HTTPException(
                    status_code=400,
                    detail="No text could be extracted from the PDF.",
                )

            # Create chunks.
            chunks = chunk_pages(
                pages,
                filename=file.filename,
                document_id=document_id,
            )

            if not chunks:
                raise HTTPException(
                    status_code=400,
                    detail="No text chunks could be created.",
                )

            # Create and save FAISS index.
            vector_store = create_vector_store(chunks)

            vector_store.save_local(str(index_path))

            # Register document ownership.
            register_document(
                document_id=document_id,
                session_id=session_id,
                filename=file.filename,
            )

            pages_with_text = sum(
                1
                for page in pages
                if (
                    page.get("content", page.get("text", ""))
                    if isinstance(page, dict)
                    else str(page)
                ).strip()
            )

            results.append(
                {
                    "document_id": document_id,
                    "filename": file.filename,
                    "page_count": page_count,
                    "pages_with_text": pages_with_text,
                    "chunk_count": len(chunks),
                    "status": "processed",
                }
            )

        except HTTPException:
            if pdf_path.exists():
                pdf_path.unlink()

            if index_path.exists():
                shutil.rmtree(index_path, ignore_errors=True)

            remove_document_metadata(document_id)

            raise

        except Exception:
            if pdf_path.exists():
                pdf_path.unlink()

            if index_path.exists():
                shutil.rmtree(index_path, ignore_errors=True)

            remove_document_metadata(document_id)

            raise HTTPException(
                status_code=500,
                detail="PDF processing failed. Please try again.",
            ) from None

        finally:
            await file.close()

    return {
        "message": "Documents uploaded and processed successfully.",
        "total_documents": len(results),
        "documents": results,
    }


# --------------------------------------------------
# List visitor's documents
# --------------------------------------------------

@app.get("/documents")
def list_documents(
    session_id: str = Depends(get_current_session),
):
    """Return only documents belonging to the visitor."""

    documents = get_session_documents(session_id)

    for document in documents:
        document_id = document["document_id"]

        pdf_path = get_document_path(document_id)
        index_path = get_index_path(document_id)

        document["status"] = (
            "processed"
            if pdf_path.is_file() and index_path.is_dir()
            else "index_missing"
        )

    return {
        "total_documents": len(documents),
        "documents": documents,
    }


# --------------------------------------------------
# Delete a visitor's document
# --------------------------------------------------

@app.delete("/documents/{document_id}")
def delete_document(
    document_id: str,
    session_id: str = Depends(get_current_session),
):
    document_id = normalize_document_id(document_id)

    if not verify_document_access(document_id, session_id):
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    pdf_path = get_document_path(document_id)
    index_path = get_index_path(document_id)

    if pdf_path.exists():
        pdf_path.unlink()

    if index_path.exists():
        shutil.rmtree(index_path, ignore_errors=True)

    if pdf_path.exists() or index_path.exists():
        raise HTTPException(
            status_code=500,
            detail="Document cleanup failed. Please try again.",
        )

    remove_document_metadata(document_id)

    return {
        "message": "Document and its index deleted successfully.",
        "document_id": document_id,
    }


# --------------------------------------------------
# Search a visitor's document
# --------------------------------------------------

@app.post("/documents/search")
def search_document(
    request: SearchRequest,
    session_id: str = Depends(get_current_session),
):
    validate_query(request.query, request.k)

    results = search_one_document(
        document_id=request.document_id,
        query=request.query,
        k=request.k,
        session_id=session_id,
    )

    return {
        "document_id": request.document_id,
        "query": request.query,
        "results": results,
    }


# --------------------------------------------------
# Ask a question about one document
# --------------------------------------------------

@app.post("/documents/ask")
def ask_question(
    request: SearchRequest,
    session_id: str = Depends(get_current_session),
):
    validate_query(request.query, request.k)

    results = search_one_document(
        document_id=request.document_id,
        query=request.query,
        k=request.k,
        session_id=session_id,
    )

    if not results:
        raise HTTPException(
            status_code=404,
            detail="No relevant information was found.",
        )

    context = build_context(results)

    answer = generate_answer(
        question=request.query,
        context=context,
    )

    return {
        "document_id": request.document_id,
        "question": request.query,
        "answer": answer,
        "sources": results,
    }


# --------------------------------------------------
# Ask across multiple visitor-owned documents
# --------------------------------------------------

@app.post("/documents/ask-multiple")
def ask_multiple_documents(
    request: MultiDocumentSearchRequest,
    session_id: str = Depends(get_current_session),
):
    validate_query(request.query, request.k)

    if not request.document_ids:
        raise HTTPException(
            status_code=400,
            detail="Select at least one document.",
        )

    document_ids = list(dict.fromkeys(request.document_ids))

    all_results = []

    for document_id in document_ids:
        results = search_one_document(
            document_id=document_id,
            query=request.query,
            k=request.k,
            session_id=session_id,
        )

        for result in results:
            if isinstance(result, dict):
                source = result.copy()
            else:
                source = {
                    "content": str(result)
                }

            source.setdefault(
                "document_id",
                document_id,
            )

            all_results.append(source)

    if not all_results:
        raise HTTPException(
            status_code=404,
            detail="No relevant information was found.",
        )

    context = build_context(all_results)

    answer = generate_answer(
        question=request.query,
        context=context,
    )

    return {
        "question": request.query,
        "document_ids": document_ids,
        "answer": answer,
        "sources": all_results,
    }
