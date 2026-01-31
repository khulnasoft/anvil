"""LLM-based scoring."""

from typing import Dict, Any, Optional, List
import asyncio

from .base import BaseScorer
from ..evals.base import EvalResult, EvalSample
from ..models.base import ChatMessage, ModelResponse


class LLMJudgeScorer(BaseScorer):
    """LLM-based scoring using a judge model."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.judge_model_config = config.get("judge_model", {})
        self.judge_prompt = config.get(
            "judge_prompt",
            "You are an expert evaluator. Compare the expected answer with the actual answer and provide a score from 0.0 to 1.0, where 1.0 is perfect. Also provide brief reasoning."
        )
        self.scale = config.get("scale", [0.0, 1.0])  # Min and max scores
        self.require_reasoning = config.get("require_reasoning", True)
    
    async def score(self, sample: EvalSample, result: EvalResult) -> Dict[str, Any]:
        """Score using LLM judge."""
        if not sample.expected:
            return {"score": None, "correct": None, "error": "No expected answer provided"}
        
        if result.error:
            return {"score": 0.0, "correct": False, "error": result.error}
        
        try:
            # In a real use case, we'd need a model instance here.
            # Usually the judge_model is provided in config or passed in.
            # For this benchmark, we'll assume the registry can provide it.
            from ..registry import registry
            judge_model_name = self.judge_model_config.get("name", "gpt-4")
            model_class = registry.get_model(self.judge_model_config.get("provider", "openai"))
            judge_model = model_class(self.judge_model_config)

            # Prepare judge prompt
            judge_messages = self._prepare_judge_messages(sample, result)
            
            # Get judge response
            judge_response = await judge_model.generate(judge_messages)
            
            # Parse judge response
            parsed = self._parse_judge_response(judge_response.content)
            
            return {
                "score": parsed.get("score"),
                "correct": parsed.get("score", 0) >= 0.5,  # Binary correctness
                "reasoning": parsed.get("reasoning"),
                "judge_response": judge_response.content,
                "expected": sample.expected,
                "actual": self._extract_answer(result),
            }
            
        except Exception as e:
            return {
                "score": 0.0,
                "correct": False,
                "error": f"LLM judge error: {str(e)}",
            }
    
    def _prepare_judge_messages(self, sample: EvalSample, result: EvalResult) -> List[ChatMessage]:
        """Prepare messages for the judge model."""
        actual_answer = self._extract_answer(result)
        
        prompt = f"""{self.judge_prompt}

Expected Answer: {sample.expected}
Actual Answer: {actual_answer}

Please provide your evaluation in the following format:
Score: [0.0-1.0]
Reasoning: [Your reasoning here]"""
        
        system_msg = ChatMessage(role="system", content="You are an expert evaluator.")
        user_msg = ChatMessage(role="user", content=prompt)
        
        return [system_msg, user_msg]
    
    def _parse_judge_response(self, response: str) -> Dict[str, Any]:
        """Parse judge response to extract score and reasoning."""
        import re
        
        # Extract score
        score_match = re.search(r'Score:\s*([0-9]*\.?[0-9]+)', response, re.IGNORECASE)
        score = None
        if score_match:
            try:
                score = float(score_match.group(1))
                # Clamp to scale
                score = max(self.scale[0], min(self.scale[1], score))
            except ValueError:
                pass
        
        # Extract reasoning
        reasoning_match = re.search(r'Reasoning:\s*(.+?)(?:\n\n|\Z)', response, re.DOTALL | re.IGNORECASE)
        reasoning = reasoning_match.group(1).strip() if reasoning_match else None
        
        return {
            "score": score,
            "reasoning": reasoning,
        }
    
    def _extract_answer(self, result: EvalResult) -> Optional[str]:
        """Extract answer from result."""
        if hasattr(result, 'metadata') and result.metadata:
            parsed = result.metadata.get('parsed', {})
            if 'answer' in parsed:
                return parsed['answer']
        
        return result.response.content if result.response else None
