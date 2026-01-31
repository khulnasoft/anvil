"""Configuration management for Forge Evals."""

from typing import Dict, List, Optional, Any, Union
from pathlib import Path
from pydantic import BaseModel, Field, validator


class ModelConfig(BaseModel):
    """Configuration for a model to evaluate."""
    
    name: str
    provider: str = Field(..., description="Model provider: openai, anthropic, local")
    model_id: str = Field(..., description="Model identifier")
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    max_tokens: int = 2048
    temperature: float = 0.0
    top_p: float = 1.0
    extra_params: Dict[str, Any] = Field(default_factory=dict)

    @validator('provider')
    def validate_provider(cls, v):
        allowed = {'openai', 'anthropic', 'local', 'mock'}
        if v not in allowed:
            raise ValueError(f'Provider must be one of {allowed}')
        return v
    
    class Config:
        protected_namespaces = ()


class ScoringConfig(BaseModel):
    """Configuration for scoring methods."""
    
    method: str = Field(..., description="Scoring method: exact, llm_judge, heuristics")
    judge_model: Optional[str] = None
    judge_prompt: Optional[str] = None
    threshold: Optional[float] = None
    extra_params: Dict[str, Any] = Field(default_factory=dict)


class DatasetConfig(BaseModel):
    """Configuration for dataset."""
    
    name: str
    path: Union[str, Path]
    format: str = Field(default="jsonl", description="Dataset format: jsonl, json, csv")
    split: Optional[str] = None
    limit: Optional[int] = None
    shuffle: bool = False
    seed: Optional[int] = None


class EvalConfig(BaseModel):
    """Main evaluation configuration."""
    
    name: str
    description: Optional[str] = None
    dataset: DatasetConfig
    models: List[ModelConfig]
    scoring: ScoringConfig
    output_dir: Union[str, Path] = Field(default="./results")
    parallel_workers: int = Field(default=4, ge=1, le=64)
    cache_results: bool = True
    use_rust_engine: bool = Field(default=False, description="Whether to use the high-performance Rust execution engine")
    timeout_seconds: int = Field(default=300, ge=1)
    retry_attempts: int = Field(default=3, ge=0)
    
    class Config:
        extra = "allow"  # Allow additional fields for extensibility
        protected_namespaces = ()
