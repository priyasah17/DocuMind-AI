"""Document search reusing the shared embedding model.

The query is embedded once, even when searching several documents, instead
of reloading the embedding model for every document (the old behaviour,
which OOM-killed the 512 MB free instance).
"""

from backend.config import INDEX_DIR
from backend.services.vector_service import embed_query, search_index


def search_documents(document_id, query=None, k=3, query_vector=None):
    """Find relevant chunks in one document's index.

    Pass ``query_vector`` (from ``embed_query``) to reuse a query embedding
    across multiple documents; otherwise ``query`` is embedded here.
    """
    index_path = INDEX_DIR / document_id
    if not index_path.is_dir():
        raise FileNotFoundError("No index found for this document.")

    if query_vector is None:
        query_vector = embed_query(query)

    return search_index(str(index_path), query_vector, k=k)
