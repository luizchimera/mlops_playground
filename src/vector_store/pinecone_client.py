"""Pinecone client initialization and configuration."""

from typing import Optional

import pinecone
import structlog

logger = structlog.get_logger(__name__)


class PineconeClient:
    """Manage Pinecone connection and index access."""

    def __init__(
        self,
        api_key: str,
        environment: str,
        index_name: str,
        dimension: int = 1536,
        metric: str = "cosine",
        pod_type: str = "s1"
    ):
        """
        Initialize Pinecone client.
        
        Args:
            api_key: Pinecone API key.
            environment: Pinecone environment.
            index_name: Name of the index to use.
            dimension: Dimension of embeddings (1536 for Ada-002).
            metric: Distance metric (cosine, euclidean, dotproduct).
            pod_type: Pinecone pod type.
        """
        self.api_key = api_key
        self.environment = environment
        self.index_name = index_name
        self.dimension = dimension
        self.metric = metric
        self.pod_type = pod_type
        
        self.logger = logger.bind(component="PineconeClient")
        
        # Initialize Pinecone
        self._initialize()

    def _initialize(self) -> None:
        """Initialize Pinecone connection."""
        try:
            pinecone.init(
                api_key=self.api_key,
                environment=self.environment
            )
            self.logger.info(
                "pinecone_initialized",
                environment=self.environment
            )
        except Exception as e:
            self.logger.error(
                "pinecone_initialization_error",
                error=str(e)
            )
            raise

    def get_index(self, namespace: Optional[str] = None):
        """
        Get Pinecone index instance.
        
        Args:
            namespace: Optional namespace for data isolation.
            
        Returns:
            Pinecone index instance.
        """
        try:
            if self.index_name not in pinecone.list_indexes():
                self.logger.warning(
                    "index_not_found",
                    index_name=self.index_name,
                    available_indexes=pinecone.list_indexes()
                )
                raise ValueError(f"Index {self.index_name} does not exist")
            
            index = pinecone.Index(self.index_name)
            
            self.logger.info(
                "connected_to_index",
                index_name=self.index_name,
                namespace=namespace
            )
            
            return index
            
        except Exception as e:
            self.logger.error(
                "index_connection_error",
                index_name=self.index_name,
                error=str(e)
            )
            raise

    def create_index_if_not_exists(self) -> None:
        """Create Pinecone index if it doesn't exist."""
        try:
            existing_indexes = pinecone.list_indexes()
            
            if self.index_name in existing_indexes:
                self.logger.info(
                    "index_already_exists",
                    index_name=self.index_name
                )
                return
            
            pinecone.create_index(
                name=self.index_name,
                dimension=self.dimension,
                metric=self.metric,
                pod_type=self.pod_type
            )
            
            self.logger.info(
                "index_created",
                index_name=self.index_name,
                dimension=self.dimension,
                metric=self.metric,
                pod_type=self.pod_type
            )
            
        except Exception as e:
            self.logger.error(
                "index_creation_error",
                index_name=self.index_name,
                error=str(e)
            )
            raise

    def check_connection(self) -> bool:
        """
        Check if connection to Pinecone is working.
        
        Returns:
            True if connection is successful.
        """
        try:
            indexes = pinecone.list_indexes()
            self.logger.info(
                "connection_check_successful",
                available_indexes=indexes
            )
            return True
        except Exception as e:
            self.logger.error(
                "connection_check_failed",
                error=str(e)
            )
            return False

    def get_index_stats(self) -> dict:
        """
        Get statistics for the index.
        
        Returns:
            Dictionary with index statistics.
        """
        try:
            index = self.get_index()
            stats = index.describe_index_stats()
            
            self.logger.info(
                "index_stats_retrieved",
                total_vector_count=stats.total_vector_count,
                dimension=stats.dimension
            )
            
            return stats
            
        except Exception as e:
            self.logger.error(
                "stats_retrieval_error",
                error=str(e)
            )
            raise

