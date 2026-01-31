"""Main evaluation runner."""

import asyncio
import uuid
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
import yaml
from concurrent.futures import ThreadPoolExecutor

from .config import EvalConfig
from .registry import registry
from .utils.data_loader import load_dataset
from .utils.cache import CacheManager
from .utils.logging import setup_logging, ProgressTracker
from .evals.base import EvalSample, EvalResult
from .models.base import ModelResponse


try:
    import _forge_evals_core
    RUST_ENGINE_AVAILABLE = True
except ImportError:
    RUST_ENGINE_AVAILABLE = False


class EvalRunner:
    """Main evaluation runner."""
    
    def __init__(self, config: EvalConfig):
        self.config = config
        self.logger = setup_logging()
        self.cache = CacheManager() if config.cache_results else None
        self.progress = ProgressTracker()
        
        # Initialize components
        self.models = {}
        self.evaluator = None
        self.scorer = None
        self.reporters = []
    
    async def run(self) -> Dict[str, Any]:
        """Run the evaluation."""
        self.logger.info(f"Starting evaluation: {self.config.name}")
        
        start_time = time.time()
        
        try:
            # Initialize components
            await self._initialize_components()
            
            # Load dataset
            samples = list(load_dataset(
                self.config.dataset.path,
                self.config.dataset.format,
                self.config.dataset.limit,
                self.config.dataset.shuffle,
                self.config.dataset.seed
            ))
            
            self.logger.info(f"Loaded {len(samples)} samples")
            
            # Run evaluation
            if self.config.use_rust_engine:
                if not RUST_ENGINE_AVAILABLE:
                    self.logger.warning("Rust engine requested but not available. Falling back to Python engine.")
                    results = await self._run_evaluation_python(samples)
                else:
                    results = await self._run_evaluation_rust(samples)
            else:
                results = await self._run_evaluation_python(samples)
            
            # Generate reports
            report_paths = await self._generate_reports(results)
            
            # Calculate final statistics
            stats = self._calculate_stats(results)
            
            duration = time.time() - start_time
            
            return {
                "config": self.config.dict(),
                "stats": stats,
                "duration": duration,
                "report_paths": [str(p) for p in report_paths],
                "results": results,
            }
            
        except Exception as e:
            self.logger.error(f"Evaluation failed: {str(e)}")
            raise
    
    async def _initialize_components(self):
        """Initialize all components."""
        # Initialize models
        for model_config in self.config.models:
            model_class = registry.get_model(model_config.provider)
            model = model_class(model_config.dict())
            model.validate_config()
            self.models[model_config.name] = model
        
        # Initialize evaluator
        eval_type = getattr(self.config, 'eval_type', 'freeform')
        eval_class = registry.get_eval(eval_type)
        self.evaluator = eval_class(getattr(self.config, 'eval_config', {}))
        
        # Initialize scorer
        scorer_class = registry.get_scorer(self.config.scoring.method)
        self.scorer = scorer_class(self.config.scoring.dict())
        
        # Initialize reporters
        report_formats = getattr(self.config, 'report_formats', ['json'])
        for fmt in report_formats:
            reporter_class = registry.get_reporter(fmt)
            reporter = reporter_class({})
            self.reporters.append(reporter)
    
    async def _run_evaluation_python(self, samples: List[EvalSample]) -> List[EvalResult]:
        """Run evaluation on all samples using Python executor."""
        results = []
        
        self.progress.start()
        
        # Create semaphore to limit concurrent requests
        semaphore = asyncio.Semaphore(self.config.parallel_workers)
        
        async def evaluate_sample(sample: EvalSample, model_name: str) -> EvalResult:
            async with semaphore:
                return await self._evaluate_single_sample(sample, model_name)
        
        # Create tasks for all samples and models
        tasks = []
        for sample in samples:
            for model_name in self.models.keys():
                task = evaluate_sample(sample, model_name)
                tasks.append(task)
        
        # Add progress tracking
        total_tasks = len(tasks)
        task_id = self.progress.add_task("Evaluating samples (Python)...", total_tasks)
        
        # Execute tasks with progress tracking
        for coro in asyncio.as_completed(tasks):
            result = await coro
            results.append(result)
            self.progress.update(task_id)
        
        self.progress.stop()
        
        return results

    async def _run_evaluation_rust(self, samples: List[EvalSample]) -> List[EvalResult]:
        """Run evaluation on all samples using Rust engine."""
        self.logger.info(f"Using Rust engine with {self.config.parallel_workers} workers")
        
        # Prepare rust engine config
        engine_config = {
            "max_workers": self.config.parallel_workers,
            "timeout_seconds": self.config.timeout_seconds,
            "enable_cache": self.config.cache_results,
            "retry_attempts": self.config.retry_attempts,
        }
        
        # Initialize Rust engine
        engine = _forge_evals_core.RustEngine(engine_config)
        
        # Prepare evaluation tasks for Rust
        rust_tasks = []
        for sample in samples:
            for model_config in self.config.models:
                task = {
                    "id": str(uuid.uuid4()) if not hasattr(sample, 'task_id') else sample.task_id,
                    "model": {
                        "name": model_config.name,
                        "provider": model_config.provider,
                        "model_id": model_config.model_id,
                        "params": {
                            "max_tokens": model_config.max_tokens,
                            "temperature": model_config.temperature,
                            "top_p": model_config.top_p,
                            "extra": model_config.extra_params,
                        },
                        "api_config": {
                            "api_key": model_config.api_key,
                            "api_base": model_config.api_base,
                        }
                    },
                    "sample": {
                        "id": sample.id,
                        "question": sample.question,
                        "expected": sample.expected,
                        "context": sample.context,
                        "metadata": sample.metadata,
                    },
                    "eval_config": getattr(self.config, 'eval_config', {}),
                }
                rust_tasks.append(task)
        
        self.progress.start()
        task_id = self.progress.add_task("Evaluating samples (Rust)...", len(rust_tasks))
        
        # Execute tasks in Rust
        # Note: evaluate_tasks is currently synchronous in the FFI wrapper but handles its own parallelism
        rust_results = engine.evaluate_tasks(rust_tasks)
        
        # Convert Rust results to Python EvalResult objects
        results = []
        for res in rust_results:
            result = EvalResult(
                sample_id=res["sample_id"],
                response=ModelResponse(**res["response"]),
                score=res.get("score"),
                correct=res.get("correct"),
                error=res.get("error"),
                metadata=res.get("metadata", {}),
            )
            results.append(result)
            self.progress.update(task_id)
            
        self.progress.stop()
        return results
    
    async def _evaluate_single_sample(self, sample: EvalSample, model_name: str) -> EvalResult:
        """Evaluate a single sample with a single model."""
        model = self.models[model_name]
        
        # Check cache
        cache_key = None
        if self.cache:
            cache_key = self.cache.create_key(
                sample.id, model_name, sample.question, model.config
            )
            cached_result = self.cache.get(cache_key)
            if cached_result:
                return cached_result
        
        import time
        start_time = time.perf_counter()
        
        try:
            # Prepare messages
            messages = self.evaluator.prepare_messages(sample)
            
            # Generate response
            response = await model.generate(messages)
            
            # Parse response
            parsed = self.evaluator.parse_response(response, sample)
            
            # Score result
            execution_time_ms = (time.perf_counter() - start_time) * 1000
            
            score_data = await self.scorer.score(sample, EvalResult(
                sample_id=sample.id,
                response=response,
                execution_time_ms=execution_time_ms,
                metadata={"parsed": parsed, "model": model_name}
            ))
            
            # Create result
            result = EvalResult(
                sample_id=sample.id,
                response=response,
                score=score_data.get("score"),
                correct=score_data.get("correct"),
                execution_time_ms=execution_time_ms,
                metadata={
                    "model": model_name,
                    "parsed": parsed,
                    "scoring": score_data,
                }
            )
            
            # Cache result
            if self.cache and cache_key:
                self.cache.set(cache_key, result)
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error evaluating sample {sample.id} with {model_name}: {str(e)}")
            return EvalResult(
                sample_id=sample.id,
                response=None,
                score=0.0,
                correct=False,
                error=str(e),
                metadata={"model": model_name}
            )
    
    async def _generate_reports(self, results: List[EvalResult]) -> List[Path]:
        """Generate evaluation reports."""
        report_paths = []
        
        output_dir = Path(self.config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        metadata = {
            "config": self.config.dict(),
            "models": [model.get_model_info() for model in self.models.values()],
            "evaluator": self.evaluator.get_eval_info(),
            "scorer": self.scorer.get_scorer_info(),
        }
        
        for reporter in self.reporters:
            try:
                report_path = output_dir / f"report.{reporter.name}"
                path = reporter.generate_report(results, report_path, metadata)
                report_paths.append(path)
                self.logger.info(f"Generated {reporter.name} report: {path}")
            except Exception as e:
                self.logger.error(f"Failed to generate {reporter.name} report: {str(e)}")
        
        return report_paths
    
    def _calculate_stats(self, results: List[EvalResult]) -> Dict[str, Any]:
        """Calculate evaluation statistics with confidence intervals."""
        if not results:
            return {}
        
        import numpy as np
        
        # Group results by model
        model_results = {}
        for result in results:
            model = result.metadata.get("model", "unknown")
            if model not in model_results:
                model_results[model] = []
            model_results[model].append(result)
        
        def calculate_ci(data, confidence=0.95):
            if not data or len(data) < 2:
                return 0.0
            a = 1.0 * np.array(data)
            n = len(a)
            se = np.std(a, ddof=1) / np.sqrt(n)
            # 1.96 for 95% CI (normal approximation)
            return 1.96 * se

        def calculate_proportion_ci(p, n, confidence=0.95):
            if n == 0:
                return 0.0
            # Wald interval for proportions
            return 1.96 * np.sqrt((p * (1 - p)) / n)

        # Calculate stats for each model
        stats = {}
        for model, model_specific_results in model_results.items():
            scores = [r.score for r in model_specific_results if r.score is not None]
            correct_results = [1 if r.correct is True else 0 for r in model_specific_results]
            correct_count = sum(correct_results)
            n = len(model_specific_results)
            
            model_stats = {
                "total_samples": n,
                "scored_count": len(scores),
                "correct_count": correct_count,
                "accuracy": correct_count / n if n > 0 else 0.0,
                "accuracy_ci": calculate_proportion_ci(correct_count / n, n) if n > 0 else 0.0,
            }
            
            latencies = [r.execution_time_ms for r in model_specific_results]
            
            if scores:
                model_stats.update({
                    "mean_score": float(np.mean(scores)),
                    "mean_score_ci": calculate_ci(scores),
                    "median_score": float(np.median(scores)),
                    "min_score": float(np.min(scores)),
                    "max_score": float(np.max(scores)),
                    "std_score": float(np.std(scores, ddof=1)) if len(scores) > 1 else 0.0,
                })
            
            if latencies:
                model_stats.update({
                    "avg_latency_ms": float(np.mean(latencies)),
                    "p95_latency_ms": float(np.percentile(latencies, 95)),
                })
            
            # Calculate token throughput if usage is available
            prompt_tokens = []
            comp_tokens = []
            for r in model_specific_results:
                if r.response and r.response.usage:
                    prompt_tokens.append(r.response.usage.get("prompt_tokens", 0))
                    comp_tokens.append(r.response.usage.get("completion_tokens", 0))
            
            if comp_tokens and sum(latencies) > 0:
                total_comp = sum(comp_tokens)
                total_time_sec = sum(latencies) / 1000
                model_stats["tokens_per_sec"] = total_comp / total_time_sec
            
            stats[model] = model_stats
        
        # Overall stats
        all_scores = [r.score for r in results if r.score is not None]
        all_correct_results = [1 if r.correct is True else 0 for r in results]
        total_n = len(results)
        
        stats["overall"] = {
            "total_samples": total_n,
            "scored_count": len(all_scores),
            "correct_count": sum(all_correct_results),
            "accuracy": sum(all_correct_results) / total_n if total_n > 0 else 0.0,
            "accuracy_ci": calculate_proportion_ci(sum(all_correct_results) / total_n, total_n) if total_n > 0 else 0.0,
        }
        
        if all_scores:
            stats["overall"].update({
                "mean_score": float(np.mean(all_scores)),
                "mean_score_ci": calculate_ci(all_scores),
                "median_score": float(np.median(all_scores)),
                "min_score": float(np.min(all_scores)),
                "max_score": float(np.max(all_scores)),
                "std_score": float(np.std(all_scores, ddof=1)) if len(all_scores) > 1 else 0.0,
            })
        
        return stats
