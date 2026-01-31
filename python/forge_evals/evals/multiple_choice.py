"""Multiple choice evaluation task."""

import re
from typing import Dict, Any, List, Optional

from .base import BaseEval, EvalSample, ChatMessage, ModelResponse


class MultipleChoiceEval(BaseEval):
    """Multiple choice evaluation task."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.options = config.get("options", ["A", "B", "C", "D"])
        self.require_reasoning = config.get("require_reasoning", False)
        self.case_sensitive = config.get("case_sensitive", False)
    
    def prepare_messages(self, sample: EvalSample) -> List[ChatMessage]:
        """Prepare chat messages for multiple choice question."""
        question = sample.question
        
        # Add options if present in sample
        if hasattr(sample, 'options') and sample.options:
            options_text = "\n".join([f"{opt}) {text}" for opt, text in sample.options.items()])
            question = f"{question}\n\nOptions:\n{options_text}"
        
        # Add instructions
        instructions = (
            "Answer the following multiple choice question. "
            "Provide your answer as a single letter (A, B, C, or D)."
        )
        
        if self.require_reasoning:
            instructions += " First explain your reasoning, then provide your final answer."
        
        system_msg = ChatMessage(role="system", content=instructions)
        user_msg = ChatMessage(role="user", content=question)
        
        return [system_msg, user_msg]
    
    def parse_response(self, response: ModelResponse, sample: EvalSample) -> Dict[str, Any]:
        """Parse model response to extract answer and reasoning."""
        content = response.content.strip()
        
        # Extract answer letter
        answer = self._extract_answer(content)
        
        # Extract reasoning if required
        reasoning = None
        if self.require_reasoning:
            reasoning = self._extract_reasoning(content, answer)
        
        return {
            "answer": answer,
            "reasoning": reasoning,
            "raw_response": content,
        }
    
    def _extract_answer(self, content: str) -> Optional[str]:
        """Extract answer letter from response."""
        # Look for patterns like "Answer: A" or just "A"
        patterns = [
            r'(?:Answer|Final answer|Answer:|Final answer:)\s*([A-D])',
            r'([A-D])\s*(?:\.|,|$)',
            r'Option\s*([A-D])',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                answer = match.group(1).upper()
                return answer if answer in self.options else None
        
        # Check if content is just a single letter
        if len(content) == 1 and content.upper() in self.options:
            return content.upper()
        
        return None
    
    def _extract_reasoning(self, content: str, answer: Optional[str]) -> Optional[str]:
        """Extract reasoning from response."""
        if not answer:
            return content
        
        # Split on answer and take everything before it
        parts = re.split(r'(?:Answer|Final answer|Answer:|Final answer:)\s*[A-D]', content, flags=re.IGNORECASE)
        if len(parts) > 1:
            return parts[0].strip()
        
        return content
