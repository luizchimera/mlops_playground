"""Retrieval engine for semantic search."""

from typing import Any, Dict, List, Optional

import structlog

from ..embeddings.openai_embeddings import OpenAIEmbeddings
from ..vector_store.operations import VectorOperations

logger = structlog.get_logger(__name__)


class Retriever:
    """Retrieve relevant chunks for a query."""

    def __init__(
        self,
        embeddings_client: OpenAIEmbeddings,
        vector_operations: VectorOperations,
        top_k: int = 5,
        score_threshold: float = 0.7
    ):
        """
        Initialize retriever.
        
        Args:
            embeddings_client: OpenAI embeddings client.
            vector_operations: Pinecone vector operations.
            top_k: Number of results to retrieve.
            score_threshold: Minimum relevance score (0-1).
        """
        self.embeddings_client = embeddings_client
        self.vector_operations = vector_operations
        self.top_k = top_k
        self.score_threshold = score_threshold
        self.logger = logger.bind(component="Retriever")

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant chunks for a query.
        
        Args:
            query: Query string.
            top_k: Override default top_k.
            filter_dict: Optional metadata filters.
            
        Returns:
            List of relevant chunks with scores.
        """
        k = top_k or self.top_k
        
        # Generate query embedding
        self.logger.info("generating_query_embedding", query_length=len(query))
        query_embedding = self.embeddings_client.embed_text(query)
        
        # Query vector store
        self.logger.info("querying_vector_store", top_k=k)
        results = self.vector_operations.query(
            query_embedding=query_embedding,
            top_k=k,
            filter_dict=filter_dict,
            include_metadata=True
        )
        
        # Filter by score threshold
        filtered_results = [
            result for result in results
            if result["score"] >= self.score_threshold
        ]
        
        if len(filtered_results) < len(results):
            self.logger.info(
                "filtered_low_scores",
                original_count=len(results),
                filtered_count=len(filtered_results),
                threshold=self.score_threshold
            )
        
        self.logger.info(
            "retrieval_complete",
            query_length=len(query),
            results_count=len(filtered_results),
            avg_score=sum(r["score"] for r in filtered_results) / len(filtered_results) if filtered_results else 0
        )
        
        return filtered_results

    def retrieve_with_rerank(
        self,
        query: str,
        top_k: Optional[int] = None,
        rerank_top_n: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve with optional re-ranking (placeholder for future enhancement).
        
        Args:
            query: Query string.
            top_k: Number of results to retrieve initially.
            rerank_top_n: Number of results after re-ranking.
            
        Returns:
            Re-ranked results.
        """
        # For now, just do standard retrieval
        # In the future, this could use a cross-encoder for re-ranking
        results = self.retrieve(query, top_k=top_k)
        
        if rerank_top_n and len(results) > rerank_top_n:
            results = results[:rerank_top_n]
        
        return results

    def hybrid_retrieve(
        self,
        query: str,
        keywords: Optional[List[str]] = None,
        top_k: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform hybrid retrieval (semantic + keyword).
        
        Args:
            query: Query string.
            keywords: Optional keywords for filtering.
            top_k: Number of results.
            
        Returns:
            Combined results.
        """
        # Semantic retrieval
        semantic_results = self.retrieve(query, top_k=top_k)
        
        # If keywords provided, could do keyword-based filtering
        # This is a simplified version; production would use BM25 or similar
        if keywords:
            # Filter results that contain keywords
            keyword_filtered = []
            for result in semantic_results:
                text = result.get("metadata", {}).get("text", "").lower()
                if any(kw.lower() in text for kw in keywords):
                    result["keyword_match"] = True
                    keyword_filtered.append(result)
            
            if keyword_filtered:
                self.logger.info(
                    "hybrid_retrieval",
                    semantic_count=len(semantic_results),
                    keyword_filtered_count=len(keyword_filtered)
                )
                return keyword_filtered
        
        return semantic_results

    def get_retrieval_stats(self, results: List[Dict[str, Any]]) -> Dict[str, float]:
        """
        Calculate retrieval statistics.
        
        Args:
            results: Retrieved results.
            
        Returns:
            Dictionary with statistics.
        """
        if not results:
            return {
                "count": 0,
                "avg_score": 0.0,
                "min_score": 0.0,
                "max_score": 0.0
            }
        
        scores = [r["score"] for r in results]
        
        return {
            "count": len(results),
            "avg_score": sum(scores) / len(scores),
            "min_score": min(scores),
            "max_score": max(scores)
        }

