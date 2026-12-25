"""Split page text into overlapping chunks without LangChain."""

CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
SEPARATORS = ["\n\n", "\n", " "]


def _split_text(text, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP):
    """Split text into chunks of at most ``chunk_size`` characters.

    Prefers breaking on paragraph, line, then word boundaries, and carries
    ``chunk_overlap`` characters into the next chunk for context.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")
    text = text.strip()
    if len(text) <= chunk_size:
        return [text] if text else []

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            # Back up to the nicest separator in the second half of the
            # window so chunks stay reasonably full.
            window = text[start:end]
            cut = -1
            for separator in SEPARATORS:
                position = window.rfind(separator, chunk_size // 2)
                if position > cut:
                    cut = position
            if cut > 0:
                end = start + cut
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - chunk_overlap, start + 1)
        # Skip whitespace at the new start so overlap begins on a word.
        while start < len(text) and text[start].isspace():
            start += 1
    return chunks


def chunk_pages(pages, filename, document_id):
    """
    Split extracted PDF page text into smaller chunks.
    Supports page dictionaries containing either 'content' or 'text'.
    """
    if not pages:
        return []

    chunks = []
    for page in pages:
        if not isinstance(page, dict):
            continue
        page_number = page.get("page_number", 1)
        page_text = page.get("content") or page.get("text") or ""
        if not isinstance(page_text, str) or not page_text.strip():
            continue
        for part in _split_text(page_text):
            chunks.append(
                {
                    "text": part,
                    "document_id": str(document_id),
                    "filename": filename,
                    "page_number": page_number,
                }
            )
    return chunks
