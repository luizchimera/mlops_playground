"""Tests for JSON data loader."""

import pytest
import json
import tempfile
from pathlib import Path

from src.data_loader.json_loader import JSONLoader
from src.data_loader.preprocessor import DataPreprocessor


def test_json_loader_initialization():
    """Test JSON loader initialization."""
    loader = JSONLoader(validate_schema=True)
    assert loader.validate_schema is True


def test_load_from_string(json_loader, sample_json_document):
    """Test loading JSON from string."""
    json_string = json.dumps(sample_json_document)
    result = json_loader.load_from_string(json_string)
    
    assert result["id"] == "doc1"
    assert result["title"] == "Machine Learning Basics"


def test_load_from_string_invalid():
    """Test loading invalid JSON."""
    loader = JSONLoader(validate_schema=False)
    
    with pytest.raises(ValueError):
        loader.load_from_string("invalid json")


def test_preprocessor(preprocessor, sample_json_document):
    """Test data preprocessor."""
    result = preprocessor.preprocess(sample_json_document)
    
    assert "text" in result
    assert "metadata" in result
    assert len(result["text"]) > 0


def test_preprocess_batch(preprocessor):
    """Test batch preprocessing."""
    documents = [
        {"id": "1", "content": "First document"},
        {"id": "2", "content": "Second document"}
    ]
    
    results = preprocessor.preprocess_batch(documents)
    
    assert len(results) == 2
    assert all("text" in r for r in results)
    assert all("metadata" in r for r in results)

