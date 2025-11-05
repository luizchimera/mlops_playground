"""Pydantic models for API requests and responses."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Request model for query endpoint."""
    
    query: str = Field(..., description="User query", min_length=1, max_length=1000)
    top_k: Optional[int] = Field(5, description="Number of chunks to retrieve", ge=1, le=20)
    include_sources: bool = Field(True, description="Whether to include source information")
    filters: Optional[Dict[str, Any]] = Field(None, description="Metadata filters for retrieval")


class SourceInfo(BaseModel):
    """Source information for a result."""
    
    chunk_id: str
    score: float
    source_file: Optional[str] = None
    preview: Optional[str] = None


class QueryResponse(BaseModel):
    """Response model for query endpoint."""
    
    answer: str = Field(..., description="Generated answer")
    sources: List[SourceInfo] = Field(default_factory=list, description="Source documents")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Query metadata")
    latency_seconds: float = Field(..., description="Query processing latency")


class IngestRequest(BaseModel):
    """Request model for document ingestion."""
    
    documents: Optional[List[Dict[str, Any]]] = Field(None, description="Documents to ingest")
    file_path: Optional[str] = Field(None, description="Path to JSON file to ingest")


class IngestResponse(BaseModel):
    """Response model for ingestion."""
    
    success: bool = Field(..., description="Whether ingestion succeeded")
    documents_processed: int = Field(..., description="Number of documents processed")
    chunks_created: int = Field(..., description="Number of chunks created")
    vectors_upserted: int = Field(..., description="Number of vectors upserted")
    latency_seconds: float = Field(..., description="Ingestion latency")


class HealthResponse(BaseModel):
    """Response model for health check."""
    
    status: str = Field(..., description="Service status")
    version: str = Field(..., description="API version")
    timestamp: float = Field(..., description="Current timestamp")


class ErrorResponse(BaseModel):
    """Response model for errors."""
    
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Detailed error information")
    timestamp: float = Field(..., description="Error timestamp")

