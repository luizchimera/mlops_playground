"""Evaluation metrics for RAG system."""

from typing import List, Set


class RetrievalMetrics:
    """Calculate retrieval evaluation metrics."""

    @staticmethod
    def precision_at_k(retrieved: List[str], relevant: Set[str], k: int = None) -> float:
        """
        Calculate precision@k.
        
        Args:
            retrieved: List of retrieved document IDs.
            relevant: Set of relevant document IDs.
            k: Number of top results to consider.
            
        Returns:
            Precision score.
        """
        if k:
            retrieved = retrieved[:k]
        
        if not retrieved:
            return 0.0
        
        retrieved_relevant = sum(1 for doc_id in retrieved if doc_id in relevant)
        return retrieved_relevant / len(retrieved)

    @staticmethod
    def recall_at_k(retrieved: List[str], relevant: Set[str], k: int = None) -> float:
        """
        Calculate recall@k.
        
        Args:
            retrieved: List of retrieved document IDs.
            relevant: Set of relevant document IDs.
            k: Number of top results to consider.
            
        Returns:
            Recall score.
        """
        if k:
            retrieved = retrieved[:k]
        
        if not relevant:
            return 0.0
        
        retrieved_relevant = sum(1 for doc_id in retrieved if doc_id in relevant)
        return retrieved_relevant / len(relevant)

    @staticmethod
    def f1_score(precision: float, recall: float) -> float:
        """
        Calculate F1 score.
        
        Args:
            precision: Precision score.
            recall: Recall score.
            
        Returns:
            F1 score.
        """
        if precision + recall == 0:
            return 0.0
        
        return 2 * (precision * recall) / (precision + recall)

    @staticmethod
    def mean_reciprocal_rank(retrieved_lists: List[List[str]], relevant_sets: List[Set[str]]) -> float:
        """
        Calculate Mean Reciprocal Rank (MRR).
        
        Args:
            retrieved_lists: List of retrieved document ID lists.
            relevant_sets: List of relevant document ID sets.
            
        Returns:
            MRR score.
        """
        reciprocal_ranks = []
        
        for retrieved, relevant in zip(retrieved_lists, relevant_sets):
            for idx, doc_id in enumerate(retrieved):
                if doc_id in relevant:
                    reciprocal_ranks.append(1 / (idx + 1))
                    break
            else:
                reciprocal_ranks.append(0)
        
        return sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 0.0

    @staticmethod
    def ndcg_at_k(retrieved: List[str], relevant: Set[str], k: int = None) -> float:
        """
        Calculate Normalized Discounted Cumulative Gain (NDCG@k).
        
        Args:
            retrieved: List of retrieved document IDs.
            relevant: Set of relevant document IDs.
            k: Number of top results to consider.
            
        Returns:
            NDCG score.
        """
        if k:
            retrieved = retrieved[:k]
        
        # DCG
        dcg = sum(
            (1 if doc_id in relevant else 0) / (i + 2) ** 0.5
            for i, doc_id in enumerate(retrieved)
        )
        
        # IDCG
        ideal_length = min(len(relevant), len(retrieved))
        idcg = sum(1 / (i + 2) ** 0.5 for i in range(ideal_length))
        
        return dcg / idcg if idcg > 0 else 0.0


class GenerationMetrics:
    """Calculate generation evaluation metrics."""

    @staticmethod
    def exact_match(predicted: str, reference: str) -> float:
        """
        Calculate exact match score.
        
        Args:
            predicted: Predicted answer.
            reference: Reference answer.
            
        Returns:
            1.0 if exact match, 0.0 otherwise.
        """
        return 1.0 if predicted.strip().lower() == reference.strip().lower() else 0.0

    @staticmethod
    def token_overlap(predicted: str, reference: str) -> float:
        """
        Calculate token-level overlap (F1).
        
        Args:
            predicted: Predicted answer.
            reference: Reference answer.
            
        Returns:
            Token F1 score.
        """
        pred_tokens = set(predicted.lower().split())
        ref_tokens = set(reference.lower().split())
        
        if not pred_tokens or not ref_tokens:
            return 0.0
        
        common = pred_tokens & ref_tokens
        
        precision = len(common) / len(pred_tokens)
        recall = len(common) / len(ref_tokens)
        
        if precision + recall == 0:
            return 0.0
        
        return 2 * (precision * recall) / (precision + recall)

    @staticmethod
    def contains_answer(predicted: str, reference: str) -> float:
        """
        Check if predicted answer contains reference answer.
        
        Args:
            predicted: Predicted answer.
            reference: Reference answer.
            
        Returns:
            1.0 if contains, 0.0 otherwise.
        """
        return 1.0 if reference.lower() in predicted.lower() else 0.0

