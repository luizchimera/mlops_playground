"""Pinecone index management utilities."""

from typing import Dict, List, Optional

import pinecone
import structlog

logger = structlog.get_logger(__name__)


class IndexManager:
    """Manage Pinecone indexes programmatically."""

    def __init__(self, api_key: str, environment: str):
        """
        Initialize index manager.
        
        Args:
            api_key: Pinecone API key.
            environment: Pinecone environment.
        """
        self.api_key = api_key
        self.environment = environment
        self.logger = logger.bind(component="IndexManager")
        
        # Initialize Pinecone
        pinecone.init(api_key=api_key, environment=environment)

    def list_indexes(self) -> List[str]:
        """
        List all available indexes.
        
        Returns:
            List of index names.
        """
        try:
            indexes = pinecone.list_indexes()
            self.logger.info("listed_indexes", count=len(indexes))
            return indexes
        except Exception as e:
            self.logger.error("list_indexes_error", error=str(e))
            raise

    def create_index(
        self,
        name: str,
        dimension: int = 1536,
        metric: str = "cosine",
        pod_type: str = "s1",
        replicas: int = 1,
        shards: int = 1
    ) -> None:
        """
        Create a new Pinecone index.
        
        Args:
            name: Index name.
            dimension: Embedding dimension.
            metric: Distance metric.
            pod_type: Pod type.
            replicas: Number of replicas.
            shards: Number of shards.
        """
        try:
            if name in pinecone.list_indexes():
                self.logger.warning("index_already_exists", index_name=name)
                return
            
            pinecone.create_index(
                name=name,
                dimension=dimension,
                metric=metric,
                pod_type=pod_type,
                replicas=replicas,
                shards=shards
            )
            
            self.logger.info(
                "index_created",
                name=name,
                dimension=dimension,
                metric=metric,
                pod_type=pod_type
            )
            
        except Exception as e:
            self.logger.error(
                "create_index_error",
                name=name,
                error=str(e)
            )
            raise

    def delete_index(self, name: str) -> None:
        """
        Delete an index.
        
        Args:
            name: Index name to delete.
        """
        try:
            if name not in pinecone.list_indexes():
                self.logger.warning("index_not_found", index_name=name)
                return
            
            pinecone.delete_index(name)
            self.logger.info("index_deleted", name=name)
            
        except Exception as e:
            self.logger.error(
                "delete_index_error",
                name=name,
                error=str(e)
            )
            raise

    def describe_index(self, name: str) -> Dict:
        """
        Get detailed information about an index.
        
        Args:
            name: Index name.
            
        Returns:
            Dictionary with index details.
        """
        try:
            description = pinecone.describe_index(name)
            self.logger.info("described_index", name=name)
            return description
            
        except Exception as e:
            self.logger.error(
                "describe_index_error",
                name=name,
                error=str(e)
            )
            raise

    def get_index_stats(self, name: str) -> Dict:
        """
        Get statistics for an index.
        
        Args:
            name: Index name.
            
        Returns:
            Dictionary with index statistics.
        """
        try:
            index = pinecone.Index(name)
            stats = index.describe_index_stats()
            
            self.logger.info(
                "index_stats",
                name=name,
                total_vectors=stats.total_vector_count,
                dimension=stats.dimension
            )
            
            return {
                "total_vector_count": stats.total_vector_count,
                "dimension": stats.dimension,
                "index_fullness": stats.index_fullness,
                "namespaces": stats.namespaces
            }
            
        except Exception as e:
            self.logger.error(
                "get_stats_error",
                name=name,
                error=str(e)
            )
            raise

    def check_index_health(self, name: str) -> bool:
        """
        Check if index is healthy and accessible.
        
        Args:
            name: Index name.
            
        Returns:
            True if index is healthy.
        """
        try:
            if name not in pinecone.list_indexes():
                self.logger.error("index_not_found", name=name)
                return False
            
            index = pinecone.Index(name)
            stats = index.describe_index_stats()
            
            # Basic health check
            is_healthy = stats.dimension > 0
            
            self.logger.info(
                "health_check",
                name=name,
                healthy=is_healthy
            )
            
            return is_healthy
            
        except Exception as e:
            self.logger.error(
                "health_check_error",
                name=name,
                error=str(e)
            )
            return False

