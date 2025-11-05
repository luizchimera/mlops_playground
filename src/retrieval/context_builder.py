"""Context building from retrieved chunks."""

from typing import Any, Dict, List, Optional

import structlog
import tiktoken

logger = structlog.get_logger(__name__)


class ContextBuilder:
    """Build context from retrieved chunks for LLM."""

    def __init__(
        self,
        max_context_tokens: int = 3000,
        encoding_name: str = "cl100k_base",
        include_sources: bool = True
    ):
        """
        Initialize context builder.
        
        Args:
            max_context_tokens: Maximum tokens in context.
            encoding_name: Tokenizer encoding.
            include_sources: Whether to include source information.
        """
        self.max_context_tokens = max_context_tokens
        self.include_sources = include_sources
        
        # Initialize tokenizer
        try:
            self.tokenizer = tiktoken.get_encoding(encoding_name)
        except Exception:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        
        self.logger = logger.bind(component="ContextBuilder")

    def build_context(
        self,
        results: List[Dict[str, Any]],
        query: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Build context from retrieved results.
        
        Args:
            results: Retrieved chunks with metadata.
            query: Optional query for context.
            
        Returns:
            Dictionary with formatted context and metadata.
        """
        if not results:
            self.logger.warning("no_results_for_context")
            return {
                "context": "",
                "sources": [],
                "token_count": 0,
                "chunks_used": 0
            }
        
        # Sort by relevance score (descending)
        sorted_results = sorted(results, key=lambda x: x["score"], reverse=True)
        
        # Build context incrementally
        context_parts = []
        sources = []
        current_tokens = 0
        chunks_used = 0
        
        for idx, result in enumerate(sorted_results):
            text = result.get("metadata", {}).get("text", "")
            
            if not text:
                continue
            
            # Format chunk
            chunk_text = f"[Document {idx + 1}]\n{text}\n"
            chunk_tokens = self._count_tokens(chunk_text)
            
            # Check if adding this chunk would exceed limit
            if current_tokens + chunk_tokens > self.max_context_tokens:
                self.logger.info(
                    "context_limit_reached",
                    chunks_used=chunks_used,
                    tokens=current_tokens
                )
                break
            
            context_parts.append(chunk_text)
            current_tokens += chunk_tokens
            chunks_used += 1
            
            # Add source information
            if self.include_sources:
                source_info = {
                    "chunk_id": result["id"],
                    "score": result["score"],
                    "source_file": result.get("metadata", {}).get("_source_file", "unknown"),
                    "preview": text[:100] + "..." if len(text) > 100 else text
                }
                sources.append(source_info)
        
        # Combine context
        context = "\n".join(context_parts)
        
        self.logger.info(
            "context_built",
            chunks_used=chunks_used,
            total_tokens=current_tokens,
            avg_score=sum(r["score"] for r in sorted_results[:chunks_used]) / chunks_used if chunks_used > 0 else 0
        )
        
        return {
            "context": context,
            "sources": sources,
            "token_count": current_tokens,
            "chunks_used": chunks_used
        }

    def build_compressed_context(
        self,
        results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Build compressed context (removing redundancy).
        
        Args:
            results: Retrieved chunks.
            
        Returns:
            Compressed context dictionary.
        """
        if not results:
            return {
                "context": "",
                "sources": [],
                "token_count": 0,
                "chunks_used": 0
            }
        
        # Simple deduplication by text similarity
        unique_chunks = []
        seen_texts = set()
        
        for result in results:
            text = result.get("metadata", {}).get("text", "")
            
            # Simple dedup using first 50 chars
            text_signature = text[:50].lower()
            
            if text_signature not in seen_texts:
                unique_chunks.append(result)
                seen_texts.add(text_signature)
        
        self.logger.info(
            "compressed_context",
            original_chunks=len(results),
            unique_chunks=len(unique_chunks)
        )
        
        return self.build_context(unique_chunks)

    def format_context_with_query(
        self,
        context: str,
        query: str
    ) -> str:
        """
        Format context with query for LLM.
        
        Args:
            context: Retrieved context.
            query: User query.
            
        Returns:
            Formatted prompt.
        """
        formatted = f"""Use the following context to answer the question.

Context:
{context}

Question: {query}

Answer based on the context provided:"""
        
        return formatted

    def _count_tokens(self, text: str) -> int:
        """
        Count tokens in text.
        
        Args:
            text: Text to count.
            
        Returns:
            Number of tokens.
        """
        try:
            return len(self.tokenizer.encode(text))
        except Exception:
            # Fallback estimate
            return len(text) // 4

    def truncate_context(self, context: str, max_tokens: Optional[int] = None) -> str:
        """
        Truncate context to fit token limit.
        
        Args:
            context: Context to truncate.
            max_tokens: Maximum tokens (uses default if None).
            
        Returns:
            Truncated context.
        """
        max_tok = max_tokens or self.max_context_tokens
        current_tokens = self._count_tokens(context)
        
        if current_tokens <= max_tok:
            return context
        
        # Truncate by estimating character count
        estimated_chars = (max_tok * 4)  # ~4 chars per token
        truncated = context[:estimated_chars]
        
        # Find last complete sentence
        last_period = truncated.rfind('.')
        if last_period > 0:
            truncated = truncated[:last_period + 1]
        
        self.logger.warning(
            "context_truncated",
            original_tokens=current_tokens,
            max_tokens=max_tok
        )
        
        return truncated

