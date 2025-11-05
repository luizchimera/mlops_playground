# Scaling Guide

Guide for scaling the RAG MLOps system from low to medium/high volume.

## Volume Tiers

### Low Volume (<10K requests/day)
- **Current Setup**: AWS Lambda
- **Cost**: ~$50-100/month
- **Latency**: 1-3 seconds (P95)
- **Pros**: Pay-per-use, auto-scaling, minimal maintenance
- **Cons**: Cold starts, limited memory, timeout limits

### Medium Volume (10K-1M requests/day)
- **Recommended**: AWS ECS (Fargate) or EC2
- **Cost**: ~$200-1000/month
- **Latency**: 0.5-1.5 seconds (P95)
- **Pros**: No cold starts, better performance, more control
- **Cons**: Fixed costs, more complexity

### High Volume (>1M requests/day)
- **Recommended**: Kubernetes (EKS) or dedicated ECS cluster
- **Cost**: $2000+/month
- **Latency**: 0.3-0.8 seconds (P95)
- **Pros**: Highest performance, full control, advanced features
- **Cons**: High cost, significant ops overhead

## Migration: Lambda → ECS

### When to Migrate

Migrate when you experience:
- Frequent cold starts affecting UX
- Hitting Lambda concurrency limits
- Need for <1s latency consistently
- >50K requests/day

### Migration Steps

#### 1. Performance Testing

```bash
# Run load test on Lambda
locust -f tests/load/locustfile.py \
  --host https://your-lambda-url.amazonaws.com \
  --users 100 \
  --spawn-rate 10
```

Record:
- P50, P95, P99 latency
- Error rate
- Cold start frequency
- Cost per 1000 requests

#### 2. Set Up ECS Infrastructure

```bash
# Create ECS cluster
aws ecs create-cluster --cluster-name rag-mlops-cluster

# Create ECR repository
aws ecr create-repository --repository-name rag-mlops

# Build and push Docker image
docker build -t rag-mlops:latest .
docker tag rag-mlops:latest <ECR_URI>:latest
docker push <ECR_URI>:latest
```

#### 3. Create Task Definition

See `deploy/ecs/task-definition.json`:

```json
{
  "family": "rag-mlops-task",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "containerDefinitions": [...]
}
```

Key configurations:
- **CPU**: Start with 1 vCPU (1024)
- **Memory**: 2GB minimum
- **Task count**: 2-4 for redundancy

#### 4. Create Application Load Balancer

```bash
# Create ALB
aws elbv2 create-load-balancer \
  --name rag-mlops-alb \
  --subnets subnet-xxx subnet-yyy \
  --security-groups sg-xxx

# Create target group
aws elbv2 create-target-group \
  --name rag-mlops-targets \
  --protocol HTTP \
  --port 8000 \
  --vpc-id vpc-xxx \
  --target-type ip \
  --health-check-path /health
```

#### 5. Create ECS Service

```bash
aws ecs create-service \
  --cluster rag-mlops-cluster \
  --service-name rag-mlops-service \
  --task-definition rag-mlops-task \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "..." \
  --load-balancers "..."
```

#### 6. Configure Auto-Scaling

```bash
# Target tracking based on CPU
aws application-autoscaling put-scaling-policy \
  --service-namespace ecs \
  --scalable-dimension ecs:service:DesiredCount \
  --resource-id service/rag-mlops-cluster/rag-mlops-service \
  --policy-name cpu-scaling \
  --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration '{
    "TargetValue": 70.0,
    "PredefinedMetricSpecification": {
      "PredefinedMetricType": "ECSServiceAverageCPUUtilization"
    },
    "ScaleInCooldown": 300,
    "ScaleOutCooldown": 60
  }'
```

#### 7. Gradual Traffic Migration

Use Route 53 weighted routing:

```bash
# 10% to ECS, 90% to Lambda
aws route53 change-resource-record-sets \
  --hosted-zone-id Z1234567890ABC \
  --change-batch file://weighted-routing.json
```

