"""Base reporting interface."""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
from pathlib import Path

from ..evals.base import EvalResult


class BaseReporter(ABC):
    """Base interface for reporting evaluation results."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.name = config.get("name", "unknown")
    
    @abstractmethod
    def generate_report(
        self, 
        results: List[EvalResult], 
        output_path: Path,
        metadata: Dict[str, Any] = None
    ) -> Path:
        """Generate evaluation report."""
        pass
    
    def get_reporter_info(self) -> Dict[str, Any]:
        """Get reporter information."""
        return {
            "name": self.name,
            "config": self.config,
        }
