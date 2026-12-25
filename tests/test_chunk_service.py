"""Unit tests for the text chunking used before embedding."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.services.chunk_service import _split_text, chunk_pages


def test_short_text_is_one_chunk():
    assert _split_text("hello world") == ["hello world"]


def test_empty_text_gives_no_chunks():
    assert _split_text("   ") == []
    assert chunk_pages([], "a.pdf", "doc1") == []


def test_long_text_chunks_respect_size_and_overlap():
    text = " ".join(f"word{i}" for i in range(600))
    chunks = _split_text(text, chunk_size=400, chunk_overlap=80)
    assert len(chunks) > 1
    assert all(len(c) <= 400 for c in chunks)
    # No words are lost between the first and last chunk.
    assert chunks[0].startswith("word0")
    assert chunks[-1].endswith("word599")


def test_chunk_pages_keeps_metadata():
    pages = [
        {"page_number": 1, "content": "First page text."},
        {"page_number": 2, "text": "Second page text."},
        {"page_number": 3, "content": "   "},
    ]
    chunks = chunk_pages(pages, "notes.pdf", 42)
    assert [c["page_number"] for c in chunks] == [1, 2]
    assert all(c["filename"] == "notes.pdf" for c in chunks)
    assert all(c["document_id"] == "42" for c in chunks)