Monitor for 24-48 hours, then adjust weights gradually.

#### 8. Monitoring & Validation

Compare metrics:
```bash
# Lambda metrics
aws cloudwatch get-metric-statistics \
  --namespace AWS/Lambda \
  --metric-name Duration \
  --dimensions Name=FunctionName,Value=rag-mlops-api \
  --start-time 2024-01-01T00:00:00Z \
  --end-time 2024-01-02T00:00:00Z \
  --period 3600 \
  --statistics Average

# ECS metrics (via Prometheus)
curl http://localhost:9090/api/v1/query?query=rag_query_latency_seconds
```

## Performance Optimization

### 1. Caching Strategy

#### In-Memory Caching
```python
from functools import lru_cache

@lru_cache(maxsize=1000)
def get_embedding(text: str):
    return embeddings_client.embed_text(text)
```

#### Redis Cache (for ECS)
```python
import redis
redis_client = redis.Redis(host='redis', port=6379)

def get_cached_embedding(text):
    cache_key = f"emb:{hash(text)}"
    cached = redis_client.get(cache_key)
    if cached:
        return json.loads(cached)
    
    embedding = embeddings_client.embed_text(text)
    redis_client.setex(cache_key, 3600, json.dumps(embedding))
    return embedding
```

### 2. Connection Pooling

```python
import httpx

# Create persistent client
http_client = httpx.Client(
    limits=httpx.Limits(
        max_keepalive_connections=20,
        max_connections=100
    )
)
```

### 3. Batch Processing

```python
# Process queries in batches
async def batch_queries(queries: List[str]):
    embeddings = await embeddings_client.embed_batch(
        [q for q in queries],
        batch_size=50
    )
    return embeddings
```

### 4. Database Optimization

#### Pinecone
- Use dedicated pod types (p1 instead of s1)
- Enable replication for read-heavy workloads
- Implement metadata indexing

```python
# Create production index
pinecone.create_index(
    name="rag-mlops-prod",
    dimension=1536,
    metric="cosine",
    pod_type="p1.x1",  # Production pod
    replicas=2,  # For high availability
    shards=1
)
```

## Cost Optimization

### Comparison

| Solution | Volume | Monthly Cost | Cost/1K req |
|----------|--------|--------------|-------------|
| Lambda | 10K/day | $50 | $0.15 |
| Lambda | 100K/day | $250 | $0.08 |
| ECS (2 tasks) | 100K/day | $200 | $0.06 |
| ECS (5 tasks) | 1M/day | $500 | $0.015 |

*Costs include compute + OpenAI + Pinecone*

### Cost Reduction Tips

1. **Embedding Cache**: Save 50-70% on OpenAI embeddings
2. **Batch Requests**: Reduce API overhead
3. **Spot Instances**: 70% savings on ECS (for non-critical)
4. **Reserved Capacity**: 30-50% savings with commitment
5. **Right-Sizing**: Monitor and adjust CPU/memory

### Monitor Costs

```bash
# OpenAI usage
curl -H "X-API-Key: your-key" http://localhost:8000/stats

# AWS costs
aws ce get-cost-and-usage \
  --time-period Start=2024-01-01,End=2024-02-01 \
  --granularity MONTHLY \
  --metrics BlendedCost \
  --group-by Type=SERVICE
```

## High Availability

### Multi-Region Deployment

For critical applications:

1. **Primary Region**: us-east-1
2. **Secondary Region**: us-west-2
3. **Traffic Management**: Route 53 with health checks

```bash
# Create failover routing
aws route53 change-resource-record-sets \
  --hosted-zone-id Z123 \
  --change-batch '{
    "Changes": [{
      "Action": "CREATE",
      "ResourceRecordSet": {
        "Name": "api.example.com",
        "Type": "A",
        "SetIdentifier": "Primary",
        "Failover": "PRIMARY",
        "AliasTarget": {
          "HostedZoneId": "Z456",
          "DNSName": "rag-alb-east.amazonaws.com",
          "EvaluateTargetHealth": true
        }
      }
    }]
  }'
```

