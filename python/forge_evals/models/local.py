"""Local model adapter."""

import asyncio
import subprocess
from typing import Dict, Any, List, Optional
import json

from .base import BaseModel, ChatMessage, ModelResponse


class LocalModel(BaseModel):
    """Local model adapter using command-line interface."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.command = config.get("command", "ollama")
        self.model_name = config.get("model_id")
        self.max_tokens = config.get("max_tokens", 2048)
        self.temperature = config.get("temperature", 0.0)
        self.top_p = config.get("top_p", 1.0)
    
    def validate_config(self) -> bool:
        """Validate local model configuration."""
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
        """Generate response using local model."""
        try:
            # Build prompt from messages
            prompt = self._build_prompt(messages)
            
            # Prepare command
            cmd = [
                self.command,
                "run",
                self.model_name,
                "--format", "json"
            ]
            
            # Add parameters
            if kwargs.get("max_tokens", self.max_tokens):
                cmd.extend(["--num-predict", str(kwargs.get("max_tokens", self.max_tokens))])
            
            if kwargs.get("temperature", self.temperature) != 0.0:
                cmd.extend(["--temperature", str(kwargs.get("temperature", self.temperature))])
            
            # Run command
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate(input=prompt.encode())
            
            if process.returncode != 0:
                raise RuntimeError(f"Local model error: {stderr.decode()}")
            
            # Parse response
            try:
                response_data = json.loads(stdout.decode())
                content = response_data.get("response", "")
            except json.JSONDecodeError:
                content = stdout.decode().strip()
            
            return ModelResponse(
                content=content,
                finish_reason="stop",
                usage=None,  # Local models typically don't provide usage stats
                metadata={"command": " ".join(cmd)}
            )
            
        except Exception as e:
            raise RuntimeError(f"Local model error: {str(e)}")
    
    def _build_prompt(self, messages: List[ChatMessage]) -> str:
        """Build prompt from message list."""
        prompt_parts = []
        for msg in messages:
            if msg.role == "system":
                prompt_parts.append(f"System: {msg.content}")
            elif msg.role == "user":
                prompt_parts.append(f"User: {msg.content}")
            elif msg.role == "assistant":
                prompt_parts.append(f"Assistant: {msg.content}")
        
        return "\n\n".join(prompt_parts) + "\n\nAssistant: "
