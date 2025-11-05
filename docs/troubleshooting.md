# Troubleshooting Guide

Common issues and solutions for the RAG MLOps system.

## API Issues

### 503: Service Unavailable

**Symptoms:** API returns 503 error

**Causes:**
1. Service is not running
2. Cold start (Lambda)
3. Resource exhaustion

**Solutions:**
```bash
# Check service status
docker-compose ps

# Check Lambda logs
aws logs tail /aws/lambda/rag-mlops-api-prod --follow

# Restart service
docker-compose restart rag-api
```

### 403: Forbidden / Invalid API Key

**Symptoms:** All requests return 403

**Causes:**
1. Wrong API key
2. Missing X-API-Key header
3. API key not configured

**Solutions:**
```bash
# Check environment variable
echo $API_KEY

# Test with correct header
curl -H "X-API-Key: your-api-key" http://localhost:8000/health

# Update .env file
```

### High Latency / Slow Queries

**Symptoms:** Queries take >5 seconds

**Causes:**
1. Large number of retrieved chunks
2. Pinecone query slow
3. OpenAI API latency
4. Cold start (Lambda)

**Solutions:**
```yaml
# Reduce top_k in config/rag_config.yaml
retrieval:
  top_k: 3  # Reduce from 5

# Check metrics
curl http://localhost:9090/metrics | grep rag_query_latency
```

## OpenAI API Issues

### Rate Limit Exceeded

**Symptoms:** "Rate limit exceeded" errors

**Causes:**
1. Too many concurrent requests
2. Exceeded quota

**Solutions:**
```python
# Add delay between requests
import time
time.sleep(1)

# Reduce batch size in config
embeddings:
  batch_size: 50  # Reduce from 100
```

### Invalid API Key

**Symptoms:** 401 Unauthorized from OpenAI

**Solutions:**
```bash
# Verify API key
export OPENAI_API_KEY="sk-..."

# Test directly
curl https://api.openai.com/v1/models \
  -H "Authorization: Bearer $OPENAI_API_KEY"
```

### Token Limit Exceeded

**Symptoms:** "context_length_exceeded" error

**Causes:**
1. Context too large
2. Combined prompt + response exceeds 4096 tokens

**Solutions:**
```yaml
# Reduce context size in config
retrieval:
  max_context_tokens: 2000  # Reduce from 3000

llm:
  max_tokens: 300  # Reduce from 500
```

## Pinecone Issues

### Index Not Found

**Symptoms:** "Index 'xyz' does not exist"

**Solutions:**
```python
import pinecone
pinecone.init(api_key="...", environment="...")

# Create index
pinecone.create_index(
    name="rag-mlops-index",
    dimension=1536,
    metric="cosine"
)
```

### No Results Returned

**Symptoms:** Retrieval returns empty list

**Causes:**
1. Index is empty
2. Score threshold too high
3. Wrong namespace

**Solutions:**
```python
# Check index stats
index = pinecone.Index("rag-mlops-index")
stats = index.describe_index_stats()
print(stats.total_vector_count)

# Lower score threshold
retrieval:
  score_threshold: 0.5  # Lower from 0.7
```

### Dimension Mismatch

**Symptoms:** "Dimension mismatch" error

**Causes:**
1. Index created with wrong dimension
2. Using different embedding model

**Solutions:**
```python
# Delete and recreate index with correct dimension
pinecone.delete_index("rag-mlops-index")
pinecone.create_index(
    name="rag-mlops-index",
    dimension=1536,  # Must match embedding model
    metric="cosine"
)
```

## Docker Issues

### Container Won't Start

**Symptoms:** Container exits immediately

**Solutions:**
```bash
# Check logs
docker-compose logs rag-api

# Check environment variables
docker-compose config

# Rebuild image
docker-compose up --build
```

### Port Already in Use

**Symptoms:** "port is already allocated"

**Solutions:**
```bash
# Find process using port
lsof -i :8000

# Kill process
kill -9 <PID>

# Or change port in docker-compose.yml
ports:
  - "8001:8000"
```

### Out of Memory

**Symptoms:** Container killed, "OOMKilled"

**Solutions:**
```yaml
# Increase memory in docker-compose.yml
services:
  rag-api:
    mem_limit: 2g
    mem_reservation: 1g
```

## AWS Lambda Issues

### Cold Start Timeouts

**Symptoms:** First request times out

**Solutions:**
```bash
# Increase timeout
aws lambda update-function-configuration \
  --function-name rag-mlops-api \
  --timeout 60

# Or use provisioned concurrency
aws lambda put-provisioned-concurrency-config \
  --function-name rag-mlops-api \
  --provisioned-concurrent-executions 2 \
  --qualifier prod
```

### Package Too Large

**Symptoms:** "Deployment package exceeds size limit"

