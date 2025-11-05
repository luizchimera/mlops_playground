"""JSON data loader for ingesting structured documents."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import structlog

logger = structlog.get_logger(__name__)


class JSONLoader:
    """Load and validate JSON documents from files or directories."""

    def __init__(
        self,
        validate_schema: bool = True,
        required_fields: Optional[List[str]] = None
    ):
        """
        Initialize JSON loader.
        
        Args:
            validate_schema: Whether to validate JSON structure.
            required_fields: List of required fields in each document.
        """
        self.validate_schema = validate_schema
        self.required_fields = required_fields or []
        self.logger = logger.bind(component="JSONLoader")

    def load_file(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """
        Load a single JSON file.
        
        Args:
            file_path: Path to JSON file.
            
        Returns:
            Parsed JSON document as dictionary.
            
        Raises:
            ValueError: If file is invalid or malformed.
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise ValueError(f"File not found: {file_path}")
        
        if not file_path.suffix.lower() == ".json":
            raise ValueError(f"File is not a JSON file: {file_path}")
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # Add metadata
            if isinstance(data, dict):
                data["_source_file"] = str(file_path)
                data["_file_name"] = file_path.name
            
            if self.validate_schema:
                self._validate_document(data, file_path)
            
            self.logger.info(
                "loaded_json_file",
                file_path=str(file_path),
                size_bytes=file_path.stat().st_size
            )
            
            return data
            
        except json.JSONDecodeError as e:
            self.logger.error(
                "json_decode_error",
                file_path=str(file_path),
                error=str(e)
            )
            raise ValueError(f"Malformed JSON in {file_path}: {e}")
        except Exception as e:
            self.logger.error(
                "file_load_error",
                file_path=str(file_path),
                error=str(e)
            )
            raise

    def load_directory(
        self,
        directory_path: Union[str, Path],
        recursive: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Load all JSON files from a directory.
        
        Args:
            directory_path: Path to directory containing JSON files.
            recursive: Whether to search subdirectories.
            
        Returns:
            List of parsed JSON documents.
        """
        directory_path = Path(directory_path)
        
        if not directory_path.exists():
            raise ValueError(f"Directory not found: {directory_path}")
        
        if not directory_path.is_dir():
            raise ValueError(f"Path is not a directory: {directory_path}")
        
        # Find all JSON files
        if recursive:
            json_files = list(directory_path.rglob("*.json"))
        else:
            json_files = list(directory_path.glob("*.json"))
        
        documents = []
        failed_files = []
        
        for json_file in json_files:
            try:
                doc = self.load_file(json_file)
                documents.append(doc)
            except Exception as e:
                failed_files.append((str(json_file), str(e)))
                self.logger.warning(
                    "skipped_file",
                    file_path=str(json_file),
                    reason=str(e)
                )
        
        self.logger.info(
            "loaded_directory",
            directory=str(directory_path),
            total_files=len(json_files),
            loaded=len(documents),
            failed=len(failed_files)
        )
        
        return documents

    def load_from_string(self, json_string: str) -> Dict[str, Any]:
        """
        Load JSON from a string.
        
        Args:
            json_string: JSON content as string.
            
        Returns:
            Parsed JSON document.
        """
        try:
            data = json.loads(json_string)
            
            if self.validate_schema:
                self._validate_document(data, "string_input")
            
            return data
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Malformed JSON string: {e}")

    def _validate_document(
        self,
        document: Dict[str, Any],
        source: Union[str, Path]
    ) -> None:
        """
        Validate document structure.
        
        Args:
            document: Document to validate.
            source: Source identifier for error messages.
            
        Raises:
            ValueError: If document is invalid.
        """
        if not isinstance(document, dict):
            raise ValueError(
                f"Document must be a dictionary, got {type(document)} from {source}"
            )
        
        # Check required fields
        missing_fields = [
            field for field in self.required_fields
            if field not in document
        ]
        
        if missing_fields:
            raise ValueError(
                f"Missing required fields {missing_fields} in document from {source}"
            )

    def extract_metadata(self, document: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract metadata from document.
        
        Args:
            document: Source document.
            
        Returns:
            Metadata dictionary.
        """
        metadata = {}
        
        # Common metadata fields
        metadata_fields = [
            "id", "timestamp", "created_at", "updated_at",
            "source", "category", "type", "author",
            "_source_file", "_file_name"
        ]
        
        for field in metadata_fields:
            if field in document:
                metadata[field] = document[field]
        
        return metadata

