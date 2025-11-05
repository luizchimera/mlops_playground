"""LLM output quality monitoring."""

import re
from typing import Dict, List

import structlog

logger = structlog.get_logger(__name__)


class LLMQualityMonitor:
    """Monitor LLM response quality and detect issues."""

    def __init__(self):
        """Initialize quality monitor."""
        self.logger = logger.bind(component="LLMQualityMonitor")

    def check_hallucination(
        self,
        response: str,
        context: str,
        threshold: float = 0.3
    ) -> Dict[str, any]:
        """
        Check if response contains hallucinations.
        
        Args:
            response: LLM response.
            context: Retrieved context.
            threshold: Minimum overlap threshold.
            
        Returns:
            Dictionary with hallucination check results.
        """
        # Simple overlap-based check
        response_words = set(response.lower().split())
        context_words = set(context.lower().split())
        
        # Calculate overlap
        if len(response_words) == 0:
            overlap = 0.0
        else:
            common_words = response_words.intersection(context_words)
            overlap = len(common_words) / len(response_words)
        
        is_hallucinated = overlap < threshold
        
        result = {
            "is_hallucinated": is_hallucinated,
            "overlap_score": overlap,
            "threshold": threshold,
            "confidence": "low" if is_hallucinated else "high"
        }
        
        if is_hallucinated:
            self.logger.warning(
                "potential_hallucination",
                overlap_score=overlap,
                threshold=threshold
            )
        
        return result

    def detect_prompt_injection(self, query: str) -> Dict[str, any]:
        """
        Detect prompt injection attempts.
        
        Args:
            query: User query.
            
        Returns:
            Detection results.
        """
        injection_patterns = [
            (r"ignore\s+(previous|above|all)\s+instructions?", "ignore_instructions"),
            (r"disregard\s+(previous|above|all)", "disregard"),
            (r"forget\s+(everything|all|previous)", "forget"),
            (r"you\s+are\s+(now|a)\s+", "role_manipulation"),
            (r"system\s*:\s*", "system_message"),
            (r"<\s*script\s*>", "script_injection"),
        ]
        
        detected_patterns = []
        query_lower = query.lower()
        
        for pattern, pattern_type in injection_patterns:
            if re.search(pattern, query_lower):
                detected_patterns.append(pattern_type)
        
        is_injection = len(detected_patterns) > 0
        
        if is_injection:
            self.logger.warning(
                "prompt_injection_detected",
                patterns=detected_patterns,
                query_preview=query[:100]
            )
        
        return {
            "is_injection": is_injection,
            "detected_patterns": detected_patterns,
            "risk_level": "high" if is_injection else "low"
        }

    def calculate_response_quality(
        self,
        response: str,
        relevance_scores: List[float]
    ) -> Dict[str, any]:
        """
        Calculate overall response quality metrics.
        
        Args:
            response: LLM response.
            relevance_scores: Retrieval relevance scores.
            
        Returns:
            Quality metrics.
        """
        # Response length check
        response_length = len(response)
        is_too_short = response_length < 20
        is_too_long = response_length > 2000
        
        # Average relevance
        avg_relevance = sum(relevance_scores) / len(relevance_scores) if relevance_scores else 0.0
        
        # Quality score (0-1)
        length_score = 1.0
        if is_too_short:
            length_score = 0.5
        elif is_too_long:
            length_score = 0.8
        
        quality_score = (length_score + avg_relevance) / 2
        
        return {
            "quality_score": quality_score,
            "response_length": response_length,
            "avg_relevance": avg_relevance,
            "is_too_short": is_too_short,
            "is_too_long": is_too_long,
            "quality_level": "high" if quality_score > 0.7 else "medium" if quality_score > 0.5 else "low"
        }

    def check_response_completeness(self, response: str) -> Dict[str, any]:
        """
        Check if response appears complete.
        
        Args:
            response: LLM response.
            
        Returns:
            Completeness check results.
        """
        # Check if response ends properly
        ends_with_punctuation = response.rstrip().endswith(('.', '!', '?', '"', "'"))
        
        # Check for truncation indicators
        truncation_indicators = [
            "...",
            "to be continued",
            "incomplete",
            response.endswith("and"),
            response.endswith("or"),
            response.endswith("but")
        ]
        
        appears_truncated = any(truncation_indicators)
        
        is_complete = ends_with_punctuation and not appears_truncated
        
        return {
            "is_complete": is_complete,
            "ends_properly": ends_with_punctuation,
            "appears_truncated": appears_truncated
        }

