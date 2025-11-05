"""Tests for text chunker."""

import pytest
from src.chunking.chunker import TextChunker


def test_chunker_initialization():
    """Test chunker initialization."""
    chunker = TextChunker(chunk_size=100, chunk_overlap=20)
    assert chunker.chunk_size == 100
    assert chunker.chunk_overlap == 20


def test_chunk_text(chunker, sample_text):
    """Test text chunking."""
    chunks = chunker.chunk_text(sample_text)
    
    assert len(chunks) > 0
    assert all("text" in chunk for chunk in chunks)
    assert all("chunk_index" in chunk for chunk in chunks)
    assert all("chunk_id" in chunk for chunk in chunks)
    assert all("token_count" in chunk for chunk in chunks)


def test_chunk_empty_text(chunker):
    """Test chunking empty text."""
    chunks = chunker.chunk_text("")
    assert len(chunks) == 0


def test_chunk_with_metadata(chunker, sample_text):
    """Test chunking with metadata."""
    metadata = {"source": "test", "category": "example"}
    chunks = chunker.chunk_text(sample_text, metadata=metadata)
    
    assert len(chunks) > 0
    assert all(chunk["metadata"] == metadata for chunk in chunks)


def test_chunk_documents(chunker):
    """Test chunking multiple documents."""
    documents = [
        {"text": "First document text.", "metadata": {"id": 1}},
        {"text": "Second document text.", "metadata": {"id": 2}}
    ]
    
    chunks = chunker.chunk_documents(documents)
    
    assert len(chunks) > 0
    # Check that document_index was added
    assert all("document_index" in chunk["metadata"] for chunk in chunks)

