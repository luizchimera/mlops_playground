"""Evaluation pipeline for RAG system."""

import json
from pathlib import Path
from typing import Any, Dict, List

import structlog

from .metrics import GenerationMetrics, RetrievalMetrics

logger = structlog.get_logger(__name__)


class EvaluationPipeline:
    """Evaluate RAG system performance."""

    def __init__(self, rag_orchestrator):
        """
        Initialize evaluation pipeline.
        
        Args:
            rag_orchestrator: RAG orchestrator instance to evaluate.
        """
        self.rag_orchestrator = rag_orchestrator
        self.retrieval_metrics = RetrievalMetrics()
        self.generation_metrics = GenerationMetrics()
        self.logger = logger.bind(component="EvaluationPipeline")

    def load_golden_dataset(self, dataset_path: str) -> List[Dict[str, Any]]:
        """
        Load golden dataset for evaluation.
        
        Args:
            dataset_path: Path to JSON file with test cases.
            
        Returns:
            List of test cases.
        """
        dataset_path = Path(dataset_path)
        
        if not dataset_path.exists():
            raise FileNotFoundError(f"Dataset not found: {dataset_path}")
        
        with open(dataset_path, 'r') as f:
            dataset = json.load(f)
        
        self.logger.info("loaded_golden_dataset", num_cases=len(dataset))
        
        return dataset

    def evaluate_retrieval(
        self,
        test_cases: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        Evaluate retrieval performance.
        
        Args:
            test_cases: List of test cases with queries and expected document IDs.
            
        Returns:
            Dictionary of retrieval metrics.
        """
        precisions = []
        recalls = []
        mrr_scores = []
        
        for test_case in test_cases:
            query = test_case["query"]
            expected_ids = set(test_case.get("expected_document_ids", []))
            
            # Get retrieval results
            results = self.rag_orchestrator.retriever.retrieve(query)
            retrieved_ids = {r["id"] for r in results}
            
            # Calculate metrics
            if expected_ids:
                precision = len(retrieved_ids & expected_ids) / len(retrieved_ids) if retrieved_ids else 0
                recall = len(retrieved_ids & expected_ids) / len(expected_ids)
                precisions.append(precision)
                recalls.append(recall)
                
                # MRR
                for idx, result in enumerate(results):
                    if result["id"] in expected_ids:
                        mrr_scores.append(1 / (idx + 1))
                        break
                else:
                    mrr_scores.append(0)
        
        metrics = {
            "precision": sum(precisions) / len(precisions) if precisions else 0,
            "recall": sum(recalls) / len(recalls) if recalls else 0,
            "mrr": sum(mrr_scores) / len(mrr_scores) if mrr_scores else 0,
            "f1": 0
        }
        
        # Calculate F1
        if metrics["precision"] + metrics["recall"] > 0:
            metrics["f1"] = 2 * (metrics["precision"] * metrics["recall"]) / (metrics["precision"] + metrics["recall"])
        
        self.logger.info("retrieval_evaluation_complete", **metrics)
        
        return metrics

    def evaluate_generation(
        self,
        test_cases: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """
        Evaluate generation quality.
        
        Args:
            test_cases: List of test cases with queries and expected answers.
            
        Returns:
            Dictionary of generation metrics.
        """
        results = []
        
        for test_case in test_cases:
            query = test_case["query"]
            expected_answer = test_case.get("expected_answer", "")
            
            # Generate answer
            response = self.rag_orchestrator.query(query, include_sources=False)
            generated_answer = response["answer"]
            
            # Calculate metrics
            result = {
                "query": query,
                "expected": expected_answer,
                "generated": generated_answer,
            }
            
            results.append(result)
        
        # Aggregate metrics (simplified)
        avg_length = sum(len(r["generated"]) for r in results) / len(results) if results else 0
        
        metrics = {
            "avg_answer_length": avg_length,
            "num_evaluated": len(results)
        }
        
        self.logger.info("generation_evaluation_complete", **metrics)
        
        return metrics

    def run_full_evaluation(
        self,
        dataset_path: str
    ) -> Dict[str, Any]:
        """
        Run complete evaluation pipeline.
        
        Args:
            dataset_path: Path to golden dataset.
            
        Returns:
            Complete evaluation results.
        """
        self.logger.info("starting_full_evaluation")
        
        # Load dataset
        test_cases = self.load_golden_dataset(dataset_path)
        
        # Evaluate retrieval
        retrieval_metrics = self.evaluate_retrieval(test_cases)
        
        # Evaluate generation
        generation_metrics = self.evaluate_generation(test_cases)
        
        results = {
            "retrieval": retrieval_metrics,
            "generation": generation_metrics,
            "num_test_cases": len(test_cases)
        }
        
        self.logger.info("evaluation_complete", **results)
        
        return results

    def save_results(self, results: Dict[str, Any], output_path: str) -> None:
        """
        Save evaluation results to file.
        
        Args:
            results: Evaluation results dictionary.
            output_path: Path to save results.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        self.logger.info("results_saved", output_path=str(output_path))

