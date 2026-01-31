"""Anthropic model adapter."""

import asyncio
from typing import Dict, Any, List, Optional
import anthropic
from anthropic import AsyncAnthropic

from .base import BaseModel, ChatMessage, ModelResponse


class AnthropicModel(BaseModel):
    """Anthropic model adapter."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.client = AsyncAnthropic(
            api_key=config.get("api_key"),
            base_url=config.get("api_base"),
        )
        self.max_tokens = config.get("max_tokens", 2048)
        self.temperature = config.get("temperature", 0.0)
        self.top_p = config.get("top_p", 1.0)
    
    def validate_config(self) -> bool:
        """Validate Anthropic configuration."""
        required_fields = ["model_id", "api_key"]
        for field in required_fields:
            if field not in self.config:
                raise ValueError(f"Missing required field: {field}")
        return True
    
    async def generate(
        self, 
        messages: List[ChatMessage], 
        **kwargs
    ) -> ModelResponse:
        """Generate response using Anthropic API."""
        try:
            # Convert messages to Anthropic format
            system_message = ""
            user_messages = []
            
            for msg in messages:
                if msg.role == "system":
                    system_message = msg.content
                else:
                    user_messages.append({"role": msg.role, "content": msg.content})
            
            response = await self.client.messages.create(
                model=self.model_id,
                messages=user_messages,
                system=system_message,
                max_tokens=kwargs.get("max_tokens", self.max_tokens),
                temperature=kwargs.get("temperature", self.temperature),
                top_p=kwargs.get("top_p", self.top_p),
                **{k: v for k, v in kwargs.items() 
                   if k not in ["max_tokens", "temperature", "top_p"]}
            )
            
            return ModelResponse(
                content=response.content[0].text if response.content else "",
                finish_reason=response.stop_reason,
                usage={
                    "input_tokens": response.usage.input_tokens if response.usage else 0,
                    "output_tokens": response.usage.output_tokens if response.usage else 0,
                } if response.usage else None,
                metadata={"model": response.model, "id": response.id}
            )
            
        except Exception as e:
            raise RuntimeError(f"Anthropic API error: {str(e)}")
