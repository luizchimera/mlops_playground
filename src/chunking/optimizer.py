"""Chunk optimization utilities."""

from typing import Dict, List, Tuple

import structlog

logger = structlog.get_logger(__name__)


class ChunkOptimizer:
    """Optimize chunking parameters and evaluate chunk quality."""

    def __init__(
        self,
        min_chunk_size: int = 50,
        max_chunk_size: int = 2000,
        target_chunk_size: int = 512
    ):
        """
        Initialize chunk optimizer.
        
        Args:
            min_chunk_size: Minimum acceptable chunk size in tokens.
            max_chunk_size: Maximum acceptable chunk size in tokens.
            target_chunk_size: Target chunk size in tokens.
        """
        self.min_chunk_size = min_chunk_size
        self.max_chunk_size = max_chunk_size
        self.target_chunk_size = target_chunk_size
        self.logger = logger.bind(component="ChunkOptimizer")

    def calculate_optimal_size(
        self,
        documents: List[Dict],
        embedding_dimension: int = 1536
    ) -> int:
        """
        Calculate optimal chunk size based on document characteristics.
        
        Args:
            documents: Sample documents to analyze.
            embedding_dimension: Dimension of embedding model.
            
        Returns:
            Recommended chunk size in tokens.
        """
        if not documents:
            return self.target_chunk_size
        
        # Calculate average document length
        total_tokens = sum(
            doc.get("token_count", len(doc.get("text", ""))) // 4
            for doc in documents
        )
        avg_length = total_tokens / len(documents)
        
        # Heuristic: aim for 3-5 chunks per document on average
        optimal_size = int(avg_length / 4)
        
        # Constrain to valid range
        optimal_size = max(self.min_chunk_size, min(optimal_size, self.max_chunk_size))
        
        self.logger.info(
            "calculated_optimal_size",
            avg_document_length=avg_length,
            recommended_chunk_size=optimal_size
        )
        
        return optimal_size

    def score_chunks(self, chunks: List[Dict]) -> Dict[str, float]:
        """
        Evaluate quality of chunks.
        
        Args:
            chunks: List of chunks to evaluate.
            
        Returns:
            Dictionary of quality metrics.
        """
        if not chunks:
            return {
                "avg_size": 0,
                "size_variance": 0,
                "quality_score": 0,
                "small_chunk_ratio": 0,
                "large_chunk_ratio": 0
            }
        
        sizes = [chunk.get("token_count", 0) for chunk in chunks]
        avg_size = sum(sizes) / len(sizes)
        
        # Calculate variance
        variance = sum((s - avg_size) ** 2 for s in sizes) / len(sizes)
        
        # Count problematic chunks
        small_chunks = sum(1 for s in sizes if s < self.min_chunk_size)
        large_chunks = sum(1 for s in sizes if s > self.max_chunk_size)
        
        # Calculate quality score (0-1, higher is better)
        size_score = 1 - abs(avg_size - self.target_chunk_size) / self.target_chunk_size
        consistency_score = 1 - (variance / (self.target_chunk_size ** 2))
        edge_case_penalty = (small_chunks + large_chunks) / len(chunks)
        
        quality_score = max(0, (size_score + consistency_score) / 2 - edge_case_penalty)
        
        metrics = {
            "avg_size": avg_size,
            "size_variance": variance,
            "quality_score": quality_score,
            "small_chunk_ratio": small_chunks / len(chunks),
            "large_chunk_ratio": large_chunks / len(chunks),
            "total_chunks": len(chunks)
        }
        
        self.logger.info("evaluated_chunks", **metrics)
        
        return metrics

    def filter_invalid_chunks(self, chunks: List[Dict]) -> List[Dict]:
        """
        Remove chunks that are too small or too large.
        
        Args:
            chunks: List of chunks.
            
        Returns:
            Filtered list of valid chunks.
        """
        valid_chunks = [
            chunk for chunk in chunks
            if self.min_chunk_size <= chunk.get("token_count", 0) <= self.max_chunk_size
        ]
        
        removed = len(chunks) - len(valid_chunks)
        if removed > 0:
            self.logger.warning(
                "filtered_invalid_chunks",
                original_count=len(chunks),
                filtered_count=len(valid_chunks),
                removed=removed
            )
        
        return valid_chunks

    def suggest_parameters(
        self,
        sample_text: str,
        current_params: Dict
    ) -> Tuple[int, int]:
        """
        Suggest improved chunking parameters.
        
        Args:
            sample_text: Sample text to analyze.
            current_params: Current chunking parameters.
            
        Returns:
            Tuple of (chunk_size, chunk_overlap) recommendations.
        """
        text_length = len(sample_text)
        
        # Estimate tokens
        estimated_tokens = text_length // 4
        
        # Heuristics for parameter tuning
        if estimated_tokens < 500:
            # Short document: smaller chunks
            chunk_size = 256
            overlap = 25
        elif estimated_tokens < 2000:
            # Medium document: standard chunks
            chunk_size = 512
            overlap = 50
        else:
            # Long document: larger chunks
            chunk_size = 768
            overlap = 75
        
        self.logger.info(
            "suggested_parameters",
            text_length=text_length,
            estimated_tokens=estimated_tokens,
            suggested_chunk_size=chunk_size,
            suggested_overlap=overlap
        )
        
        return chunk_size, overlap

