# API Documentation

## Base URL

**Local Development:** `http://localhost:8000`  
**Production:** `https://your-api-gateway-url.amazonaws.com`

## Authentication

All endpoints (except `/health`) require API key authentication via the `X-API-Key` header.

```bash
curl -H "X-API-Key: your-api-key-here" https://api.example.com/query
```

## Endpoints

### Health Check

Check if the API is running and healthy.

**Endpoint:** `GET /health`

**Authentication:** None required

**Response:**
```json
{
  "status": "healthy",
  "version": "0.1.0",
  "timestamp": 1699000000.0
}
```

**Status Codes:**
- `200 OK`: Service is healthy

---

### Query

Submit a question to the RAG system.

**Endpoint:** `POST /query`

**Authentication:** Required

**Request Body:**
```json
{
  "query": "What is machine learning?",
  "top_k": 5,
  "include_sources": true,
  "filters": {
    "category": "technology"
  }
}
```

**Parameters:**

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `query` | string | Yes | - | User question (1-1000 chars) |
| `top_k` | integer | No | 5 | Number of chunks to retrieve (1-20) |
| `include_sources` | boolean | No | true | Include source information |
| `filters` | object | No | null | Metadata filters for retrieval |

**Response:**
```json
{
  "answer": "Machine learning is a subset of artificial intelligence...",
  "sources": [
    {
      "chunk_id": "abc123",
      "score": 0.92,
      "source_file": "ml_basics.json",
      "preview": "Machine learning involves..."
    }
  ],
  "metadata": {
    "chunks_retrieved": 5,
    "chunks_used": 3,
    "context_tokens": 1200,
    "prompt_tokens": 1250,
    "completion_tokens": 150,
    "total_tokens": 1400,
    "retrieval_scores": [0.92, 0.88, 0.85, 0.80, 0.75],
    "avg_relevance_score": 0.84
  },
  "latency_seconds": 1.5
}
```

**Status Codes:**
- `200 OK`: Successful query
- `400 Bad Request`: Invalid input
- `403 Forbidden`: Invalid API key
- `500 Internal Server Error`: Processing error

**Example:**
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "query": "Explain neural networks",
    "top_k": 3
  }'
```

---

### Ingest Documents

Add new documents to the RAG system.

**Endpoint:** `POST /ingest`

**Authentication:** Required

**Request Body (Option 1 - Direct Documents):**
```json
{
  "documents": [
    {
      "id": "doc1",
      "title": "Introduction to ML",
      "content": "Machine learning is...",
      "category": "technology"
    }
  ]
}
```

**Request Body (Option 2 - File Path):**
```json
{
  "file_path": "/path/to/documents.json"
}
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `documents` | array | No* | Array of document objects |
| `file_path` | string | No* | Path to JSON file |

*One of `documents` or `file_path` must be provided.

**Response:**
```json
{
  "success": true,
  "documents_processed": 1,
  "chunks_created": 12,
  "vectors_upserted": 12,
  "latency_seconds": 3.2
}
```

**Status Codes:**
- `200 OK`: Successful ingestion
- `400 Bad Request`: Invalid input
- `403 Forbidden`: Invalid API key
- `500 Internal Server Error`: Processing error

**Example:**
```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "documents": [{
      "id": "ml001",
      "title": "Machine Learning Basics",
      "content": "Machine learning is a method of data analysis..."
    }]
  }'
```

---

### Get Statistics

Retrieve usage statistics for the RAG system.

**Endpoint:** `GET /stats`

**Authentication:** Required

**Response:**
```json
{
  "status": "success",
  "statistics": {
    "llm": {
      "total_requests": 150,
      "total_prompt_tokens": 45000,
      "total_completion_tokens": 15000,
      "total_tokens": 60000,
      "estimated_cost_usd": 0.12
    },
    "embeddings": {
      "total_requests": 200,
      "total_tokens": 100000,
      "cached_embeddings": 50,
      "estimated_cost_usd": 0.01
    }
  }
}
```

**Status Codes:**
- `200 OK`: Statistics retrieved
- `403 Forbidden`: Invalid API key
- `500 Internal Server Error`: Retrieval error

---

