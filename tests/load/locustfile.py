"""Locust load testing file for RAG API."""

import os
from locust import HttpUser, task, between


class RAGUser(HttpUser):
    """Simulate users querying the RAG API."""
    
    wait_time = between(1, 3)  # Wait 1-3 seconds between requests
    
    def on_start(self):
        """Set up headers on start."""
        self.api_key = os.getenv("API_KEY", "dev-api-key")
        self.client.headers.update({"X-API-Key": self.api_key})
    
    @task(3)
    def query_simple(self):
        """Simple query task (weighted 3x)."""
        queries = [
            "What is machine learning?",
            "Explain neural networks",
            "What are transformers in AI?",
            "How does deep learning work?",
            "What is reinforcement learning?"
        ]
        
        import random
        query = random.choice(queries)
        
        self.client.post("/query", json={
            "query": query,
            "top_k": 5,
            "include_sources": True
        })
    
    @task(1)
    def health_check(self):
        """Health check task (weighted 1x)."""
        self.client.get("/health")
    
    @task(1)
    def get_stats(self):
        """Get statistics task (weighted 1x)."""
        self.client.get("/stats")


class StressTestUser(HttpUser):
    """High-volume stress testing."""
    
    wait_time = between(0.1, 0.5)  # Minimal wait time
    
    def on_start(self):
        """Set up headers on start."""
        self.api_key = os.getenv("API_KEY", "dev-api-key")
        self.client.headers.update({"X-API-Key": self.api_key})
    
    @task
    def rapid_queries(self):
        """Rapid fire queries."""
        self.client.post("/query", json={
            "query": "Quick test query",
            "top_k": 3
        })

