"""OpenAI embedding generation with caching and rate limiting."""

import hashlib
import time
from typing import Dict, List, Optional

import openai
import structlog
from tenacity import retry, stop_after_attempt, wait_exponential

logger = structlog.get_logger(__name__)


class OpenAIEmbeddings:
    """Generate embeddings using OpenAI API with caching and error handling."""

    def __init__(
        self,
        api_key: str,
        model: str = "text-embedding-ada-002",
        batch_size: int = 100,
        max_retries: int = 3,
        cache_enabled: bool = True
    ):
        """
        Initialize OpenAI embeddings client.
        
        Args:
            api_key: OpenAI API key.
            model: Embedding model to use.
            batch_size: Maximum texts per API request.
            max_retries: Number of retry attempts on failure.
            cache_enabled: Whether to cache embeddings.
        """
        self.api_key = api_key
        self.model = model
        self.batch_size = batch_size
        self.max_retries = max_retries
        self.cache_enabled = cache_enabled
        
        # Initialize OpenAI client
        openai.api_key = api_key
        
        # Cache for embeddings
        self._cache: Dict[str, List[float]] = {}
        
        # Usage tracking
        self.total_tokens = 0
        self.total_requests = 0
        
        self.logger = logger.bind(component="OpenAIEmbeddings")

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed.
            
        Returns:
            Embedding vector.
        """
        # Check cache
        if self.cache_enabled:
            cache_key = self._get_cache_key(text)
            if cache_key in self._cache:
                self.logger.debug("cache_hit", text_length=len(text))
                return self._cache[cache_key]
        
        # Generate embedding
        try:
            response = openai.embeddings.create(
                model=self.model,
                input=text
            )
            
            embedding = response.data[0].embedding
            
            # Update tracking
            self.total_tokens += response.usage.total_tokens
            self.total_requests += 1
            
            # Cache result
            if self.cache_enabled:
                self._cache[cache_key] = embedding
            
            self.logger.debug(
                "generated_embedding",
                text_length=len(text),
                tokens_used=response.usage.total_tokens,
                dimension=len(embedding)
            )
            
            return embedding
            
        except Exception as e:
            self.logger.error(
                "embedding_generation_error",
                error=str(e),
                text_length=len(text)
            )
            raise

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts efficiently.
        
        Args:
            texts: List of texts to embed.
            
        Returns:
            List of embedding vectors.
        """
        if not texts:
            return []
        
        embeddings = []
        
        # Process in batches
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            batch_embeddings = self._embed_batch_internal(batch)
            embeddings.extend(batch_embeddings)
            
            # Rate limiting: small delay between batches
            if i + self.batch_size < len(texts):
                time.sleep(0.1)
        
        self.logger.info(
            "embedded_batch",
            total_texts=len(texts),
            batches=len(texts) // self.batch_size + 1,
            total_tokens=self.total_tokens
        )
        
        return embeddings

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def _embed_batch_internal(self, texts: List[str]) -> List[List[float]]:
        """
        Internal method to embed a single batch with retry logic.
        
        Args:
            texts: Batch of texts.
            
        Returns:
            List of embeddings.
        """
        # Check cache for each text
        embeddings = []
        texts_to_embed = []
        cache_indices = []
        
        for idx, text in enumerate(texts):
            if self.cache_enabled:
                cache_key = self._get_cache_key(text)
                if cache_key in self._cache:
                    embeddings.append((idx, self._cache[cache_key]))
                    continue
            
            texts_to_embed.append(text)
            cache_indices.append(idx)
        
        # Generate embeddings for uncached texts
        if texts_to_embed:
            try:
                response = openai.embeddings.create(
                    model=self.model,
                    input=texts_to_embed
                )
                
                # Extract embeddings and cache
                for i, data in enumerate(response.data):
                    embedding = data.embedding
                    original_idx = cache_indices[i]
                    embeddings.append((original_idx, embedding))
                    
                    # Cache
                    if self.cache_enabled:
                        cache_key = self._get_cache_key(texts_to_embed[i])
                        self._cache[cache_key] = embedding
                
                # Update tracking
                self.total_tokens += response.usage.total_tokens
                self.total_requests += 1
                
            except Exception as e:
                self.logger.error(
                    "batch_embedding_error",
                    error=str(e),
                    batch_size=len(texts_to_embed)
                )
                raise
        
        # Sort by original index and extract embeddings
        embeddings.sort(key=lambda x: x[0])
        return [emb for _, emb in embeddings]

    def _get_cache_key(self, text: str) -> str:
        """
        Generate cache key for text.
        
        Args:
            text: Text to hash.
            
        Returns:
            Cache key.
        """
        return hashlib.md5(text.encode('utf-8')).hexdigest()

    def get_usage_stats(self) -> Dict[str, int]:
        """
        Get API usage statistics.
        
        Returns:
            Dictionary with usage stats.
        """
        return {
            "total_requests": self.total_requests,
            "total_tokens": self.total_tokens,
            "cached_embeddings": len(self._cache),
            "estimated_cost_usd": self.total_tokens * 0.0001 / 1000  # $0.0001 per 1K tokens
        }

    def clear_cache(self) -> None:
        """Clear the embedding cache."""
        self._cache.clear()
        self.logger.info("cleared_embedding_cache")

