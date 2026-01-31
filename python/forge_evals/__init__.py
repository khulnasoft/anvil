"""
Forge Evals - A high-performance evaluation framework for LLMs.

This package provides a comprehensive framework for evaluating language models
across various benchmarks and tasks.
"""

__version__ = "0.1.0"
__author__ = "Forge Evals Team"

from .config import EvalConfig, ModelConfig
from .runner import EvalRunner
from .registry import Registry

__all__ = [
    "EvalConfig",
    "ModelConfig", 
    "EvalRunner",
    "Registry",
]
