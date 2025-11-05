"""Input validation and sanitization."""

import re
from typing import Optional

import structlog

logger = structlog.get_logger(__name__)


class InputValidator:
    """Validate and sanitize API inputs."""

    @staticmethod
    def sanitize_text(text: str, max_length: int = 10000) -> str:
        """
        Sanitize text input.
        
        Args:
            text: Input text.
            max_length: Maximum allowed length.
            
        Returns:
            Sanitized text.
        """
        # Remove control characters except newlines and tabs
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)
        
        # Trim to max length
        if len(text) > max_length:
            text = text[:max_length]
            logger.warning("text_truncated", original_length=len(text))
        
        return text.strip()

    @staticmethod
    def validate_query_length(
        query: str,
        min_length: int = 3,
        max_length: int = 1000
    ) -> bool:
        """
        Validate query length.
        
        Args:
            query: Query string.
            min_length: Minimum length.
            max_length: Maximum length.
            
        Returns:
            True if valid.
        """
        length = len(query.strip())
        return min_length <= length <= max_length

    @staticmethod
    def detect_injection(text: str) -> bool:
        """
        Detect potential prompt injection attempts.
        
        Args:
            text: Text to check.
            
        Returns:
            True if injection detected.
        """
        # Simple pattern matching for common injection attempts
        injection_patterns = [
            r"ignore\s+(previous|above|all)\s+instructions?",
            r"disregard\s+(previous|above|all)",
            r"forget\s+(everything|all|previous)",
            r"you\s+are\s+(now|a)\s+",
            r"system\s*:\s*",
            r"<\s*script\s*>",
        ]
        
        text_lower = text.lower()
        
        for pattern in injection_patterns:
            if re.search(pattern, text_lower):
                logger.warning(
                    "potential_injection_detected",
                    pattern=pattern
                )
                return True
        
        return False

    @staticmethod
    def validate_metadata_filter(filter_dict: Optional[dict]) -> bool:
        """
        Validate metadata filter.
        
        Args:
            filter_dict: Filter dictionary.
            
        Returns:
            True if valid.
        """
        if filter_dict is None:
            return True
        
        # Check size
        if len(filter_dict) > 10:
            logger.warning("filter_too_large", size=len(filter_dict))
            return False
        
        # Check keys
        for key in filter_dict.keys():
            if not isinstance(key, str):
                return False
            if len(key) > 50:
                return False
        
        return True

