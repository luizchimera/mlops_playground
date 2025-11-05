# Deployment Guide

Complete guide for deploying the RAG MLOps system to production.

## Prerequisites

### Required
- AWS Account with appropriate permissions
- AWS CLI configured
- Docker installed
- Python 3.11+
- Terraform (for infrastructure)

### API Keys
- OpenAI API key
- Pinecone API key
- WhyLabs API key (optional)

## Local Development Setup

### 1. Clone and Install

```bash
git clone <repository-url>
cd ragMlops
python -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env`:
```bash
OPENAI_API_KEY=sk-...
PINECONE_API_KEY=...
PINECONE_ENVIRONMENT=us-east-1-aws
PINECONE_INDEX_NAME=rag-mlops-dev
API_KEY=dev-api-key-123
ENVIRONMENT=development
```

### 3. Run Locally

```bash
# Without Docker
uvicorn src.api.app:app --reload --port 8000

# With Docker Compose
docker-compose up --build
```

### 4. Test the API

```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-api-key-123" \
  -d '{"query": "What is AI?"}'
```

## AWS Lambda Deployment (Low Volume)

### Step 1: Prepare Infrastructure

```bash
cd infrastructure
terraform init
terraform plan
terraform apply
```

This creates:
- Lambda execution role
- API Gateway
- S3 bucket for data
- CloudWatch log groups
- Secrets Manager for API keys

**Save the outputs:**
```
lambda_role_arn = "arn:aws:iam::123456789:role/rag-mlops-api-lambda-role"
api_endpoint = "https://abc123.execute-api.us-east-1.amazonaws.com"
```

### Step 2: Store API Keys in Secrets Manager

```bash
aws secretsmanager put-secret-value \
  --secret-id rag-mlops-api-keys-production \
  --secret-string '{
    "OPENAI_API_KEY": "sk-...",
    "PINECONE_API_KEY": "...",
    "PINECONE_ENVIRONMENT": "us-east-1-aws",
    "API_KEY": "production-key-xyz"
  }'
```

### Step 3: Deploy Lambda Function

```bash
cd deploy/lambda

export FUNCTION_NAME="rag-mlops-api-prod"
export LAMBDA_ROLE_ARN="<from-terraform-output>"
export OPENAI_API_KEY="sk-..."
export PINECONE_API_KEY="..."
export PINECONE_ENVIRONMENT="us-east-1-aws"
export PINECONE_INDEX_NAME="rag-mlops-prod"
export API_KEY="production-key-xyz"

chmod +x deploy.sh
./deploy.sh
```

### Step 4: Test Lambda Deployment

```bash
# Get API endpoint from Terraform output
API_URL="https://abc123.execute-api.us-east-1.amazonaws.com"

curl $API_URL/health

curl -X POST $API_URL/query \
  -H "Content-Type: application/json" \
  -H "X-API-Key: production-key-xyz" \
  -d '{"query": "What is machine learning?"}'
```

### Step 5: Create Pinecone Index

```python
import pinecone

pinecone.init(api_key="YOUR_API_KEY", environment="us-east-1-aws")

if "rag-mlops-prod" not in pinecone.list_indexes():
    pinecone.create_index(
        name="rag-mlops-prod",
        dimension=1536,
        metric="cosine",
        pod_type="s1"
    )
```

### Step 6: Ingest Initial Data

```bash
curl -X POST $API_URL/ingest \
  -H "Content-Type: application/json" \
  -H "X-API-Key: production-key-xyz" \
  -d '{
    "file_path": "data/initial_documents.json"
  }'
```

## AWS ECS Deployment (Medium Volume)

### Step 1: Build and Push Docker Image

```bash
# Build image
docker build -t rag-mlops:latest .

# Tag for ECR
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
docker tag rag-mlops:latest $AWS_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/rag-mlops:latest

# Login to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com

# Create ECR repository
aws ecr create-repository --repository-name rag-mlops --region us-east-1

# Push image
docker push $AWS_ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/rag-mlops:latest
```

### Step 2: Create ECS Cluster

```bash
aws ecs create-cluster --cluster-name rag-mlops-cluster --region us-east-1
```

### Step 3: Create Task Definition

