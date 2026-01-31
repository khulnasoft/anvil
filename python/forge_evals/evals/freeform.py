"""Freeform evaluation task."""

from typing import Dict, Any, List, Optional

from .base import BaseEval, EvalSample, ChatMessage, ModelResponse


class FreeformEval(BaseEval):
    """Freeform evaluation task."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.max_length = config.get("max_length", None)
        self.require_context = config.get("require_context", False)
        self.instructions = config.get("instructions", "Answer the following question to the best of your ability.")
    
    def prepare_messages(self, sample: EvalSample) -> List[ChatMessage]:
        """Prepare chat messages for freeform question."""
        question = sample.question
        
        # Add context if present and required
        if self.require_context and sample.context:
            question = f"Context: {sample.context}\n\nQuestion: {question}"
        
        system_msg = ChatMessage(role="system", content=self.instructions)
        user_msg = ChatMessage(role="user", content=question)
        
        return [system_msg, user_msg]
    
    def parse_response(self, response: ModelResponse, sample: EvalSample) -> Dict[str, Any]:
        """Parse model response for freeform question."""
        content = response.content.strip()
        
        # Truncate if max_length is set
        if self.max_length and len(content) > self.max_length:
            content = content[:self.max_length] + "..."
        
        return {
            "answer": content,
            "length": len(content),
            "raw_response": response.content,
        }
