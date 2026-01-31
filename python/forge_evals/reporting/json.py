"""JSON format reporter."""

import json
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path

from .base import BaseReporter
from ..evals.base import EvalResult


class JSONReporter(BaseReporter):
    """JSON format reporter."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.pretty = config.get("pretty", True)
        self.include_metadata = config.get("include_metadata", True)
    
    def generate_report(
        self, 
        results: List[EvalResult], 
        output_path: Path,
        metadata: Dict[str, Any] = None
    ) -> Path:
        """Generate JSON report."""
        # Prepare report data
        report_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_samples": len(results),
            "results": []
        }
        
        # Add metadata if provided
        if metadata and self.include_metadata:
            report_data["metadata"] = metadata
        
        # Process results
        for result in results:
            result_data = {
                "sample_id": result.sample_id,
                "score": result.score,
                "correct": result.correct,
                "error": result.error,
                "metadata": result.metadata,
            }
            
            # Add response info
            if result.response:
                result_data["response"] = {
                    "content": result.response.content,
                    "finish_reason": result.response.finish_reason,
                    "usage": result.response.usage,
                }
            
            report_data["results"].append(result_data)
        
        # Calculate summary statistics
        scores = [r.score for r in results if r.score is not None]
        if scores:
            import statistics
            report_data["summary"] = {
                "scored_count": len(scores),
                "mean_score": statistics.mean(scores),
                "median_score": statistics.median(scores),
                "min_score": min(scores),
                "max_score": max(scores),
                "std_score": statistics.stdev(scores) if len(scores) > 1 else 0.0,
            }
        
        # Count correct answers
        correct_count = sum(1 for r in results if r.correct is True)
        report_data["summary"]["correct_count"] = correct_count
        report_data["summary"]["accuracy"] = correct_count / len(results) if results else 0.0
        
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write JSON file
        with open(output_path, 'w', encoding='utf-8') as f:
            if self.pretty:
                json.dump(report_data, f, indent=2, ensure_ascii=False)
            else:
                json.dump(report_data, f, ensure_ascii=False)
        
        return output_path
