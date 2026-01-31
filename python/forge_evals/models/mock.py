"""Mock model for testing."""

from typing import Dict, Any, List, Optional
from .base import BaseModel, ChatMessage, ModelResponse

class MockModel(BaseModel):
    """Mock model that returns predefined responses."""
    
    async def generate(self, messages: List[ChatMessage], **kwargs) -> ModelResponse:
        # Simple rule-based mock responses
        user_content = messages[-1].content.lower()
        
        if "sally" in user_content:
            response = "Sally has 1 sister."
        elif "fibonacci" in user_content:
            response = "def fibonacci(n):\n    if n <= 1: return n\n    dp = [0] * (n + 1)\n    dp[1] = 1\n    for i in range(2, n + 1):\n        dp[i] = dp[i-1] + dp[i-2]\n    return dp[n]"
        elif "score" in user_content and "reasoning" in user_content:
            # Judge response format
            response = "Score: 1.0\nReasoning: The answer is perfectly correct and follows all logical steps."
        else:
            response = "Mock response for testing."
            
        return ModelResponse(
            content=response,
            finish_reason="stop",
            usage={"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20},
            metadata={"mock": True}
        )
        
    def validate_config(self) -> bool:
        return True