### Metrics

Prometheus metrics endpoint.

**Endpoint:** `GET /metrics`

**Authentication:** None required

**Response:** Prometheus text format

**Example Metrics:**
```
# HELP rag_query_latency_seconds End-to-end query latency
# TYPE rag_query_latency_seconds histogram
rag_query_latency_seconds_bucket{le="0.5"} 10
rag_query_latency_seconds_bucket{le="1.0"} 45
rag_query_latency_seconds_bucket{le="2.0"} 90
rag_query_latency_seconds_count 100
rag_query_latency_seconds_sum 150.5

# HELP rag_requests_total Total number of RAG requests
# TYPE rag_requests_total counter
rag_requests_total{endpoint="query",status="success"} 95
rag_requests_total{endpoint="query",status="error"} 5
```

---

## Error Responses

All error responses follow this format:

```json
{
  "error": "Error message",
  "detail": "Detailed error information",
  "timestamp": 1699000000.0
}
```

**Common Error Codes:**

| Code | Meaning | Possible Causes |
|------|---------|-----------------|
| 400 | Bad Request | Invalid input, validation error |
| 403 | Forbidden | Missing or invalid API key |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | System error, API failure |
| 503 | Service Unavailable | System overloaded |

---

## Rate Limits

**Default Limits:**
- 100 requests per minute per API key
- 10,000 requests per day per API key

**Headers:**
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1699000060
```

---

## Best Practices

### 1. Query Optimization

- Keep queries concise (< 500 characters)
- Use specific questions rather than broad topics
- Leverage metadata filters when possible

```json
{
  "query": "What are the benefits of deep learning?",
  "filters": {
    "category": "AI",
    "year": 2023
  }
}
```

### 2. Batch Processing

For multiple documents, use single ingest call:

```json
{
  "documents": [
    {"id": "doc1", ...},
    {"id": "doc2", ...},
    {"id": "doc3", ...}
  ]
}
```

### 3. Error Handling

Implement exponential backoff for retries:

```python
import httpx
from tenacity import retry, wait_exponential, stop_after_attempt

@retry(wait=wait_exponential(multiplier=1, min=2, max=10), stop=stop_after_attempt(3))
def query_rag(query: str):
    response = httpx.post(
        "https://api.example.com/query",
        headers={"X-API-Key": "your-key"},
        json={"query": query}
    )
    response.raise_for_status()
    return response.json()
```

### 4. Response Handling

Always check for error field:

```python
response = query_rag("What is AI?")
if "error" in response:
    print(f"Error: {response['error']}")
else:
    print(f"Answer: {response['answer']}")
```

---

## SDK Examples

### Python

```python
import httpx

class RAGClient:
    def __init__(self, api_url: str, api_key: str):
        self.api_url = api_url
        self.api_key = api_key
        self.client = httpx.Client(
            headers={"X-API-Key": api_key}
        )
    
    def query(self, question: str, top_k: int = 5):
        response = self.client.post(
            f"{self.api_url}/query",
            json={"query": question, "top_k": top_k}
        )
        response.raise_for_status()
        return response.json()
    
    def ingest(self, documents: list):
        response = self.client.post(
            f"{self.api_url}/ingest",
            json={"documents": documents}
        )
        response.raise_for_status()
        return response.json()

# Usage
client = RAGClient("http://localhost:8000", "your-api-key")
result = client.query("What is machine learning?")
print(result["answer"])
```

### JavaScript

```javascript
class RAGClient {
  constructor(apiUrl, apiKey) {
    this.apiUrl = apiUrl;
    this.apiKey = apiKey;
  }
  
  async query(question, topK = 5) {
    const response = await fetch(`${this.apiUrl}/query`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-API-Key': this.apiKey
      },
      body: JSON.stringify({ query: question, top_k: topK })
    });
    
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    
    return await response.json();
  }
}

// Usage
const client = new RAGClient('http://localhost:8000', 'your-api-key');
const result = await client.query('What is machine learning?');
console.log(result.answer);
```

---

## Changelog

### v0.1.0 (2024-01-01)
- Initial release
- Query and ingest endpoints
- Prometheus metrics
- API key authentication

