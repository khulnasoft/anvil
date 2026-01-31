"""Base evaluation task interface."""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from ..models.base import ChatMessage, ModelResponse


class EvalSample(BaseModel):
    """Single evaluation sample."""
    
    id: str
    question: str
    expected: Optional[str] = None
    context: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class EvalResult(BaseModel):
    """Result for a single evaluation sample."""
    
    sample_id: str
    response: ModelResponse
    score: Optional[float] = None
    correct: Optional[bool] = None
    error: Optional[str] = None
    execution_time_ms: float = 0.0
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BaseEval(ABC):
    """Base interface for evaluation tasks."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.name = config.get("name", "unknown")
    
    @abstractmethod
    def prepare_messages(self, sample: EvalSample) -> List[ChatMessage]:
        """Prepare chat messages for the model."""
        pass
    
    @abstractmethod
    def parse_response(self, response: ModelResponse, sample: EvalSample) -> Dict[str, Any]:
        """Parse model response and extract relevant information."""
        pass
    
    def validate_sample(self, sample: EvalSample) -> bool:
        """Validate that a sample is properly formatted."""
        required_fields = ["id", "question"]
        for field in required_fields:
            if not hasattr(sample, field) or getattr(sample, field) is None:
                return False
        return True
    
    def get_eval_info(self) -> Dict[str, Any]:
        """Get evaluation information."""
        return {
            "name": self.name,
            "config": self.config,
        }
