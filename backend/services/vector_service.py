"""Lightweight vector storage for small (512 MB) instances.

The previous implementation created a brand-new FastEmbed model on every
upload and on every search (once per document when asking across several
documents), on top of importing all of LangChain. On Render's free tier
that pushed the backend over its 512 MB memory limit and the instance was
killed (OOM) while answering questions.

This module instead:
- loads the embedding model exactly once per process (lazy singleton),
- serialises embedding work with a lock so concurrent requests cannot
  multiply memory use,
- embeds in small batches,
- uses fastembed + faiss directly (no LangChain / sentence-transformers),
- stores chunk metadata as plain JSON next to the FAISS index.
"""

import gc
import json
import threading
from pathlib import Path

import faiss
import numpy as np
from fastembed import TextEmbedding

MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBED_BATCH_SIZE = 16

_model = None
_model_lock = threading.Lock()
_embed_lock = threading.Lock()


def get_embedding_model():
    """Return the shared embedding model, loading it on first use."""
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                # threads=1 keeps ONNX Runtime from spawning extra thread
                # pools (and their memory arenas) on a tiny instance.
                _model = TextEmbedding(
                    model_name=MODEL_NAME,
                    threads=1,
                    # Don't let ONNX Runtime retain a CPU memory arena.
                    enable_cpu_mem_arena=False,
                )
    return _model


def _embed(texts):
    """Embed texts in small batches and return a float32 matrix."""
    model = get_embedding_model()
    vectors = []
    with _embed_lock:
        for start in range(0, len(texts), EMBED_BATCH_SIZE):
            batch = texts[start : start + EMBED_BATCH_SIZE]
            for vector in model.embed(batch):
                vectors.append(np.asarray(vector, dtype="float32"))
    matrix = np.vstack(vectors).astype("float32", copy=False)
    faiss.normalize_L2(matrix)
    return matrix


def embed_query(query):
    """Embed a single search query (shape: 1 x dim, L2-normalised)."""
    return _embed([query])


def create_and_save_vector_store(chunks, index_path):
    """Embed chunks, build a FAISS index and save it with its metadata.

    Returns the number of chunks indexed.
    """
    records = []
    texts = []
    for chunk in chunks:
        text = chunk.get("text", "")
        if not isinstance(text, str) or not text.strip():
            continue
        texts.append(text.strip())
        records.append(
            {
                "text": text.strip(),
                "document_id": chunk.get("document_id", ""),
                "filename": chunk.get("filename", "Unknown document"),
                "page_number": chunk.get("page_number", 1),
            }
        )

    if not texts:
        raise ValueError("No valid text chunks found.")

    matrix = _embed(texts)
    index = faiss.IndexFlatIP(matrix.shape[1])
    index.add(matrix)
    del matrix

    path = Path(index_path)
    path.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(path / "index.faiss"))
    (path / "chunks.json").write_text(
        json.dumps(records, ensure_ascii=False), encoding="utf-8"
    )
    del index
    gc.collect()
    return len(records)


def search_index(index_path, query_vector, k=3):
    """Search a saved index with a precomputed query embedding."""
    path = Path(index_path)
    index_file = path / "index.faiss"
    chunks_file = path / "chunks.json"
    if not index_file.is_file() or not chunks_file.is_file():
        raise FileNotFoundError("No index found for this document.")

    records = json.loads(chunks_file.read_text(encoding="utf-8"))
    index = faiss.read_index(str(index_file))
    try:
        count = min(k, len(records))
        if count == 0:
            return []
        scores, positions = index.search(query_vector, count)
    finally:
        del index
        gc.collect()

    results = []
    for score, position in zip(scores[0], positions[0]):
        if position < 0 or position >= len(records):
            continue
        record = records[position]
        results.append(
            {
                "text": record.get("text", ""),
                "filename": record.get("filename"),
                "page_number": record.get("page_number"),
                "score": float(score),
            }
        )
    return results
