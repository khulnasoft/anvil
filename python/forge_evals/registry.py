"""Registry for models, evaluators, scorers, and reporters."""

from typing import Dict, Type, Any
from .models.base import BaseModel
from .evals.base import BaseEval
from .scoring.base import BaseScorer
from .reporting.base import BaseReporter


class Registry:
    """Central registry for components."""
    
    def __init__(self):
        self._models: Dict[str, Type[BaseModel]] = {}
        self._evals: Dict[str, Type[BaseEval]] = {}
        self._scorers: Dict[str, Type[BaseScorer]] = {}
        self._reporters: Dict[str, Type[BaseReporter]] = {}
        
        # Register built-in components
        self._register_builtin()
    
    def register_model(self, name: str, model_class: Type[BaseModel]):
        """Register a model class."""
        self._models[name] = model_class
    
    def register_eval(self, name: str, eval_class: Type[BaseEval]):
        """Register an evaluation class."""
        self._evals[name] = eval_class
    
    def register_scorer(self, name: str, scorer_class: Type[BaseScorer]):
        """Register a scorer class."""
        self._scorers[name] = scorer_class
    
    def register_reporter(self, name: str, reporter_class: Type[BaseReporter]):
        """Register a reporter class."""
        self._reporters[name] = reporter_class
    
    def get_model(self, name: str) -> Type[BaseModel]:
        """Get a model class by name."""
        if name not in self._models:
            raise ValueError(f"Unknown model: {name}. Available: {list(self._models.keys())}")
        return self._models[name]
    
    def get_eval(self, name: str) -> Type[BaseEval]:
        """Get an evaluation class by name."""
        if name not in self._evals:
            raise ValueError(f"Unknown eval: {name}. Available: {list(self._evals.keys())}")
        return self._evals[name]
    
    def get_scorer(self, name: str) -> Type[BaseScorer]:
        """Get a scorer class by name."""
        if name not in self._scorers:
            raise ValueError(f"Unknown scorer: {name}. Available: {list(self._scorers.keys())}")
        return self._scorers[name]
    
    def get_reporter(self, name: str) -> Type[BaseReporter]:
        """Get a reporter class by name."""
        if name not in self._reporters:
            raise ValueError(f"Unknown reporter: {name}. Available: {list(self._reporters.keys())}")
        return self._reporters[name]
    
    def list_models(self) -> Dict[str, Type[BaseModel]]:
        """List all registered models."""
        return self._models.copy()
    
    def list_evals(self) -> Dict[str, Type[BaseEval]]:
        """List all registered evaluations."""
        return self._evals.copy()
    
    def list_scorers(self) -> Dict[str, Type[BaseScorer]]:
        """List all registered scorers."""
        return self._scorers.copy()
    
    def list_reporters(self) -> Dict[str, Type[BaseReporter]]:
        """List all registered reporters."""
        return self._reporters.copy()
    
    def _register_builtin(self):
        """Register built-in components."""
        # Import and register models
        from .models.openai import OpenAIModel
        from .models.anthropic import AnthropicModel
        from .models.local import LocalModel
        from .models.mock import MockModel
        
        self.register_model("openai", OpenAIModel)
        self.register_model("anthropic", AnthropicModel)
        self.register_model("local", LocalModel)
        self.register_model("mock", MockModel)
        
        # Import and register evaluations
        from .evals.multiple_choice import MultipleChoiceEval
        from .evals.freeform import FreeformEval
        from .evals.code import CodeEval
        
        self.register_eval("multiple_choice", MultipleChoiceEval)
        self.register_eval("freeform", FreeformEval)
        self.register_eval("code", CodeEval)
        
        # Import and register scorers
        from .scoring.exact import ExactScorer
        from .scoring.llm_judge import LLMJudgeScorer
        from .scoring.heuristics import HeuristicsScorer
        
        self.register_scorer("exact", ExactScorer)
        self.register_scorer("llm_judge", LLMJudgeScorer)
        self.register_scorer("heuristics", HeuristicsScorer)
        
        # Import and register reporters
        from .reporting.json import JSONReporter
        from .reporting.html import HTMLReporter
        
        self.register_reporter("json", JSONReporter)
        self.register_reporter("html", HTMLReporter)


# Global registry instance
registry = Registry()
