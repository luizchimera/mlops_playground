# RAG MLOps System

A production-ready Retrieval Augmented Generation (RAG) system with comprehensive monitoring, evaluation, and deployment infrastructure.

## Overview

This system provides an end-to-end RAG pipeline that:
- Processes structured JSON documents
- Generates embeddings using OpenAI's Ada-002
- Stores vectors in Pinecone
- Retrieves relevant context for user queries
- Generates responses using GPT-3.5-turbo
- Monitors performance with Prometheus/Grafana
- Tracks data drift with WhyLabs
- Deploys to AWS Lambda with extensibility for medium volume

## Features

### Stage 1: RAG Pipeline
- ✅ JSON data ingestion and preprocessing
- ✅ Configurable text chunking strategies
- ✅ OpenAI embeddings with caching
- ✅ Pinecone vector store integration
- ✅ Semantic retrieval with scoring
- ✅ Context-aware response generation
- ✅ FastAPI REST API

### Stage 2: Monitoring & Quality
- ✅ Prometheus metrics collection
- ✅ Grafana dashboards
- ✅ Structured logging with structlog
- ✅ WhyLabs data drift monitoring
- ✅ LLM quality checks (hallucination, prompt injection)
- ✅ Evaluation framework

### Stage 3: Deployment
- ✅ Docker containerization
- ✅ Docker Compose for local development
- ✅ AWS Lambda deployment
- ✅ Terraform infrastructure as code
- ✅ CI/CD pipeline with GitHub Actions

## Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- OpenAI API key
- Pinecone API key
- AWS account (for deployment)

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd ragMlops
```

2. **Set up environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

3. **Configure environment variables**
```bash
cp .env.example .env
# Edit .env with your API keys
```

4. **Run with Docker Compose**
```bash
docker-compose up --build
```

The API will be available at `http://localhost:8000`

## API Usage

### Health Check
```bash
curl http://localhost:8000/health
```

### Query Endpoint
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "query": "What is machine learning?",
    "top_k": 5,
    "include_sources": true
  }'
```

### Ingest Documents
```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "file_path": "data/documents.json"
  }'
```

## Configuration

Edit `config/rag_config.yaml` to customize:
- Chunking parameters (size, overlap, strategy)
- Embedding model and batch size
- Retrieval parameters (top_k, score_threshold)
- LLM parameters (temperature, max_tokens)

## Monitoring

### Prometheus Metrics
Access metrics at `http://localhost:9090`

Key metrics:
- `rag_query_latency_seconds` - Query latency histogram
- `rag_requests_total` - Total requests counter
- `rag_errors_total` - Error counter
- `rag_tokens_used_total` - Token usage counter

### Grafana Dashboards
Access dashboards at `http://localhost:3000` (admin/admin)

## Deployment

### AWS Lambda

1. **Configure AWS credentials**
```bash
export AWS_ACCESS_KEY_ID=your-key
export AWS_SECRET_ACCESS_KEY=your-secret
export AWS_REGION=us-east-1
```

2. **Deploy infrastructure**
```bash
cd infrastructure
terraform init
terraform apply
```

3. **Deploy Lambda function**
```bash
cd deploy/lambda
chmod +x deploy.sh
./deploy.sh
```

### Scaling to Medium Volume

For higher traffic, migrate to:
- **AWS ECS**: Container orchestration with auto-scaling
- **AWS SageMaker**: Dedicated model serving endpoints

See `docs/scaling.md` for migration guide.

## Development

### Running Tests
```bash
pytest tests/ -v --cov=src
```

### Code Quality
```bash
black src/
flake8 src/
mypy src/
```

### Load Testing
```bash
locust -f tests/load/locustfile.py
```

## Project Structure

```
ragMlops/
├── src/
│   ├── api/              # FastAPI application
│   ├── chunking/         # Text chunking
│   ├── data_loader/      # JSON data ingestion
│   ├── embeddings/       # OpenAI embeddings
│   ├── evaluation/       # Evaluation framework
│   ├── llm/              # LLM integration
│   ├── monitoring/       # Metrics and logging
│   ├── retrieval/        # Query and retrieval
│   └── vector_store/     # Pinecone operations
├── config/               # Configuration files
├── deploy/               # Deployment scripts
├── infrastructure/       # Terraform IaC
├── monitoring/           # Prometheus/Grafana configs
├── tests/                # Unit and integration tests
└── docs/                 # Documentation
```

## Documentation

- [Architecture](docs/architecture.md)
- [API Documentation](docs/api_documentation.md)
- [Deployment Guide](docs/deployment_guide.md)
- [Monitoring Guide](docs/monitoring_guide.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Scaling Guide](docs/scaling.md)

## Performance

Expected performance (on Lambda with 1024MB memory):
- **Query latency**: P95 < 2 seconds
- **Throughput**: ~100 requests/minute (Lambda)
- **Cost**: ~$0.01 per 1000 queries (including OpenAI)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues and questions:
- GitHub Issues: <repository-url>/issues
- Documentation: `docs/`

## Roadmap

- [ ] Support for additional vector databases (Weaviate, Qdrant)
- [ ] Multi-modal RAG (images, PDFs)
- [ ] Advanced re-ranking with cross-encoders
- [ ] Conversational RAG with chat history
- [ ] Fine-tuning embeddings for domain-specific data
- [ ] Kubernetes deployment option

