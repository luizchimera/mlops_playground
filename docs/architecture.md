# RAG MLOps System Architecture

## Overview

This document describes the architecture of the production-ready RAG (Retrieval Augmented Generation) system.

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                         User/Client                          │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                     API Gateway / Load Balancer              │
│                  (AWS API Gateway / ALB)                      │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                      FastAPI Application                      │
│                    (AWS Lambda / ECS)                         │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              RAG Orchestrator                         │  │
│  │  ┌────────────────────────────────────────────────┐  │  │
│  │  │ 1. Query Processor                             │  │  │
│  │  │ 2. Embeddings Generation (OpenAI)              │  │  │
│  │  │ 3. Vector Search (Pinecone)                    │  │  │
│  │  │ 4. Context Builder                             │  │  │
│  │  │ 5. LLM Generation (GPT-3.5)                    │  │  │
│  │  └────────────────────────────────────────────────┘  │  │
│  └──────────────────────────────────────────────────────┘  │
└────────┬─────────────┬──────────────┬─────────────┬─────────┘
         │             │              │             │
         ▼             ▼              ▼             ▼
   ┌─────────┐  ┌──────────┐   ┌─────────┐   ┌──────────┐
   │ OpenAI  │  │ Pinecone │   │WhyLabs  │   │Prometheus│
   │   API   │  │  Vector  │   │  Drift  │   │ Metrics  │
   │         │  │   Store  │   │ Monitor │   │          │
   └─────────┘  └──────────┘   └─────────┘   └─────┬────┘
                                                     │
                                                     ▼
                                              ┌──────────┐
                                              │ Grafana  │
                                              │Dashboard │
                                              └──────────┘
