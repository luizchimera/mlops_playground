"""Structured logging configuration."""

import logging
import sys

import structlog


def setup_logger(log_level: str = "INFO") -> None:
    """
    Configure structured logging with structlog.
    
    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR).
    """
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.StackInfoRenderer(),
            structlog.dev.set_exc_info,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer()
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
    )


class RequestLogger:
    """Log request/response pairs for monitoring."""

    def __init__(self):
        """Initialize request logger."""
        self.logger = structlog.get_logger(__name__)

    def log_request(
        self,
        request_id: str,
        query: str,
        metadata: dict = None
    ) -> None:
        """
        Log incoming request.
        
        Args:
            request_id: Unique request identifier.
            query: User query.
            metadata: Additional metadata.
        """
        self.logger.info(
            "request_received",
            request_id=request_id,
            query_length=len(query),
            **(metadata or {})
        )

    def log_response(
        self,
        request_id: str,
        response: str,
        latency: float,
        metadata: dict = None
    ) -> None:
        """
        Log response.
        
        Args:
            request_id: Request identifier.
            response: Response text.
            latency: Response latency in seconds.
            metadata: Additional metadata.
        """
        self.logger.info(
            "response_sent",
            request_id=request_id,
            response_length=len(response),
            latency_seconds=latency,
            **(metadata or {})
        )

    def log_error(
        self,
        request_id: str,
        error: str,
        error_type: str = "unknown"
    ) -> None:
        """
        Log error.
        
        Args:
            request_id: Request identifier.
            error: Error message.
            error_type: Type of error.
        """
        self.logger.error(
            "request_error",
            request_id=request_id,
            error=error,
            error_type=error_type
        )

