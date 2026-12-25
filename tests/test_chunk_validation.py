"""Edge-case tests for chunking input validation."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.services.chunk_service import _split_text, chunk_pages


def test_non_positive_chunk_size_rejected():
    with pytest.raises(ValueError):
        _split_text("hello", chunk_size=0)
    with pytest.raises(ValueError):
        _split_text("hello", chunk_size=-5)


def test_overlap_must_be_smaller_than_chunk_size():
    with pytest.raises(ValueError):
        _split_text("hello world", chunk_size=10, chunk_overlap=10)
    with pytest.raises(ValueError):
        _split_text("hello world", chunk_size=10, chunk_overlap=-1)


def test_zero_overlap_is_allowed():
    chunks = _split_text(" ".join(f"w{i}" for i in range(100)),
                         chunk_size=50, chunk_overlap=0)
    assert len(chunks) > 1
    assert all(len(c) <= 50 for c in chunks)


def test_chunk_pages_skips_malformed_pages():
    pages = [None, "not-a-dict", {"page_number": 2, "content": "Real text."},
             {"page_number": 3, "content": None}]
    chunks = chunk_pages(pages, "a.pdf", "doc1")
    assert len(chunks) == 1
    assert chunks[0]["page_number"] == 2
