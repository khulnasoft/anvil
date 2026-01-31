import pytest
from forge_evals.config import EvalConfig, DatasetConfig, ModelConfig, ScoringConfig

def test_eval_config_validation():
    dataset = DatasetConfig(name="test", path="test.jsonl")
    model = ModelConfig(name="gpt-4", provider="openai", model_id="gpt-4")
    scoring = ScoringConfig(method="exact")
    
    config = EvalConfig(
        name="Test Eval",
        dataset=dataset,
        models=[model],
        scoring=scoring
    )
    
    assert config.name == "Test Eval"
    assert config.use_rust_engine is False
    assert config.parallel_workers == 4

def test_eval_config_rust_engine():
    dataset = DatasetConfig(name="test", path="test.jsonl")
    model = ModelConfig(name="gpt-4", provider="openai", model_id="gpt-4")
    scoring = ScoringConfig(method="exact")
    
    config = EvalConfig(
        name="Test Eval",
        dataset=dataset,
        models=[model],
        scoring=scoring,
        use_rust_engine=True
    )
    
    assert config.use_rust_engine is True
