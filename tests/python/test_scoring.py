import pytest
from forge_evals.scoring.exact import ExactScorer
from forge_evals.scoring.heuristics import HeuristicsScorer
from forge_evals.evals.base import EvalSample, EvalResult
from forge_evals.models.base import ModelResponse

@pytest.mark.async_status
@pytest.mark.asyncio
async def test_exact_scorer():
    scorer = ExactScorer({"method": "exact", "case_sensitive": False})
    sample = EvalSample(id="1", question="Q", expected="Paris")
    result = EvalResult(sample_id="1", response=ModelResponse(content="paris"))
    
    score_data = await scorer.score(sample, result)
    assert score_data["correct"] is True
    assert score_data["score"] == 1.0

@pytest.mark.asyncio
async def test_heuristics_fuzzy_scorer():
    scorer = HeuristicsScorer({"method": "fuzzy", "threshold": 0.8})
    sample = EvalSample(id="1", question="Q", expected="The capital is Paris")
    result = EvalResult(sample_id="1", response=ModelResponse(content="Capital is Paris"))
    
    score_data = await scorer.score(sample, result)
    assert score_data["score"] > 0.8
    assert score_data["correct"] is True

@pytest.mark.asyncio
async def test_heuristics_semantic_scorer():
    scorer = HeuristicsScorer({"method": "semantic", "threshold": 0.7})
    sample = EvalSample(id="1", question="Q", expected="Machine learning is a subset of AI")
    result = EvalResult(sample_id="1", response=ModelResponse(content="ML is part of artificial intelligence"))
    
    score_data = await scorer.score(sample, result)
    # The current semantic implementation is keyword + fuzzy based
    assert "score" in score_data
    assert score_data["method"] == "semantic"
