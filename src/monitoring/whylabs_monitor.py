"""WhyLabs integration for data drift and quality monitoring."""

from datetime import datetime
from typing import Any, Dict, List, Optional

import structlog

# WhyLabs imports (optional dependency)
try:
    import whylogs as why
    from whylogs.api.writer.whylabs import WhyLabsWriter
    WHYLABS_AVAILABLE = True
except ImportError:
    WHYLABS_AVAILABLE = False

logger = structlog.get_logger(__name__)


class WhyLabsMonitor:
    """Monitor queries and responses for drift using WhyLabs."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        org_id: Optional[str] = None,
        dataset_id: str = "rag-queries",
        enabled: bool = True
    ):
        """
        Initialize WhyLabs monitor.
        
        Args:
            api_key: WhyLabs API key.
            org_id: WhyLabs organization ID.
            dataset_id: Dataset identifier.
            enabled: Whether monitoring is enabled.
        """
        self.api_key = api_key
        self.org_id = org_id
        self.dataset_id = dataset_id
        self.enabled = enabled and WHYLABS_AVAILABLE
        
        self.logger = logger.bind(component="WhyLabsMonitor")
        
        if not WHYLABS_AVAILABLE and enabled:
            self.logger.warning("whylabs_not_available")
            self.enabled = False
        
        if self.enabled:
            try:
                # Initialize WhyLabs writer
                self.writer = WhyLabsWriter(
                    org_id=org_id,
                    api_key=api_key,
                    dataset_id=dataset_id
                )
                self.logger.info("whylabs_initialized", dataset_id=dataset_id)
            except Exception as e:
                self.logger.error("whylabs_init_error", error=str(e))
                self.enabled = False

    def log_query(
        self,
        query: str,
        embedding: Optional[List[float]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log query for drift monitoring.
        
        Args:
            query: User query text.
            embedding: Query embedding vector.
            metadata: Additional metadata.
        """
        if not self.enabled:
            return
        
        try:
            # Create profile
            data = {
                "query": query,
                "query_length": len(query),
                "timestamp": datetime.now().isoformat(),
                **(metadata or {})
            }
            
            # If embedding provided, add summary stats
            if embedding:
                import numpy as np
                emb_array = np.array(embedding)
                data["embedding_mean"] = float(emb_array.mean())
                data["embedding_std"] = float(emb_array.std())
                data["embedding_min"] = float(emb_array.min())
                data["embedding_max"] = float(emb_array.max())
            
            # Log to WhyLabs
            results = why.log(data)
            results.writer(self.writer).write()
            
            self.logger.debug("query_logged_to_whylabs")
            
        except Exception as e:
            self.logger.error("whylabs_logging_error", error=str(e))

    def log_response(
        self,
        query: str,
        response: str,
        relevance_scores: List[float],
        metadata: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Log response for quality monitoring.
        
        Args:
            query: User query.
            response: Generated response.
            relevance_scores: Relevance scores from retrieval.
            metadata: Additional metadata.
        """
        if not self.enabled:
            return
        
        try:
            import numpy as np
            
            data = {
                "query": query,
                "response_length": len(response),
                "avg_relevance_score": float(np.mean(relevance_scores)) if relevance_scores else 0.0,
                "min_relevance_score": float(np.min(relevance_scores)) if relevance_scores else 0.0,
                "max_relevance_score": float(np.max(relevance_scores)) if relevance_scores else 0.0,
                "num_retrieved_chunks": len(relevance_scores),
                "timestamp": datetime.now().isoformat(),
                **(metadata or {})
            }
            
            results = why.log(data)
            results.writer(self.writer).write()
            
            self.logger.debug("response_logged_to_whylabs")
            
        except Exception as e:
            self.logger.error("whylabs_response_logging_error", error=str(e))

    def detect_drift(self, threshold: float = 0.1) -> Dict[str, Any]:
        """
        Check for data drift (placeholder - actual implementation requires WhyLabs API).
        
        Args:
            threshold: Drift detection threshold.
            
        Returns:
            Drift detection results.
        """
        if not self.enabled:
            return {"drift_detected": False, "message": "WhyLabs not enabled"}
        
        # This would require WhyLabs API calls to get drift statistics
        # For now, return placeholder
        return {
            "drift_detected": False,
            "message": "Drift detection requires WhyLabs dashboard or API integration"
        }