```json
{
  "family": "rag-mlops-task",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "containerDefinitions": [
    {
      "name": "rag-mlops",
      "image": "<ECR_IMAGE_URI>",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {"name": "ENVIRONMENT", "value": "production"}
      ],
      "secrets": [
        {"name": "OPENAI_API_KEY", "valueFrom": "arn:aws:secretsmanager:..."},
        {"name": "PINECONE_API_KEY", "valueFrom": "arn:aws:secretsmanager:..."}
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/rag-mlops",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

```bash
aws ecs register-task-definition --cli-input-json file://task-definition.json
```

### Step 4: Create ECS Service

```bash
aws ecs create-service \
  --cluster rag-mlops-cluster \
  --service-name rag-mlops-service \
  --task-definition rag-mlops-task \
  --desired-count 2 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-xxx],securityGroups=[sg-xxx],assignPublicIp=ENABLED}" \
  --load-balancers "targetGroupArn=arn:aws:elasticloadbalancing:...,containerName=rag-mlops,containerPort=8000"
```

### Step 5: Configure Auto-Scaling

```bash
# Register scalable target
aws application-autoscaling register-scalable-target \
  --service-namespace ecs \
  --resource-id service/rag-mlops-cluster/rag-mlops-service \
  --scalable-dimension ecs:service:DesiredCount \
  --min-capacity 2 \
  --max-capacity 10

# Create scaling policy
aws application-autoscaling put-scaling-policy \
  --service-namespace ecs \
  --resource-id service/rag-mlops-cluster/rag-mlops-service \
  --scalable-dimension ecs:service:DesiredCount \
  --policy-name cpu-scaling-policy \
  --policy-type TargetTrackingScaling \
  --target-tracking-scaling-policy-configuration file://scaling-policy.json
```

## Monitoring Setup

### Prometheus & Grafana

Already configured in `docker-compose.yml` for local development.

For production:

1. **Deploy Prometheus**
```bash
# Using ECS or EC2
# Mount prometheus.yml from monitoring/prometheus/
```

2. **Deploy Grafana**
```bash
# Access dashboards at monitoring/grafana/dashboards/
# Import to your Grafana instance
```

3. **Configure WhyLabs**
```python
# Set environment variables
export WHYLABS_API_KEY="..."
export WHYLABS_ORG_ID="..."
export ENABLE_WHYLABS="true"
```

## CI/CD with GitHub Actions

### Step 1: Configure Secrets

In GitHub repository settings, add:
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `OPENAI_API_KEY`
- `PINECONE_API_KEY`
- `PINECONE_ENVIRONMENT`
- `LAMBDA_ROLE_ARN_DEV`
- `LAMBDA_ROLE_ARN_PROD`
- `PROD_API_URL`

### Step 2: Workflow Triggers

- Push to `develop` → Deploy to dev environment
- Push to `main` → Deploy to production (with approval)
- Pull requests → Run tests and linting

### Step 3: Manual Deployment

```bash
# Trigger workflow manually
gh workflow run ci-cd.yml -f environment=production
```

## Post-Deployment Checklist

- [ ] Health check passes
- [ ] Test query returns valid response
- [ ] Metrics appear in Prometheus
- [ ] Grafana dashboard displays data
- [ ] CloudWatch logs show requests
- [ ] API key authentication works
- [ ] Error handling works correctly
- [ ] Rate limiting is enforced
- [ ] Load test completed successfully

## Rollback Procedures

### Lambda Rollback

```bash
# List versions
aws lambda list-versions-by-function --function-name rag-mlops-api-prod

# Update alias to previous version
aws lambda update-alias \
  --function-name rag-mlops-api-prod \
  --name prod \
  --function-version <previous-version>
```

### ECS Rollback

```bash
# Update service to previous task definition
aws ecs update-service \
  --cluster rag-mlops-cluster \
  --service rag-mlops-service \
  --task-definition rag-mlops-task:<previous-revision>
```

## Troubleshooting

See [troubleshooting.md](troubleshooting.md) for common issues and solutions.

## Cost Optimization

### Lambda Tips
- Use provisioned concurrency for consistent performance
- Optimize memory allocation (test 512MB vs 1024MB)
- Monitor cold starts

### ECS Tips
- Use Fargate Spot for non-critical workloads (70% savings)
- Right-size tasks (start with 0.5 vCPU, 1GB RAM)
- Use Application Load Balancer for better distribution

### General
- Enable caching for embeddings
- Batch document ingestion
- Monitor OpenAI usage carefully
- Use Pinecone's cheaper pod types initially

## Security Best Practices

1. **API Keys**: Always use Secrets Manager, never hardcode
2. **VPC**: Deploy ECS in private subnets
3. **IAM**: Use least-privilege roles
4. **HTTPS**: Enforce SSL/TLS
5. **Rate Limiting**: Implement per-key limits
6. **Input Validation**: Sanitize all inputs
7. **Logging**: Never log API keys or sensitive data

## Support

For deployment issues:
1. Check CloudWatch logs
2. Review Terraform state
3. Verify API keys in Secrets Manager
4. Test components individually
5. Open GitHub issue with logs