```

## Components

### 1. API Layer

**FastAPI Application**
- RESTful API endpoints for queries and document ingestion
- Request validation and sanitization
- API key authentication
- CORS configuration
- Prometheus metrics export

**Key Endpoints:**
- `POST /query` - Main RAG query endpoint
- `POST /ingest` - Document ingestion
- `GET /health` - Health check
- `GET /metrics` - Prometheus metrics
- `GET /stats` - Usage statistics

### 2. Data Ingestion Pipeline

```
JSON Documents → Loader → Preprocessor → Chunker → Embeddings → Vector Store
```

**JSON Loader**
- File and directory loading
- Schema validation
- Error handling for malformed data
- Metadata extraction

**Preprocessor**
- Flatten nested JSON structures
- Convert to natural language text
- Preserve metadata for filtering
- Text cleaning and normalization

**Chunker**
- Recursive character splitting
- Semantic boundary preservation
- Configurable chunk size and overlap
- Token counting with tiktoken

**Embedding Pipeline**
- Batch processing (100 texts/request)
- Caching to avoid redundant API calls
- Rate limiting and retries
- Cost tracking

### 3. RAG Query Pipeline

```
User Query → Query Processor → Embeddings → Retrieval → Context Builder → LLM → Response
```

**Query Processor**
- Input sanitization
- Length validation
- Prompt injection detection
- Keyword extraction

**Retriever**
- Generate query embedding (OpenAI Ada-002)
- Semantic search in Pinecone
- Score thresholding
- Top-K selection
- Optional re-ranking

**Context Builder**
- Aggregate retrieved chunks
- Token limit management (4096 for GPT-3.5)
- Context compression
- Source citation

**LLM Client**
- GPT-3.5-turbo generation
- System and user prompt formatting
- Temperature and parameter control
- Token usage tracking
- Cost estimation

### 4. Vector Store (Pinecone)

**Index Configuration:**
- Dimension: 1536 (Ada-002)
- Metric: Cosine similarity
- Pod type: s1 (starter) / p1 (production)
- Namespace separation for environments

**Operations:**
- Upsert: Batch upload with metadata
- Query: Similarity search with filters
- Update: Metadata modifications
- Delete: By ID or filter
- Stats: Index health monitoring

### 5. Monitoring & Observability

**Prometheus Metrics**
- Request rate and latency (P50, P95, P99)
- Error rates by type
- Token usage and cost
- Retrieval relevance scores
- Vector store size

**Structured Logging**
- JSON format with structlog
- Request/response tracing
- Error tracking
- Performance profiling

**Grafana Dashboards**
- Real-time request metrics
- Latency percentiles
- Error rate trends
- Cost estimation
- System health

**WhyLabs Data Drift**
- Query embedding distributions
- Input data profiling
- Vocabulary changes
- Anomaly detection

**LLM Quality Monitoring**
- Hallucination detection (context overlap)
- Prompt injection patterns
- Response completeness
- Confidence scoring

### 6. Deployment Architecture

#### Low Volume (AWS Lambda)

```
API Gateway → Lambda (1024MB, 30s timeout) → OpenAI/Pinecone
```

**Characteristics:**
- Pay-per-request pricing
- Auto-scaling (0-1000 concurrent)
- Cold start: ~1-2 seconds
- Best for: <10,000 requests/day
- Cost: ~$0.001 per query

**Optimization:**
- Lazy loading of models
- Connection pooling
- Lambda layers for dependencies
- Provisioned concurrency (optional)

#### Medium Volume (AWS ECS)

```
ALB → ECS Tasks (Fargate) → OpenAI/Pinecone
```

**Characteristics:**
- Container orchestration
- Auto-scaling based on CPU/memory
- No cold starts
- Best for: 10K-1M requests/day
- Cost: ~$50-500/month

**Configuration:**
- 2-10 tasks (containers)
- 1-2 vCPU, 2-4GB memory per task
- Health checks and auto-restart
- Blue-green deployment

### 7. Data Flow

#### Document Ingestion Flow

```
1. Client uploads JSON documents
2. API validates and authenticates request
3. JSON Loader parses and validates documents
4. Preprocessor converts to text with metadata
5. Chunker splits into overlapping segments
6. Embedding Pipeline generates vectors (batched)
7. Vector Operations upserts to Pinecone
8. Response returned with statistics
```

#### Query Flow

```
1. Client sends query to API
2. Query Processor validates and cleans input
3. Embeddings Client generates query vector
4. Retriever searches Pinecone for similar chunks
5. Context Builder aggregates and formats results
6. LLM Client generates answer with context
7. Response returned with answer and sources
8. Metrics recorded in Prometheus
9. Query logged to WhyLabs
```

### 8. Security

**Authentication**
- API key header (`X-API-Key`)
- AWS IAM roles for service-to-service
- Secrets Manager for API keys

**Input Validation**
- Length limits
- Character filtering
- Prompt injection detection
- Rate limiting

**Network Security**
- HTTPS only
- CORS configuration
- VPC isolation (optional)
- Security groups

### 9. Scalability Considerations

**Horizontal Scaling**
- Stateless API design
- Shared vector store
- Load balancer distribution
- Auto-scaling policies

**Caching Strategy**
- Embedding cache (in-memory)
- Query result cache (Redis - optional)
- CDN for static content

**Database Optimization**
- Pinecone namespace separation
- Index sharding for large datasets
- Metadata filtering for fast queries

### 10. Disaster Recovery

**Backup Strategy**
- Pinecone index snapshots to S3
- Configuration version control (Git)
- CloudWatch Logs retention (30 days)

**High Availability**
- Multi-AZ deployment (ECS)
- Pinecone built-in replication
- Health checks and auto-restart

**Rollback Procedures**
- Lambda versions and aliases
- Docker image tags
- Terraform state backups

## Technology Stack

**Core:**
- Python 3.11
- FastAPI
- Pydantic

**AI/ML:**
- OpenAI (Ada-002, GPT-3.5)
- Pinecone Vector Database
- LangChain (text splitting)
- tiktoken (tokenization)

**Monitoring:**
- Prometheus
- Grafana
- structlog
- WhyLabs

**Infrastructure:**
- AWS Lambda / ECS
- API Gateway
- S3, Secrets Manager
- CloudWatch
- Terraform

**CI/CD:**
- GitHub Actions
- Docker
- Trivy (security scanning)

## Performance Benchmarks

**Query Latency (P95):**
- Lambda: 1.5-2.5 seconds
- ECS: 0.8-1.5 seconds

**Throughput:**
- Lambda: ~100 req/min (soft limit)
- ECS: ~1000 req/min (with 10 tasks)

**Cost (per 1000 queries):**
- Lambda compute: $0.50
- OpenAI (embeddings + generation): $0.40
- Pinecone: $0.10
- **Total: ~$1.00**

## Future Enhancements

1. **Multi-modal RAG**: Support PDFs, images
2. **Advanced Re-ranking**: Cross-encoder models
3. **Conversational**: Chat history management
4. **Fine-tuning**: Custom embeddings
5. **Hybrid Search**: BM25 + semantic
6. **Kubernetes**: For very high volume