**Solutions:**
```bash
# Use Lambda layers
# Move dependencies to layer
cd lambda_layer
pip install -r requirements.txt -t python/
zip -r layer.zip python/
aws lambda publish-layer-version \
  --layer-name rag-dependencies \
  --zip-file fileb://layer.zip

# Optimize package
# Remove unnecessary files
find . -type d -name "tests" -exec rm -rf {} +
find . -type d -name "__pycache__" -exec rm -rf {} +
```

### Environment Variables Not Set

**Symptoms:** "API key not found" errors

**Solutions:**
```bash
# Check environment variables
aws lambda get-function-configuration \
  --function-name rag-mlops-api \
  --query 'Environment'

# Update environment variables
aws lambda update-function-configuration \
  --function-name rag-mlops-api \
  --environment "Variables={
    OPENAI_API_KEY=$OPENAI_API_KEY,
    PINECONE_API_KEY=$PINECONE_API_KEY
  }"
```

## Data Loading Issues

### JSON Parse Error

**Symptoms:** "Malformed JSON" error

**Solutions:**
```python
# Validate JSON before loading
import json
with open('data.json', 'r') as f:
    try:
        data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"Invalid JSON at line {e.lineno}: {e.msg}")
```

### Empty Chunks

**Symptoms:** No chunks created from documents

**Causes:**
1. Documents too short
2. Chunk size too large

**Solutions:**
```yaml
# Reduce chunk size
chunking:
  chunk_size: 256  # Reduce from 512
  min_chunk_size: 20
```

## Monitoring Issues

### No Metrics in Prometheus

**Symptoms:** Metrics endpoint returns empty

**Solutions:**
```bash
# Check if /metrics is accessible
curl http://localhost:8000/metrics

# Verify Prometheus config
docker-compose exec prometheus cat /etc/prometheus/prometheus.yml

# Check Prometheus targets
# Visit http://localhost:9090/targets
```

### Grafana Not Showing Data

**Symptoms:** Dashboards empty

**Solutions:**
```bash
# Add Prometheus data source in Grafana
# URL: http://prometheus:9090

# Check Prometheus is collecting metrics
# Visit http://localhost:9090/graph
# Query: rag_requests_total
```

## Performance Issues

### High Memory Usage

**Symptoms:** Memory usage increasing over time

**Causes:**
1. Embedding cache not cleared
2. Memory leak

**Solutions:**
```python
# Clear embedding cache periodically
embeddings_client.clear_cache()

# Reduce cache size
embeddings:
  cache_enabled: false
```

### High API Costs

**Symptoms:** Unexpected high OpenAI bills

**Solutions:**
```bash
# Check usage stats
curl -H "X-API-Key: your-key" http://localhost:8000/stats

# Reduce token usage
llm:
  max_tokens: 200
  
retrieval:
  max_context_tokens: 2000
```

## Testing Issues

### Tests Failing

**Symptoms:** pytest failures

**Solutions:**
```bash
# Install test dependencies
pip install -r requirements-dev.txt

# Run specific test
pytest tests/test_chunker.py -v

# Skip integration tests
pytest -m "not integration"
```

### Mock Errors

**Symptoms:** "Mock object has no attribute"

**Solutions:**
```python
# Ensure mocks are configured
mock_client = Mock()
mock_client.embed_text.return_value = [0.1] * 1536
```

## Getting Help

If issues persist:

1. **Check logs:**
   ```bash
   # Docker
   docker-compose logs -f rag-api
   
   # Lambda
   aws logs tail /aws/lambda/rag-mlops-api --follow
   ```

2. **Enable debug logging:**
   ```bash
   export LOG_LEVEL=DEBUG
   ```

3. **Check system resources:**
   ```bash
   docker stats
   ```

4. **Review metrics:**
   ```bash
   curl http://localhost:9090/metrics | grep error
   ```

5. **Open GitHub issue** with:
   - Error message
   - Logs
   - Configuration
   - Steps to reproduce

## Emergency Procedures

### Complete System Reset

```bash
# Stop all services
docker-compose down -v

# Remove all containers and images
docker system prune -af

# Rebuild from scratch
docker-compose up --build

# Clear Pinecone index
python scripts/clear_pinecone.py

# Re-ingest data
curl -X POST http://localhost:8000/ingest \
  -H "X-API-Key: your-key" \
  -d '{"file_path": "data/documents.json"}'
```

### Rollback Deployment

```bash
# Lambda
aws lambda update-alias \
  --function-name rag-mlops-api \
  --name prod \
  --function-version <previous-version>

# ECS
aws ecs update-service \
  --cluster rag-mlops-cluster \
  --service rag-mlops-service \
  --task-definition rag-mlops-task:<previous-revision>
```

