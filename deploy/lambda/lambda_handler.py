"""AWS Lambda handler for RAG API."""

import os
import sys

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../'))

from mangum import Mangum
from src.api.app import app

# Create Lambda handler
handler = Mangum(app, lifespan="off")


def lambda_handler(event, context):
    """
    AWS Lambda handler function.
    
    Args:
        event: Lambda event.
        context: Lambda context.
        
    Returns:
        API Gateway response.
    """
    return handler(event, context)

