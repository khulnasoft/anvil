"""OpenAI model adapter."""

import asyncio
from typing import Dict, Any, List, Optional
import openai
from openai import AsyncOpenAI

from .base import BaseModel, ChatMessage, ModelResponse


class OpenAIModel(BaseModel):
    """OpenAI model adapter."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.client = AsyncOpenAI(
            api_key=config.get("api_key"),
            base_url=config.get("api_base"),
        )
        self.max_tokens = config.get("max_tokens", 2048)
        self.temperature = config.get("temperature", 0.0)
        self.top_p = config.get("top_p", 1.0)
    
    def validate_config(self) -> bool:
        """Validate OpenAI configuration."""
        required_fields = ["model_id"]
        for field in required_fields:
            if field not in self.config:
                raise ValueError(f"Missing required field: {field}")
        return True
    
    async def generate(
        self, 
        messages: List[ChatMessage], 
        **kwargs
    ) -> ModelResponse:
        """Generate response using OpenAI API."""
        try:
            openai_messages = [
                {"role": msg.role, "content": msg.content} 
                for msg in messages
            ]
            
            response = await self.client.chat.completions.create(
                model=self.model_id,
                messages=openai_messages,
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                temperature=kwargs.get("temperature", self.temperature),
                top_p=kwargs.get("top_p", self.top_p),
                **{k: v for k, v in kwargs.items() 
                   if k not in ["max_tokens", "temperature", "top_p"]}
            )
            
            return ModelResponse(
                content=response.choices[0].message.content or "",
                finish_reason=response.choices[0].finish_reason,
                usage={
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0,
                } if response.usage else None,
                metadata={"model": response.model, "created": response.created}
            )
            
        except Exception as e:
            raise RuntimeError(f"OpenAI API error: {str(e)}")
