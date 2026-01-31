"""Exact match scoring."""

import re
from typing import Dict, Any, Optional

from .base import BaseScorer
from ..evals.base import EvalResult, EvalSample


class ExactScorer(BaseScorer):
    """Exact match scoring with configurable tolerance."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.case_sensitive = config.get("case_sensitive", False)
        self.strip_whitespace = config.get("strip_whitespace", True)
        self.ignore_punctuation = config.get("ignore_punctuation", False)
        self.normalize_numbers = config.get("normalize_numbers", False)
    
    async def score(self, sample: EvalSample, result: EvalResult) -> Dict[str, Any]:
        """Score based on exact match."""
        if not sample.expected:
            return {"score": None, "correct": None, "error": "No expected answer provided"}
        
        if result.error:
            return {"score": 0.0, "correct": False, "error": result.error}
        
        expected = self._normalize(sample.expected)
        actual = self._extract_answer(result)
        
        if actual is None:
            return {"score": 0.0, "correct": False, "error": "Could not extract answer"}
        
        actual = self._normalize(actual)
        
        # Exact match
        is_correct = expected == actual
        score = 1.0 if is_correct else 0.0
        
        return {
            "score": score,
            "correct": is_correct,
            "expected": expected,
            "actual": actual,
            "raw_expected": sample.expected,
            "raw_actual": actual,
        }
    
    def _normalize(self, text: str) -> str:
        """Normalize text for comparison."""
        if not text:
            return ""
        
        # Strip whitespace
        if self.strip_whitespace:
            text = text.strip()
        
        # Case normalization
        if not self.case_sensitive:
            text = text.lower()
        
        # Remove punctuation
        if self.ignore_punctuation:
            text = re.sub(r'[^\w\s]', '', text)
        
        # Normalize numbers
        if self.normalize_numbers:
            # Convert number words to digits
            text = self._normalize_numbers_in_text(text)
        
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        
        return text
    
    def _normalize_numbers_in_text(self, text: str) -> str:
        """Convert number words to digits."""
        number_words = {
            'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4',
            'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9',
            'ten': '10', 'eleven': '11', 'twelve': '12', 'thirteen': '13',
            'fourteen': '14', 'fifteen': '15', 'sixteen': '16', 'seventeen': '17',
            'eighteen': '18', 'nineteen': '19', 'twenty': '20'
        }
        
        for word, digit in number_words.items():
            text = re.sub(r'\b' + word + r'\b', digit, text)
        
        return text
    
    def _extract_answer(self, result: EvalResult) -> Optional[str]:
        """Extract answer from result based on evaluation type."""
        # Check if result has parsed data
        if hasattr(result, 'metadata') and result.metadata:
            parsed = result.metadata.get('parsed', {})
            if 'answer' in parsed:
                return parsed['answer']
        
        # Fallback to response content
        return result.response.content if result.response else None
