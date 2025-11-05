"""Application settings and configuration management."""

import os
from pathlib import Path
from typing import Optional

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # OpenAI Configuration
    openai_api_key: str = Field(..., env="OPENAI_API_KEY")
    
    # Pinecone Configuration
    pinecone_api_key: str = Field(..., env="PINECONE_API_KEY")
    pinecone_environment: str = Field(..., env="PINECONE_ENVIRONMENT")
    pinecone_index_name: str = Field(default="rag-mlops-index", env="PINECONE_INDEX_NAME")
    
    # WhyLabs Configuration
    whylabs_api_key: Optional[str] = Field(default=None, env="WHYLABS_API_KEY")
    whylabs_org_id: Optional[str] = Field(default=None, env="WHYLABS_ORG_ID")
    whylabs_dataset_id: str = Field(default="rag-queries", env="WHYLABS_DATASET_ID")
    
    # Application Configuration
    environment: str = Field(default="development", env="ENVIRONMENT")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    api_key: str = Field(default="dev-api-key", env="API_KEY")
    
    # AWS Configuration
    aws_region: str = Field(default="us-east-1", env="AWS_REGION")
    aws_access_key_id: Optional[str] = Field(default=None, env="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: Optional[str] = Field(default=None, env="AWS_SECRET_ACCESS_KEY")
    
    # Monitoring
    enable_tracing: bool = Field(default=True, env="ENABLE_TRACING")
    enable_whylabs: bool = Field(default=False, env="ENABLE_WHYLABS")

    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


def load_rag_config(config_path: Optional[Path] = None) -> dict:
    """
    Load RAG configuration from YAML file.
    
    Args:
        config_path: Path to config file. If None, uses default location.
        
    Returns:
        Dictionary with RAG configuration parameters.
    """
    if config_path is None:
        config_path = Path(__file__).parent / "rag_config.yaml"
    
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)
    
    return config


# Global settings instance
try:
    settings = Settings()
except Exception:
    # For testing or when .env is not available
    settings = None

# Load RAG config
rag_config = load_rag_config()

