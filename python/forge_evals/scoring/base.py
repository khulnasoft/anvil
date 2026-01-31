"""Base scoring interface."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List

from ..evals.base import EvalResult, EvalSample


class BaseScorer(ABC):
    """Base interface for scoring methods."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.name = config.get("name", "unknown")
    
    @abstractmethod
    async def score(self, sample: EvalSample, result: EvalResult) -> Dict[str, Any]:
        """Score a single evaluation result (asynchronous)."""
        pass
    
    def aggregate_scores(self, scores: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Aggregate scores across multiple samples."""
        if not scores:
            return {"count": 0, "mean": 0.0, "std": 0.0}
        
        numeric_scores = [s.get("score", 0) for s in scores if isinstance(s.get("score"), (int, float))]
        
        if not numeric_scores:
            return {"count": len(scores), "mean": 0.0, "std": 0.0}
        
        import statistics
        
        return {
            "count": len(scores),
            "scored_count": len(numeric_scores),
            "mean": statistics.mean(numeric_scores),
            "median": statistics.median(numeric_scores),
            "std": statistics.stdev(numeric_scores) if len(numeric_scores) > 1 else 0.0,
            "min": min(numeric_scores),
            "max": max(numeric_scores),
        }
    
    def get_scorer_info(self) -> Dict[str, Any]:
        """Get scorer information."""
        return {
            "name": self.name,
            "config": self.config,
        }
