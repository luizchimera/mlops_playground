"""Embedding generation pipeline for processing chunks."""

from typing import Any, Dict, List

import structlog
from tqdm import tqdm

from .openai_embeddings import OpenAIEmbeddings

logger = structlog.get_logger(__name__)


class EmbeddingPipeline:
    """Pipeline for generating embeddings from text chunks."""

    def __init__(self, embeddings_client: OpenAIEmbeddings):
        """
        Initialize embedding pipeline.
        
        Args:
            embeddings_client: OpenAI embeddings client.
        """
        self.embeddings_client = embeddings_client
        self.logger = logger.bind(component="EmbeddingPipeline")

    def process_chunks(
        self,
        chunks: List[Dict[str, Any]],
        show_progress: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Generate embeddings for all chunks.
        
        Args:
            chunks: List of chunks with 'text' field.
            show_progress: Whether to show progress bar.
            
        Returns:
            List of chunks with added 'embedding' field.
        """
        if not chunks:
            self.logger.warning("no_chunks_to_process")
            return []
        
        self.logger.info("processing_chunks", total_chunks=len(chunks))
        
        # Extract texts
        texts = [chunk["text"] for chunk in chunks]
        
        # Generate embeddings
        if show_progress:
            self.logger.info("generating_embeddings")
            embeddings = []
            for i in tqdm(range(0, len(texts), self.embeddings_client.batch_size), desc="Generating embeddings"):
                batch = texts[i:i + self.embeddings_client.batch_size]
                batch_embeddings = self.embeddings_client.embed_batch(batch)
                embeddings.extend(batch_embeddings)
        else:
            embeddings = self.embeddings_client.embed_batch(texts)
        
        # Validate dimensions
        expected_dim = 1536  # Ada-002 dimension
        for i, emb in enumerate(embeddings):
            if len(emb) != expected_dim:
                raise ValueError(
                    f"Invalid embedding dimension for chunk {i}: "
                    f"expected {expected_dim}, got {len(emb)}"
                )
        
        # Add embeddings to chunks
        for chunk, embedding in zip(chunks, embeddings):
            chunk["embedding"] = embedding
        
        # Log statistics
        usage_stats = self.embeddings_client.get_usage_stats()
        self.logger.info(
            "embeddings_generated",
            total_chunks=len(chunks),
            **usage_stats
        )
        
        return chunks

    def process_single_text(self, text: str, metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Process a single text and generate embedding.
        
        Args:
            text: Text to process.
            metadata: Optional metadata.
            
        Returns:
            Dictionary with text, embedding, and metadata.
        """
        embedding = self.embeddings_client.embed_text(text)
        
        return {
            "text": text,
            "embedding": embedding,
            "metadata": metadata or {}
        }

    def validate_embeddings(self, chunks: List[Dict[str, Any]]) -> bool:
        """
        Validate that all chunks have valid embeddings.
        
        Args:
            chunks: Chunks to validate.
            
        Returns:
            True if all embeddings are valid.
        """
        expected_dim = 1536
        
        for i, chunk in enumerate(chunks):
            if "embedding" not in chunk:
                self.logger.error("missing_embedding", chunk_index=i)
                return False
            
            embedding = chunk["embedding"]
            if not isinstance(embedding, list):
                self.logger.error(
                    "invalid_embedding_type",
                    chunk_index=i,
                    type=type(embedding)
                )
                return False
            
            if len(embedding) != expected_dim:
                self.logger.error(
                    "invalid_embedding_dimension",
                    chunk_index=i,
                    dimension=len(embedding),
                    expected=expected_dim
                )
                return False
        
        return True

