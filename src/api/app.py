"""FastAPI application setup."""

import time
from contextlib import asynccontextmanager
from typing import Optional

import structlog
from fastapi import FastAPI, HTTPException, Security
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import APIKeyHeader
from prometheus_client import make_asgi_app

from ..chunking.chunker import TextChunker
from ..data_loader.json_loader import JSONLoader
from ..data_loader.preprocessor import DataPreprocessor
from ..embeddings.openai_embeddings import OpenAIEmbeddings
from ..embeddings.pipeline import EmbeddingPipeline
from ..llm.openai_client import OpenAIClient
from ..llm.rag_orchestrator import RAGOrchestrator
from ..retrieval.context_builder import ContextBuilder
from ..retrieval.query_processor import QueryProcessor
from ..retrieval.retriever import Retriever
from ..vector_store.operations import VectorOperations
from ..vector_store.pinecone_client import PineconeClient
from config.settings import rag_config, settings
from .response_models import (
    ErrorResponse,
    HealthResponse,
    IngestRequest,
    IngestResponse,
    QueryRequest,
    QueryResponse,
)

logger = structlog.get_logger(__name__)

# Global state
app_state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown."""
    # Startup
    logger.info("application_starting")
    
    # Initialize components
    try:
        # Pinecone
        pinecone_client = PineconeClient(
            api_key=settings.pinecone_api_key,
            environment=settings.pinecone_environment,
            index_name=settings.pinecone_index_name,
            **rag_config["pinecone"]
        )
        pinecone_client.create_index_if_not_exists()
        
        # Vector operations
        vector_ops = VectorOperations(
            pinecone_client=pinecone_client,
            namespace=rag_config["pinecone"]["namespace"]
        )
        
        # Embeddings
        embeddings_client = OpenAIEmbeddings(
            api_key=settings.openai_api_key,
            **rag_config["embeddings"]
        )
        
        # LLM
        llm_client = OpenAIClient(
            api_key=settings.openai_api_key,
            **rag_config["llm"]
        )
        
        # Query processor
        query_processor = QueryProcessor(
            max_query_length=rag_config["api"]["max_query_length"]
        )
        
        # Retriever
        retriever = Retriever(
            embeddings_client=embeddings_client,
            vector_operations=vector_ops,
            **rag_config["retrieval"]
        )
        
        # Context builder
        context_builder = ContextBuilder(
            max_context_tokens=rag_config["retrieval"]["max_context_tokens"]
        )
        
        # RAG orchestrator
        rag_orchestrator = RAGOrchestrator(
            query_processor=query_processor,
            retriever=retriever,
            context_builder=context_builder,
            llm_client=llm_client
        )
        
        # Data loading components
        json_loader = JSONLoader()
        preprocessor = DataPreprocessor()
        chunker = TextChunker(**rag_config["chunking"])
        embedding_pipeline = EmbeddingPipeline(embeddings_client)
        
        # Store in app state
        app_state["rag_orchestrator"] = rag_orchestrator
        app_state["vector_ops"] = vector_ops
        app_state["json_loader"] = json_loader
        app_state["preprocessor"] = preprocessor
        app_state["chunker"] = chunker
        app_state["embedding_pipeline"] = embedding_pipeline
        app_state["embeddings_client"] = embeddings_client
        app_state["llm_client"] = llm_client
        
        logger.info("application_started_successfully")
        
    except Exception as e:
        logger.error("application_startup_failed", error=str(e))
        raise
    
    yield
    
    # Shutdown
    logger.info("application_shutting_down")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(
        title="RAG MLOps API",
        description="Production-ready RAG system with monitoring",
        version="0.1.0",
        lifespan=lifespan
    )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Mount Prometheus metrics
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)
    
    # API Key security
    api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
    
    async def verify_api_key(api_key: Optional[str] = Security(api_key_header)):
        """Verify API key."""
        if not api_key or api_key != settings.api_key:
            raise HTTPException(status_code=403, detail="Invalid API key")
        return api_key
    
    # Routes
    @app.get("/health", response_model=HealthResponse)
    async def health_check():
        """Health check endpoint."""
        return HealthResponse(
            status="healthy",
            version="0.1.0",
            timestamp=time.time()
        )
    
    @app.post("/query", response_model=QueryResponse)
    async def query(
        request: QueryRequest,
        api_key: str = Security(verify_api_key)
    ):
        """
        Query the RAG system.
        
        Args:
            request: Query request with question and parameters.
            api_key: API key for authentication.
            
        Returns:
            QueryResponse with answer and sources.
        """
        start_time = time.time()
        
        try:
            rag_orchestrator = app_state["rag_orchestrator"]
            
            response = rag_orchestrator.query(
                user_query=request.query,
                top_k=request.top_k,
                include_sources=request.include_sources,
                filter_dict=request.filters
            )
            
            latency = time.time() - start_time
            
            return QueryResponse(
                answer=response["answer"],
                sources=response.get("sources", []),
                metadata=response.get("metadata", {}),
                latency_seconds=latency
            )
            
        except Exception as e:
            logger.error("query_endpoint_error", error=str(e))
            raise HTTPException(
                status_code=500,
                detail=f"Query processing failed: {str(e)}"
            )
    
    @app.post("/ingest", response_model=IngestResponse)
    async def ingest(
        request: IngestRequest,
        api_key: str = Security(verify_api_key)
    ):
        """
        Ingest new documents into the system.
        
        Args:
            request: Ingest request with documents.
            api_key: API key for authentication.
            
        Returns:
            IngestResponse with ingestion statistics.
        """
        start_time = time.time()
        
        try:
            json_loader = app_state["json_loader"]
            preprocessor = app_state["preprocessor"]
            chunker = app_state["chunker"]
            embedding_pipeline = app_state["embedding_pipeline"]
            vector_ops = app_state["vector_ops"]
            
            # Load documents
            if request.file_path:
                # Load from file
                document = json_loader.load_file(request.file_path)
                documents = [document]
            elif request.documents:
                # Load from request
                documents = request.documents
            else:
                raise ValueError("No documents or file_path provided")
            
            # Preprocess
            processed_docs = preprocessor.preprocess_batch(documents)
            
            # Chunk
            chunks = chunker.chunk_documents(processed_docs)
            
            # Generate embeddings
            chunks_with_embeddings = embedding_pipeline.process_chunks(
                chunks,
                show_progress=False
            )
            
            # Upsert to Pinecone
            result = vector_ops.upsert_vectors(
                chunks_with_embeddings,
                show_progress=False
            )
            
            latency = time.time() - start_time
            
            return IngestResponse(
                success=True,
                documents_processed=len(documents),
                chunks_created=len(chunks),
                vectors_upserted=result["upserted"],
                latency_seconds=latency
            )
            
        except Exception as e:
            logger.error("ingest_endpoint_error", error=str(e))
            raise HTTPException(
                status_code=500,
                detail=f"Ingestion failed: {str(e)}"
            )
    
    @app.get("/stats")
    async def get_stats(api_key: str = Security(verify_api_key)):
        """Get usage statistics."""
        try:
            rag_orchestrator = app_state["rag_orchestrator"]
            stats = rag_orchestrator.get_usage_stats()
            
            return {
                "status": "success",
                "statistics": stats
            }
            
        except Exception as e:
            logger.error("stats_endpoint_error", error=str(e))
            raise HTTPException(
                status_code=500,
                detail=f"Stats retrieval failed: {str(e)}"
            )
    
    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

