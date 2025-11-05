#!/bin/bash

# AWS Lambda Deployment Script for RAG MLOps

set -e

# Configuration
FUNCTION_NAME=${FUNCTION_NAME:-"rag-mlops-api"}
RUNTIME="python3.11"
HANDLER="lambda_handler.lambda_handler"
ROLE_ARN=${LAMBDA_ROLE_ARN:-""}
REGION=${AWS_REGION:-"us-east-1"}
MEMORY_SIZE=${LAMBDA_MEMORY:-1024}
TIMEOUT=${LAMBDA_TIMEOUT:-30}

echo "📦 Building Lambda deployment package..."

# Create temp directory
TMP_DIR=$(mktemp -d)
echo "Using temp directory: $TMP_DIR"

# Copy source code
echo "Copying source files..."
cp -r ../../src $TMP_DIR/
cp -r ../../config $TMP_DIR/
cp lambda_handler.py $TMP_DIR/

# Install dependencies
echo "Installing dependencies..."
pip install -r ../../requirements-deploy.txt -t $TMP_DIR/

# Create deployment package
echo "Creating deployment package..."
cd $TMP_DIR
zip -r9 ../lambda-package.zip .
cd -

PACKAGE_PATH="$TMP_DIR/../lambda-package.zip"
PACKAGE_SIZE=$(du -h "$PACKAGE_PATH" | cut -f1)
echo "Package size: $PACKAGE_SIZE"

# Check if function exists
if aws lambda get-function --function-name $FUNCTION_NAME --region $REGION 2>/dev/null; then
    echo "🔄 Updating existing Lambda function..."
    aws lambda update-function-code \
        --function-name $FUNCTION_NAME \
        --zip-file fileb://$PACKAGE_PATH \
        --region $REGION
    
    echo "⚙️  Updating function configuration..."
    aws lambda update-function-configuration \
        --function-name $FUNCTION_NAME \
        --runtime $RUNTIME \
        --handler $HANDLER \
        --memory-size $MEMORY_SIZE \
        --timeout $TIMEOUT \
        --region $REGION \
        --environment "Variables={
            OPENAI_API_KEY=$OPENAI_API_KEY,
            PINECONE_API_KEY=$PINECONE_API_KEY,
            PINECONE_ENVIRONMENT=$PINECONE_ENVIRONMENT,
            PINECONE_INDEX_NAME=$PINECONE_INDEX_NAME,
            API_KEY=$API_KEY,
            ENVIRONMENT=production
        }"
else
    echo "🆕 Creating new Lambda function..."
    
    if [ -z "$ROLE_ARN" ]; then
        echo "❌ Error: LAMBDA_ROLE_ARN environment variable not set"
        exit 1
    fi
    
    aws lambda create-function \
        --function-name $FUNCTION_NAME \
        --runtime $RUNTIME \
        --role $ROLE_ARN \
        --handler $HANDLER \
        --zip-file fileb://$PACKAGE_PATH \
        --memory-size $MEMORY_SIZE \
        --timeout $TIMEOUT \
        --region $REGION \
        --environment "Variables={
            OPENAI_API_KEY=$OPENAI_API_KEY,
            PINECONE_API_KEY=$PINECONE_API_KEY,
            PINECONE_ENVIRONMENT=$PINECONE_ENVIRONMENT,
            PINECONE_INDEX_NAME=$PINECONE_INDEX_NAME,
            API_KEY=$API_KEY,
            ENVIRONMENT=production
        }"
fi

# Clean up
echo "🧹 Cleaning up..."
rm -rf $TMP_DIR
rm -f "$PACKAGE_PATH"

echo "✅ Lambda function deployed successfully!"
echo "Function Name: $FUNCTION_NAME"
echo "Region: $REGION"

