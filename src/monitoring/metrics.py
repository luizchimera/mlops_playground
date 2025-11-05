"""Prometheus metrics for RAG system."""

from prometheus_client import Counter, Histogram, Gauge


class RAGMetrics:
    """Prometheus metrics for RAG system monitoring."""

    # Request metrics
    requests_total = Counter(
        'rag_requests_total',
        'Total number of RAG requests',
        ['endpoint', 'status']
    )

    # Latency metrics
    query_latency = Histogram(
        'rag_query_latency_seconds',
        'End-to-end query latency',
        buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0]
    )

    retrieval_latency = Histogram(
        'rag_retrieval_latency_seconds',
        'Pinecone retrieval latency',
        buckets=[0.05, 0.1, 0.2, 0.5, 1.0, 2.0]
    )

    llm_latency = Histogram(
        'rag_llm_latency_seconds',
        'LLM generation latency',
        buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 20.0]
    )

    # Error metrics
    errors_total = Counter(
        'rag_errors_total',
        'Total number of errors',
        ['error_type', 'endpoint']
    )

    # Token usage metrics
    tokens_used_total = Counter(
        'rag_tokens_used_total',
        'Total OpenAI tokens consumed',
        ['token_type']  # 'prompt' or 'completion'
    )

    # Retrieval metrics
    retrieval_relevance_score = Histogram(
        'rag_retrieval_relevance_score',
        'Average relevance score of retrieved chunks',
        buckets=[0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0]
    )

    chunks_retrieved = Histogram(
        'rag_chunks_retrieved',
        'Number of chunks retrieved per query',
        buckets=[1, 2, 3, 5, 10, 15, 20]
    )

    # System metrics
    vector_store_size = Gauge(
        'rag_vector_store_size',
        'Number of vectors in store'
    )

    @classmethod
    def record_query(cls, latency: float, status: str = "success"):
        """Record query metrics."""
        cls.requests_total.labels(endpoint="query", status=status).inc()
        cls.query_latency.observe(latency)

    @classmethod
    def record_retrieval(cls, latency: float, avg_score: float, num_chunks: int):
        """Record retrieval metrics."""
        cls.retrieval_latency.observe(latency)
        cls.retrieval_relevance_score.observe(avg_score)
        cls.chunks_retrieved.observe(num_chunks)

    @classmethod
    def record_llm_generation(cls, latency: float, prompt_tokens: int, completion_tokens: int):
        """Record LLM generation metrics."""
        cls.llm_latency.observe(latency)
        cls.tokens_used_total.labels(token_type="prompt").inc(prompt_tokens)
        cls.tokens_used_total.labels(token_type="completion").inc(completion_tokens)

    @classmethod
    def record_error(cls, error_type: str, endpoint: str = "query"):
        """Record error metrics."""
        cls.errors_total.labels(error_type=error_type, endpoint=endpoint).inc()

    @classmethod
    def update_vector_store_size(cls, size: int):
        """Update vector store size metric."""
        cls.vector_store_size.set(size)

