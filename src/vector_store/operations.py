"""Vector store operations for Pinecone."""

from typing import Any, Dict, List, Optional

import structlog

from .pinecone_client import PineconeClient

logger = structlog.get_logger(__name__)


class VectorOperations:
    """Perform vector operations on Pinecone index."""

    def __init__(
        self,
        pinecone_client: PineconeClient,
        namespace: Optional[str] = None,
        batch_size: int = 100
    ):
        """
        Initialize vector operations.
        
        Args:
            pinecone_client: Pinecone client instance.
            namespace: Namespace for data isolation.
            batch_size: Batch size for upsert operations.
        """
        self.pinecone_client = pinecone_client
        self.namespace = namespace
        self.batch_size = batch_size
        self.index = pinecone_client.get_index(namespace)
        self.logger = logger.bind(component="VectorOperations")

    def upsert_vectors(
        self,
        chunks: List[Dict[str, Any]],
        show_progress: bool = True
    ) -> Dict[str, int]:
        """
        Upsert vectors to Pinecone index.
        
        Args:
            chunks: List of chunks with 'chunk_id', 'embedding', 'text', and 'metadata'.
            show_progress: Whether to log progress.
            
        Returns:
            Dictionary with upsert statistics.
        """
        if not chunks:
            self.logger.warning("no_chunks_to_upsert")
            return {"upserted": 0}
        
        # Prepare vectors for upsert
        vectors = []
        for chunk in chunks:
            vector_id = chunk.get("chunk_id", str(hash(chunk["text"])))
            embedding = chunk.get("embedding")
            
            if embedding is None:
                self.logger.warning(
                    "chunk_missing_embedding",
                    chunk_id=vector_id
                )
                continue
            
            # Prepare metadata (Pinecone has metadata size limits)
            metadata = chunk.get("metadata", {}).copy()
            metadata["text"] = chunk["text"][:1000]  # Truncate text for metadata
            metadata["chunk_index"] = chunk.get("chunk_index", 0)
            
            vectors.append({
                "id": vector_id,
                "values": embedding,
                "metadata": metadata
            })
        
        # Upsert in batches
        upserted_count = 0
        for i in range(0, len(vectors), self.batch_size):
            batch = vectors[i:i + self.batch_size]
            
            try:
                self.index.upsert(
                    vectors=batch,
                    namespace=self.namespace
                )
                upserted_count += len(batch)
                
                if show_progress:
                    self.logger.info(
                        "upserted_batch",
                        batch_number=i // self.batch_size + 1,
                        batch_size=len(batch),
                        total_upserted=upserted_count
                    )
                    
            except Exception as e:
                self.logger.error(
                    "upsert_batch_error",
                    batch_number=i // self.batch_size + 1,
                    error=str(e)
                )
                raise
        
        self.logger.info(
            "upsert_complete",
            total_vectors=upserted_count,
            namespace=self.namespace
        )
        
        return {"upserted": upserted_count}

    def query(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None,
        include_metadata: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Query Pinecone index for similar vectors.
        
        Args:
            query_embedding: Query embedding vector.
            top_k: Number of results to return.
            filter_dict: Optional metadata filter.
            include_metadata: Whether to include metadata in results.
            
        Returns:
            List of matching results with scores.
        """
        try:
            results = self.index.query(
                vector=query_embedding,
                top_k=top_k,
                filter=filter_dict,
                include_metadata=include_metadata,
                namespace=self.namespace
            )
            
            # Format results
            formatted_results = []
            for match in results.matches:
                result = {
                    "id": match.id,
                    "score": match.score,
                    "metadata": match.metadata if include_metadata else {}
                }
                formatted_results.append(result)
            
            self.logger.info(
                "query_executed",
                top_k=top_k,
                results_count=len(formatted_results),
                namespace=self.namespace
            )
            
            return formatted_results
            
        except Exception as e:
            self.logger.error(
                "query_error",
                error=str(e),
                top_k=top_k
            )
            raise

    def delete_vectors(
        self,
        vector_ids: List[str],
        delete_all: bool = False
    ) -> Dict[str, Any]:
        """
        Delete vectors from index.
        
        Args:
            vector_ids: List of vector IDs to delete.
            delete_all: If True, delete all vectors in namespace.
            
        Returns:
            Dictionary with deletion statistics.
        """
        try:
            if delete_all:
                self.index.delete(
                    delete_all=True,
                    namespace=self.namespace
                )
                self.logger.warning(
                    "deleted_all_vectors",
                    namespace=self.namespace
                )
                return {"deleted": "all"}
            
            self.index.delete(
                ids=vector_ids,
                namespace=self.namespace
            )
            
            self.logger.info(
                "deleted_vectors",
                count=len(vector_ids),
                namespace=self.namespace
            )
            
            return {"deleted": len(vector_ids)}
            
        except Exception as e:
            self.logger.error(
                "delete_error",
                error=str(e)
            )
            raise

    def update_metadata(
        self,
        vector_id: str,
        metadata: Dict[str, Any]
    ) -> None:
        """
        Update metadata for a specific vector.
        
        Args:
            vector_id: ID of vector to update.
            metadata: New metadata dictionary.
        """
        try:
            self.index.update(
                id=vector_id,
                set_metadata=metadata,
                namespace=self.namespace
            )
            
            self.logger.info(
                "metadata_updated",
                vector_id=vector_id,
                namespace=self.namespace
            )
            
        except Exception as e:
            self.logger.error(
                "metadata_update_error",
                vector_id=vector_id,
                error=str(e)
            )
            raise

    def fetch_vectors(
        self,
        vector_ids: List[str]
    ) -> Dict[str, Any]:
        """
        Fetch vectors by IDs.
        
        Args:
            vector_ids: List of vector IDs to fetch.
            
        Returns:
            Dictionary of vectors.
        """
        try:
            results = self.index.fetch(
                ids=vector_ids,
                namespace=self.namespace
            )
            
            self.logger.info(
                "fetched_vectors",
                requested=len(vector_ids),
                found=len(results.vectors)
            )
            
            return results.vectors
            
        except Exception as e:
            self.logger.error(
                "fetch_error",
                error=str(e)
            )
            raise

