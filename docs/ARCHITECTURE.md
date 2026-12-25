# DocuMind AI architecture

```
Streamlit frontend (app.py / frontend/app.py)
        |  HTTP (BACKEND_URL)
        v
FastAPI backend (backend/main.py)
        |
        +-- pdf_service      extract text page by page (OCR fallback)
        +-- chunk_service    overlapping text chunks (800 chars, 150 overlap)
        +-- vector_service   FastEmbed embeddings + FAISS index per document
        +-- search_service   retrieve closest chunks for a query
        +-- llm_service      Groq answer grounded in retrieved context
        +-- session_service  signed anonymous visitor session tokens
        +-- document_access  SQLite metadata: owner session + expiry
```

## Design choices

- **No LangChain/PyTorch in the backend.** The backend runs on a 512 MB
  free instance, so embeddings use FastEmbed (ONNX) and chunking/search are
  small hand-written modules. This keeps memory use well under the limit.
- **One FAISS index per document** under `data/indexes/`, uploaded PDFs
  under `data/uploads/` (both git-ignored, see `backend/config.py`).
- **Private by default.** Documents are tied to the visitor's session token
  and deleted after expiry; one visitor cannot read another's documents.
- **Secrets only from the environment.** `GROQ_API_KEY` is read from the
  environment and whitespace-stripped; it is never stored in the repo.

## API surface (backend/main.py)

- `GET /health` — health check
- `POST /session` — create an anonymous visitor session
- `POST /upload` — upload a PDF and build its index
- `GET /documents` — list the session's documents
- `DELETE /documents/{id}` — delete a document and its index
- `POST /search`, `POST /ask`, `POST /ask-multiple` — retrieve chunks and
  answer questions over one or several documents
