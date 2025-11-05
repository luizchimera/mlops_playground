"""Text chunking strategies for RAG pipeline."""

import hashlib
from typing import Any, Dict, List, Optional

import structlog
import tiktoken
from langchain.text_splitter import RecursiveCharacterTextSplitter

logger = structlog.get_logger(__name__)


class TextChunker:
    """Split text into chunks for embedding and retrieval."""

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        strategy: str = "recursive",
        encoding_name: str = "cl100k_base"
    ):
        """
        Initialize text chunker.
        
        Args:
            chunk_size: Target size of each chunk in tokens.
            chunk_overlap: Overlap between consecutive chunks in tokens.
            strategy: Chunking strategy ('recursive', 'fixed', 'semantic').
            encoding_name: Tokenizer encoding to use.
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.strategy = strategy
        self.encoding_name = encoding_name
        
        # Initialize tokenizer
        try:
            self.tokenizer = tiktoken.get_encoding(encoding_name)
        except Exception as e:
            logger.warning(f"Could not load encoding {encoding_name}, using cl100k_base")
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        
        # Initialize text splitter
        if strategy == "recursive":
            self.splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size * 4,  # Approximate chars per token
                chunk_overlap=chunk_overlap * 4,
                length_function=self._token_length,
                separators=["\n\n", "\n", ". ", " ", ""]
            )
        else:
            self.splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size * 4,
                chunk_overlap=chunk_overlap * 4,
                length_function=self._token_length
            )
        
        self.logger = logger.bind(component="TextChunker")

    def chunk_text(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Split text into chunks.
        
        Args:
            text: Text to chunk.
            metadata: Metadata to attach to chunks.
            
        Returns:
            List of chunks with metadata.
        """
        if not text or not text.strip():
            self.logger.warning("empty_text_provided")
            return []
        
        # Split text
        text_chunks = self.splitter.split_text(text)
        
        # Create chunk objects with metadata
        chunks = []
        for idx, chunk_text in enumerate(text_chunks):
            chunk = {
                "text": chunk_text,
                "chunk_index": idx,
                "chunk_id": self._generate_chunk_id(chunk_text, idx),
                "token_count": self._token_length(chunk_text),
                "metadata": metadata or {}
            }
            chunks.append(chunk)
        
        self.logger.info(
            "chunked_text",
            original_length=len(text),
            num_chunks=len(chunks),
            avg_chunk_size=sum(c["token_count"] for c in chunks) / len(chunks) if chunks else 0
        )
        
        return chunks

    def chunk_documents(
        self,
        documents: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Chunk multiple documents.
        
        Args:
            documents: List of documents with 'text' and 'metadata' fields.
            
        Returns:
            List of all chunks from all documents.
        """
        all_chunks = []
        
        for doc_idx, document in enumerate(documents):
            text = document.get("text", "")
            metadata = document.get("metadata", {})
            
            # Add document index to metadata
            metadata["document_index"] = doc_idx
            
            chunks = self.chunk_text(text, metadata)
            all_chunks.extend(chunks)
        
        self.logger.info(
            "chunked_documents",
            num_documents=len(documents),
            total_chunks=len(all_chunks)
        )
        
        return all_chunks

    def _token_length(self, text: str) -> int:
        """
        Calculate token length of text.
        
        Args:
            text: Text to measure.
            
        Returns:
            Number of tokens.
        """
        try:
            return len(self.tokenizer.encode(text))
        except Exception:
            # Fallback to approximate count
            return len(text) // 4

    def _generate_chunk_id(self, text: str, index: int) -> str:
        """
        Generate unique ID for chunk.
        
        Args:
            text: Chunk text.
            index: Chunk index.
            
        Returns:
            Unique chunk ID.
        """
        content = f"{text}{index}".encode('utf-8')
        return hashlib.md5(content).hexdigest()

    def chunk_with_semantic_boundaries(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Chunk text while preserving semantic boundaries.
        
        This is useful for structured data where you want to preserve
        complete logical units (e.g., complete JSON objects, paragraphs).
        
        Args:
            text: Text to chunk.
            metadata: Metadata to attach.
            
        Returns:
            List of semantic chunks.
        """
        # Split by double newlines (paragraphs) first
        paragraphs = text.split("\n\n")
        
        chunks = []
        current_chunk = ""
        current_tokens = 0
        
        for para in paragraphs:
            para_tokens = self._token_length(para)
            
            # If paragraph fits in current chunk
            if current_tokens + para_tokens <= self.chunk_size:
                current_chunk += "\n\n" + para if current_chunk else para
                current_tokens += para_tokens
            else:
                # Save current chunk if not empty
                if current_chunk:
                    chunk = {
                        "text": current_chunk,
                        "chunk_index": len(chunks),
                        "chunk_id": self._generate_chunk_id(current_chunk, len(chunks)),
                        "token_count": current_tokens,
                        "metadata": metadata or {}
                    }
                    chunks.append(chunk)
                
                # If paragraph is too large, split it
                if para_tokens > self.chunk_size:
                    sub_chunks = self.chunk_text(para, metadata)
                    chunks.extend(sub_chunks)
                    current_chunk = ""
                    current_tokens = 0
                else:
                    current_chunk = para
                    current_tokens = para_tokens
        
        # Add remaining chunk
        if current_chunk:
            chunk = {
                "text": current_chunk,
                "chunk_index": len(chunks),
                "chunk_id": self._generate_chunk_id(current_chunk, len(chunks)),
                "token_count": current_tokens,
                "metadata": metadata or {}
            }
            chunks.append(chunk)
        
        return chunks

