"""Heuristic-based scoring."""

import re
import difflib
from typing import Dict, Any, Optional, List

from .base import BaseScorer
from ..evals.base import EvalResult, EvalSample


class HeuristicsScorer(BaseScorer):
    """Heuristic-based scoring using various similarity metrics."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.method = config.get("method", "fuzzy")  # fuzzy, keyword, semantic
        self.threshold = config.get("threshold", 0.8)
        self.keywords = config.get("keywords", [])
        self.case_sensitive = config.get("case_sensitive", False)
        self.ignore_order = config.get("ignore_order", False)
    
    async def score(self, sample: EvalSample, result: EvalResult) -> Dict[str, Any]:
        """Score using heuristic methods."""
        if not sample.expected:
            return {"score": None, "correct": None, "error": "No expected answer provided"}
        
        if result.error:
            return {"score": 0.0, "correct": False, "error": result.error}
        
        expected = self._normalize(sample.expected)
        actual = self._extract_answer(result)
        
        if actual is None:
            return {"score": 0.0, "correct": False, "error": "Could not extract answer"}
        
        actual = self._normalize(actual)
        
        # Apply scoring method
        if self.method == "fuzzy":
            score = self._fuzzy_score(expected, actual)
        elif self.method == "keyword":
            score = self._keyword_score(expected, actual)
        elif self.method == "semantic":
            score = await self._semantic_score(expected, actual)
        else:
            score = self._fuzzy_score(expected, actual)  # Default to fuzzy
        
        is_correct = score >= self.threshold
        
        return {
            "score": score,
            "correct": is_correct,
            "method": self.method,
            "threshold": self.threshold,
            "expected": expected,
            "actual": actual,
        }
    
    def _fuzzy_score(self, expected: str, actual: str) -> float:
        """Calculate fuzzy string similarity score."""
        # Use difflib's sequence matcher
        similarity = difflib.SequenceMatcher(None, expected, actual).ratio()
        
        # Bonus for exact matches
        if expected == actual:
            similarity = 1.0
        
        return similarity
    
    def _keyword_score(self, expected: str, actual: str) -> float:
        """Score based on keyword presence."""
        if not self.keywords:
            # Extract keywords from expected answer
            keywords = self._extract_keywords(expected)
        else:
            keywords = self.keywords
        
        if not keywords:
            return 0.0
        
        # Count matching keywords
        matches = 0
        actual_lower = actual.lower()
        for keyword in keywords:
            if keyword.lower() in actual_lower:
                matches += 1
        
        return matches / len(keywords)
    
    async def _semantic_score(self, expected: str, actual: str) -> float:
        """
        Improved semantic similarity using word set overlap and fuzzy matching.
        This provides a better heuristic than pure fuzzy matching without needing external APIs.
        """
        words_expected = set(self._extract_keywords(expected))
        words_actual = set(self._extract_keywords(actual))
        
        if not words_expected:
            return self._fuzzy_score(expected, actual)
            
        # Intersection over Union for keywords
        intersection = words_expected.intersection(words_actual)
        union = words_expected.union(words_actual)
        
        iou_score = len(intersection) / len(words_expected) if words_expected else 0.0
        
        # Combine with fuzzy score for nuances
        fuzzy = self._fuzzy_score(expected, actual)
        
        # Weighted combination: 70% keyword overlap, 30% fuzzy sequence similarity
        return (0.7 * iou_score) + (0.3 * fuzzy)
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text."""
        # Simple keyword extraction - could be made more sophisticated
        # Remove common stop words and extract remaining words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should',
        }
        
        words = re.findall(r'\b\w+\b', text.lower())
        keywords = [word for word in words if word not in stop_words and len(word) > 2]
        
        return keywords
    
    def _normalize(self, text: str) -> str:
        """Normalize text for comparison."""
        if not text:
            return ""
        
        # Basic normalization
        text = text.strip()
        if not self.case_sensitive:
            text = text.lower()
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        return text
    
    def _extract_answer(self, result: EvalResult) -> Optional[str]:
        """Extract answer from result."""
        if hasattr(result, 'metadata') and result.metadata:
            parsed = result.metadata.get('parsed', {})
            if 'answer' in parsed:
                return parsed['answer']
        
        return result.response.content if result.response else None
