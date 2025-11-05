"""Query processing and normalization."""

import re
from typing import Optional

import structlog

logger = structlog.get_logger(__name__)


class QueryProcessor:
    """Process and normalize user queries."""

    def __init__(
        self,
        min_query_length: int = 3,
        max_query_length: int = 1000
    ):
        """
        Initialize query processor.
        
        Args:
            min_query_length: Minimum valid query length.
            max_query_length: Maximum valid query length.
        """
        self.min_query_length = min_query_length
        self.max_query_length = max_query_length
        self.logger = logger.bind(component="QueryProcessor")

    def process(self, query: str) -> str:
        """
        Process and normalize a query.
        
        Args:
            query: Raw query string.
            
        Returns:
            Processed query.
            
        Raises:
            ValueError: If query is invalid.
        """
        if not query:
            raise ValueError("Query cannot be empty")
        
        # Clean query
        processed = self._clean_query(query)
        
        # Validate
        self._validate_query(processed)
        
        self.logger.debug(
            "processed_query",
            original_length=len(query),
            processed_length=len(processed)
        )
        
        return processed

    def _clean_query(self, query: str) -> str:
        """
        Clean and normalize query text.
        
        Args:
            query: Raw query.
            
        Returns:
            Cleaned query.
        """
        # Strip whitespace
        query = query.strip()
        
        # Remove excessive whitespace
        query = re.sub(r'\s+', ' ', query)
        
        # Remove control characters
        query = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', query)
        
        return query

    def _validate_query(self, query: str) -> None:
        """
        Validate query meets requirements.
        
        Args:
            query: Processed query.
            
        Raises:
            ValueError: If query is invalid.
        """
        if len(query) < self.min_query_length:
            raise ValueError(
                f"Query too short: minimum length is {self.min_query_length}"
            )
        
        if len(query) > self.max_query_length:
            raise ValueError(
                f"Query too long: maximum length is {self.max_query_length}"
            )

    def is_valid_query(self, query: str) -> bool:
        """
        Check if query is valid without raising exception.
        
        Args:
            query: Query to validate.
            
        Returns:
            True if query is valid.
        """
        try:
            self.process(query)
            return True
        except ValueError:
            return False

    def extract_keywords(self, query: str) -> list:
        """
        Extract keywords from query for filtering.
        
        Args:
            query: Processed query.
            
        Returns:
            List of keywords.
        """
        # Simple keyword extraction (can be enhanced with NLP)
        words = query.lower().split()
        
        # Remove common stop words
        stop_words = {
            'a', 'an', 'and', 'are', 'as', 'at', 'be', 'by', 'for',
            'from', 'has', 'he', 'in', 'is', 'it', 'its', 'of', 'on',
            'that', 'the', 'to', 'was', 'will', 'with'
        }
        
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        return keywords[:10]  # Limit to top 10 keywords

