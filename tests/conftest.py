"""Pytest configuration and fixtures."""

import pytest
from unittest.mock import Mock

from src.chunking.chunker import TextChunker
from src.data_loader.json_loader import JSONLoader
from src.data_loader.preprocessor import DataPreprocessor


@pytest.fixture
def sample_json_document():
    """Sample JSON document for testing."""
    return {
        "id": "doc1",
        "title": "Machine Learning Basics",
        "content": "Machine learning is a method of data analysis that automates analytical model building.",
        "category": "AI",
        "timestamp": "2024-01-01T00:00:00Z"
    }


@pytest.fixture
def sample_text():
    """Sample text for testing."""
    return "This is a sample text for testing. It has multiple sentences. Each sentence provides context for testing."


@pytest.fixture
def json_loader():
    """JSON loader instance."""
    return JSONLoader(validate_schema=False)


@pytest.fixture
def preprocessor():
    """Data preprocessor instance."""
    return DataPreprocessor()


@pytest.fixture
def chunker():
    """Text chunker instance."""
    return TextChunker(chunk_size=50, chunk_overlap=10)


@pytest.fixture
def mock_embeddings_client():
    """Mock OpenAI embeddings client."""
    mock = Mock()
    mock.embed_text.return_value = [0.1] * 1536
    mock.embed_batch.return_value = [[0.1] * 1536]
    mock.get_usage_stats.return_value = {
        "total_requests": 1,
        "total_tokens": 100,
        "cached_embeddings": 0,
        "estimated_cost_usd": 0.0001
    }
    return mock


@pytest.fixture
def mock_vector_operations():
    """Mock vector operations."""
    mock = Mock()
    mock.upsert_vectors.return_value = {"upserted": 10}
    mock.query.return_value = [
        {
            "id": "chunk1",
            "score": 0.9,
            "metadata": {"text": "Sample text about machine learning"}
        }
    ]
    return mock


@pytest.fixture
def mock_llm_client():
    """Mock LLM client."""
    mock = Mock()
    mock.generate_from_prompt.return_value = {
        "content": "This is a generated response.",
        "finish_reason": "stop",
        "prompt_tokens": 100,
        "completion_tokens": 50,
        "total_tokens": 150
    }
    mock.get_usage_stats.return_value = {
        "total_requests": 1,
        "total_prompt_tokens": 100,
        "total_completion_tokens": 50,
        "total_tokens": 150,
        "estimated_cost_usd": 0.0003
    }
    return mock