### Data Replication

- **Pinecone**: Built-in multi-AZ
- **S3**: Cross-region replication
- **Secrets**: Replicate to both regions

## Kubernetes Migration (High Volume)

### When to Use Kubernetes

- >1M requests/day
- Need advanced deployment strategies
- Multi-service architecture
- Require service mesh (Istio)

### Quick Start

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: rag-mlops
spec:
  replicas: 5
  selector:
    matchLabels:
      app: rag-mlops
  template:
    metadata:
      labels:
        app: rag-mlops
    spec:
      containers:
      - name: rag-mlops
        image: <ECR_URI>:latest
        ports:
        - containerPort: 8000
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
        env:
        - name: OPENAI_API_KEY
          valueFrom:
            secretKeyRef:
              name: rag-secrets
              key: openai-key
---
apiVersion: v1
kind: Service
metadata:
  name: rag-mlops-service
spec:
  type: LoadBalancer
  ports:
  - port: 80
    targetPort: 8000
  selector:
    app: rag-mlops
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: rag-mlops-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: rag-mlops
  minReplicas: 5
  maxReplicas: 50
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

Deploy:
```bash
kubectl apply -f deployment.yaml
```

## Advanced Features

### 1. Blue-Green Deployment

```bash
# Deploy new version (green)
aws ecs create-service \
  --cluster rag-mlops-cluster \
  --service-name rag-mlops-green \
  --task-definition rag-mlops-task:2

# Test green deployment
curl https://rag-mlops-green.internal/health

# Switch traffic
aws elbv2 modify-listener \
  --listener-arn arn:aws:... \
  --default-actions Type=forward,TargetGroupArn=<green-tg-arn>

# Decommission blue
aws ecs delete-service \
  --cluster rag-mlops-cluster \
  --service rag-mlops-blue
```

### 2. Canary Deployment

```yaml
# Route 10% to new version
aws elbv2 modify-rule \
  --rule-arn arn:aws:... \
  --actions '[{
    "Type": "forward",
    "ForwardConfig": {
      "TargetGroups": [
        {"TargetGroupArn": "arn:aws:...old", "Weight": 90},
        {"TargetGroupArn": "arn:aws:...new", "Weight": 10}
      ]
    }
  }]'
```

### 3. Circuit Breaker

```python
from circuitbreaker import circuit

@circuit(failure_threshold=5, recovery_timeout=60)
def call_openai_api():
    # Fails open after 5 consecutive failures
    # Retries after 60 seconds
    pass
```

## Monitoring at Scale

### Custom CloudWatch Dashboards

```bash
# Create comprehensive dashboard
aws cloudwatch put-dashboard \
  --dashboard-name RAG-MLOps \
  --dashboard-body file://dashboard.json
```

### Alert Configuration

```yaml
# PagerDuty integration
aws sns create-topic --name rag-mlops-alerts
aws sns subscribe \
  --topic-arn arn:aws:sns:... \
  --protocol https \
  --notification-endpoint https://events.pagerduty.com/...
```

## Decision Matrix

| Metric | Lambda | ECS | Kubernetes |
|--------|--------|-----|------------|
| Setup Time | 1 day | 1 week | 2-4 weeks |
| Maintenance | Low | Medium | High |
| Latency | Medium | Low | Lowest |
| Cost (low vol) | Lowest | Medium | High |
| Cost (high vol) | Medium | Low | Lowest |
| Flexibility | Low | Medium | Highest |
| Best For | <50K/day | 50K-1M/day | >1M/day |

## Next Steps

1. **Benchmark current performance**
2. **Identify bottlenecks**
3. **Choose target architecture**
4. **Plan migration timeline**
5. **Set up staging environment**
6. **Gradual traffic migration**
7. **Monitor and optimize**

