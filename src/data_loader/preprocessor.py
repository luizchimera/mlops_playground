"""Data preprocessing for structured JSON documents."""

import re
from typing import Any, Dict, List, Optional

import structlog

logger = structlog.get_logger(__name__)


class DataPreprocessor:
    """Preprocess JSON documents for RAG pipeline."""

    def __init__(
        self,
        flatten_nested: bool = True,
        remove_special_chars: bool = False,
        preserve_metadata_fields: Optional[List[str]] = None
    ):
        """
        Initialize preprocessor.
        
        Args:
            flatten_nested: Whether to flatten nested JSON structures.
            remove_special_chars: Whether to remove special characters.
            preserve_metadata_fields: Fields to preserve as metadata.
        """
        self.flatten_nested = flatten_nested
        self.remove_special_chars = remove_special_chars
        self.preserve_metadata_fields = preserve_metadata_fields or [
            "id", "timestamp", "source", "category", "_source_file"
        ]
        self.logger = logger.bind(component="DataPreprocessor")

    def preprocess(self, document: Dict[str, Any]) -> Dict[str, Any]:
        """
        Preprocess a document.
        
        Args:
            document: Raw document dictionary.
            
        Returns:
            Preprocessed document with 'text' and 'metadata' fields.
        """
        # Extract metadata
        metadata = self._extract_metadata(document)
        
        # Convert document to text
        if self.flatten_nested:
            text = self._flatten_to_text(document)
        else:
            text = self._dict_to_text(document)
        
        # Clean text
        text = self._clean_text(text)
        
        result = {
            "text": text,
            "metadata": metadata
        }
        
        self.logger.debug(
            "preprocessed_document",
            text_length=len(text),
            metadata_keys=list(metadata.keys())
        )
        
        return result

    def preprocess_batch(
        self,
        documents: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Preprocess multiple documents.
        
        Args:
            documents: List of raw documents.
            
        Returns:
            List of preprocessed documents.
        """
        return [self.preprocess(doc) for doc in documents]

    def _extract_metadata(self, document: Dict[str, Any]) -> Dict[str, Any]:
        """Extract metadata fields from document."""
        metadata = {}
        
        for field in self.preserve_metadata_fields:
            if field in document:
                metadata[field] = document[field]
        
        return metadata

    def _flatten_to_text(
        self,
        obj: Any,
        parent_key: str = "",
        sep: str = "."
    ) -> str:
        """
        Flatten nested JSON to natural language text.
        
        Args:
            obj: Object to flatten.
            parent_key: Parent key for nested objects.
            sep: Separator for nested keys.
            
        Returns:
            Flattened text representation.
        """
        lines = []
        
        if isinstance(obj, dict):
            for key, value in obj.items():
                # Skip metadata fields
                if key in self.preserve_metadata_fields:
                    continue
                
                new_key = f"{parent_key}{sep}{key}" if parent_key else key
                
                if isinstance(value, (dict, list)):
                    lines.append(self._flatten_to_text(value, new_key, sep))
                else:
                    # Convert to natural language
                    field_name = new_key.replace("_", " ").replace(".", " ")
                    lines.append(f"{field_name}: {value}")
        
        elif isinstance(obj, list):
            for idx, item in enumerate(obj):
                if isinstance(item, (dict, list)):
                    lines.append(self._flatten_to_text(item, parent_key, sep))
                else:
                    lines.append(str(item))
        
        else:
            lines.append(str(obj))
        
        return "\n".join(line for line in lines if line.strip())

    def _dict_to_text(self, document: Dict[str, Any]) -> str:
        """
        Convert dictionary to readable text without flattening.
        
        Args:
            document: Document dictionary.
            
        Returns:
            Text representation.
        """
        lines = []
        
        for key, value in document.items():
            if key in self.preserve_metadata_fields:
                continue
            
            field_name = key.replace("_", " ").title()
            
            if isinstance(value, (dict, list)):
                # Convert complex types to string
                lines.append(f"{field_name}: {self._serialize_value(value)}")
            else:
                lines.append(f"{field_name}: {value}")
        
        return "\n".join(lines)

    def _serialize_value(self, value: Any) -> str:
        """Serialize complex values to string."""
        if isinstance(value, dict):
            parts = [f"{k}: {v}" for k, v in value.items()]
            return "; ".join(parts)
        elif isinstance(value, list):
            return ", ".join(str(item) for item in value)
        else:
            return str(value)

    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text.
        
        Args:
            text: Raw text.
            
        Returns:
            Cleaned text.
        """
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters if configured
        if self.remove_special_chars:
            text = re.sub(r'[^\w\s.,!?-]', '', text)
        
        # Normalize line breaks
        text = text.replace('\n\n\n', '\n\n')
        
        # Strip whitespace
        text = text.strip()
        
        return text

