"""RAG orchestrator for end-to-end query processing."""

from typing import Any, Dict, List, Optional

import structlog

from ..retrieval.context_builder import ContextBuilder
from ..retrieval.query_processor import QueryProcessor
from ..retrieval.retriever import Retriever
from .openai_client import OpenAIClient
from .prompt_templates import PromptTemplates

logger = structlog.get_logger(__name__)


class RAGOrchestrator:
    """Orchestrate the complete RAG pipeline."""

    def __init__(
        self,
        query_processor: QueryProcessor,
        retriever: Retriever,
        context_builder: ContextBuilder,
        llm_client: OpenAIClient,
        system_prompt_version: str = "v1"
    ):
        """
        Initialize RAG orchestrator.
        
        Args:
            query_processor: Query processor instance.
            retriever: Retriever instance.
            context_builder: Context builder instance.
            llm_client: OpenAI client instance.
            system_prompt_version: Version of system prompt to use.
        """
        self.query_processor = query_processor
        self.retriever = retriever
        self.context_builder = context_builder
        self.llm_client = llm_client
        self.system_prompt_version = system_prompt_version
        self.logger = logger.bind(component="RAGOrchestrator")

    def query(
        self,
        user_query: str,
        top_k: Optional[int] = None,
        include_sources: bool = True,
        filter_dict: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process a complete RAG query.
        
        Args:
            user_query: User's question.
            top_k: Number of chunks to retrieve.
            include_sources: Whether to include source information.
            filter_dict: Optional metadata filters for retrieval.
            
        Returns:
            Dictionary with answer, sources, and metadata.
        """
        self.logger.info("processing_rag_query", query_length=len(user_query))
        
        try:
            # Step 1: Process query
            processed_query = self.query_processor.process(user_query)
            self.logger.debug("query_processed")
            
            # Step 2: Retrieve relevant chunks
            retrieved_results = self.retriever.retrieve(
                query=processed_query,
                top_k=top_k,
                filter_dict=filter_dict
            )
            
            if not retrieved_results:
                self.logger.warning("no_results_retrieved")
                return self._create_fallback_response(user_query)
            
            self.logger.debug("chunks_retrieved", count=len(retrieved_results))
            
            # Step 3: Build context
            context_data = self.context_builder.build_context(
                results=retrieved_results,
                query=processed_query
            )
            
            if not context_data["context"]:
                self.logger.warning("empty_context")
                return self._create_fallback_response(user_query)
            
            self.logger.debug(
                "context_built",
                tokens=context_data["token_count"],
                chunks=context_data["chunks_used"]
            )
            
            # Step 4: Generate response
            system_prompt = PromptTemplates.get_system_prompt(self.system_prompt_version)
            
            if include_sources and context_data["sources"]:
                user_prompt = PromptTemplates.format_with_sources(
                    context=context_data["context"],
                    query=processed_query,
                    sources=context_data["sources"]
                )
            else:
                user_prompt = PromptTemplates.format_rag_prompt(
                    context=context_data["context"],
                    query=processed_query
                )
            
            llm_response = self.llm_client.generate_from_prompt(
                system_prompt=system_prompt,
                user_prompt=user_prompt
            )
            
            self.logger.info(
                "rag_query_complete",
                chunks_used=context_data["chunks_used"],
                context_tokens=context_data["token_count"],
                response_tokens=llm_response["completion_tokens"]
            )
            
            # Step 5: Format response
            response = {
                "answer": llm_response["content"],
                "sources": context_data["sources"] if include_sources else [],
                "metadata": {
                    "chunks_retrieved": len(retrieved_results),
                    "chunks_used": context_data["chunks_used"],
                    "context_tokens": context_data["token_count"],
                    "prompt_tokens": llm_response["prompt_tokens"],
                    "completion_tokens": llm_response["completion_tokens"],
                    "total_tokens": llm_response["total_tokens"],
                    "retrieval_scores": [r["score"] for r in retrieved_results],
                    "avg_relevance_score": sum(r["score"] for r in retrieved_results) / len(retrieved_results)
                }
            }
            
            return response
            
        except ValueError as e:
            self.logger.error("validation_error", error=str(e))
            return {
                "answer": PromptTemplates.get_error_response("generic"),
                "sources": [],
                "metadata": {"error": str(e)},
                "error": True
            }
        except Exception as e:
            self.logger.error("rag_query_error", error=str(e))
            return {
                "answer": PromptTemplates.get_error_response("api_error"),
                "sources": [],
                "metadata": {"error": str(e)},
                "error": True
            }

    def _create_fallback_response(self, query: str) -> Dict[str, Any]:
        """Create fallback response when retrieval fails."""
        return {
            "answer": PromptTemplates.get_fallback_response(),
            "sources": [],
            "metadata": {
                "fallback": True,
                "chunks_retrieved": 0
            }
        }

    def batch_query(
        self,
        queries: List[str],
        top_k: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Process multiple queries.
        
        Args:
            queries: List of queries.
            top_k: Number of chunks per query.
            
        Returns:
            List of responses.
        """
        responses = []
        
        for query in queries:
            response = self.query(query, top_k=top_k)
            responses.append(response)
        
        self.logger.info("batch_query_complete", query_count=len(queries))
        
        return responses

    def get_usage_stats(self) -> Dict[str, Any]:
        """
        Get usage statistics for all components.
        
        Returns:
            Combined usage statistics.
        """
        return {
            "llm": self.llm_client.get_usage_stats(),
            "embeddings": getattr(self.retriever.embeddings_client, 'get_usage_stats', lambda: {})()
        }

