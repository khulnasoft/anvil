"""Base model interface."""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """Chat message representation."""
    
    role: str
    content: str
    
    class Config:
        extra = "allow"


class ModelResponse(BaseModel):
    """Model response representation."""
    
    content: str
    finish_reason: Optional[str] = None
    usage: Optional[Dict[str, int]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        protected_namespaces = ()


class BaseModel(ABC):
    """Base interface for all model adapters."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.name = config.get("name", "unknown")
        self.provider = config.get("provider", "unknown")
        self.model_id = config.get("model_id", "unknown")
    
    @abstractmethod
    async def generate(
        self, 
        messages: List[ChatMessage], 
        **kwargs
    ) -> ModelResponse:
        """Generate response from the model."""
        pass
    
    @abstractmethod
    def validate_config(self) -> bool:
        """Validate model configuration."""
        pass
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information."""
        return {
            "name": self.name,
            "provider": self.provider,
            "model_id": self.model_id,
            "config": self.config,
        }
