"""HTML format reporter."""

from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path
import json

from .base import BaseReporter
from ..evals.base import EvalResult


class HTMLReporter(BaseReporter):
    """HTML format reporter with interactive visualizations."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.include_charts = config.get("include_charts", True)
        self.theme = config.get("theme", "light")
    
    def generate_report(
        self, 
        results: List[EvalResult], 
        output_path: Path,
        metadata: Dict[str, Any] = None
    ) -> Path:
        """Generate HTML report."""
        # Calculate statistics
        stats = self._calculate_statistics(results)
        
        # Generate HTML content
        html_content = self._generate_html(results, stats, metadata)
        
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write HTML file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_path
    
    def _calculate_statistics(self, results: List[EvalResult]) -> Dict[str, Any]:
        """Calculate statistics from results."""
        scores = [r.score for r in results if r.score is not None]
        correct_count = sum(1 for r in results if r.correct is True)
        
        if scores:
            import statistics
            return {
                "total_samples": len(results),
                "scored_count": len(scores),
                "correct_count": correct_count,
                "accuracy": correct_count / len(results) if results else 0.0,
                "mean_score": statistics.mean(scores),
                "median_score": statistics.median(scores),
                "min_score": min(scores),
                "max_score": max(scores),
                "std_score": statistics.stdev(scores) if len(scores) > 1 else 0.0,
            }
        else:
            return {
                "total_samples": len(results),
                "scored_count": 0,
                "correct_count": correct_count,
                "accuracy": 0.0,
            }
    
    def _generate_html(self, results: List[EvalResult], stats: Dict[str, Any], metadata: Dict[str, Any]) -> str:
        """Generate HTML content."""
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Forge Evals Report</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.6;
            margin: 0;
            padding: 20px;
            background-color: {self._get_bg_color()};
            color: {self._get_text_color()};
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        .header {{
            background: {self._get_header_bg()};
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .stat-card {{
            background: {self._get_card_bg()};
            padding: 20px;
            border-radius: 8px;
            border: 1px solid {self._get_border_color()};
        }}
        .stat-value {{
            font-size: 2em;
            font-weight: bold;
            color: {self._get_primary_color()};
        }}
        .stat-label {{
            color: {self._get_muted_color()};
            font-size: 0.9em;
        }}
        .results-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }}
        .results-table th,
        .results-table td {{
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid {self._get_border_color()};
        }}
        .results-table th {{
            background: {self._get_header_bg()};
            font-weight: 600;
        }}
        .correct {{
            color: #10b981;
            font-weight: bold;
        }}
        .incorrect {{
            color: #ef4444;
            font-weight: bold;
        }}
        .chart-container {{
            background: {self._get_card_bg()};
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
            border: 1px solid {self._get_border_color()};
        }}
        .response-content {{
            max-width: 300px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }}
        .response-content:hover {{
            white-space: normal;
            word-wrap: break-word;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔨 Forge Evals Report</h1>
            <p>Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            {self._format_metadata(metadata)}
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-value">{stats['total_samples']}</div>
                <div class="stat-label">Total Samples</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{stats['accuracy']:.1%}</div>
                <div class="stat-label">Accuracy</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{stats.get('mean_score', 'N/A')}</div>
                <div class="stat-label">Mean Score</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{stats['correct_count']}</div>
                <div class="stat-label">Correct Answers</div>
            </div>
        </div>
        
        {self._generate_charts_section(results, stats)}
        
        <div class="results-section">
            <h2>Detailed Results</h2>
            <table class="results-table">
                <thead>
                    <tr>
                        <th>Sample ID</th>
                        <th>Score</th>
                        <th>Correct</th>
                        <th>Response</th>
                        <th>Error</th>
                    </tr>
                </thead>
                <tbody>
                    {self._generate_results_rows(results)}
                </tbody>
            </table>
        </div>
    </div>
    
    {self._generate_chart_script(results, stats)}
</body>
</html>"""
        return html
    
    def _get_bg_color(self) -> str:
        return "#ffffff" if self.theme == "light" else "#1a1a1a"
    
    def _get_text_color(self) -> str:
        return "#333333" if self.theme == "light" else "#e0e0e0"
    
    def _get_card_bg(self) -> str:
        return "#f8f9fa" if self.theme == "light" else "#2d2d2d"
    
    def _get_header_bg(self) -> str:
        return "#e9ecef" if self.theme == "light" else "#404040"
    
    def _get_border_color(self) -> str:
        return "#dee2e6" if self.theme == "light" else "#555555"
    
    def _get_primary_color(self) -> str:
        return "#007bff"
    
    def _get_muted_color(self) -> str:
        return "#6c757d" if self.theme == "light" else "#999999"
    
    def _format_metadata(self, metadata: Dict[str, Any]) -> str:
        """Format metadata for display."""
        if not metadata:
            return ""
        
        items = []
        for key, value in metadata.items():
            items.append(f"<strong>{key}:</strong> {value}")
        
        return f"<div>{' | '.join(items)}</div>"
    
    def _generate_charts_section(self, results: List[EvalResult], stats: Dict[str, Any]) -> str:
        """Generate charts section."""
        if not self.include_charts:
            return ""
        
        return """
        <div class="charts-section">
            <h2>Visualizations</h2>
            <div class="chart-container">
                <h3>Score Distribution</h3>
                <canvas id="scoreChart" width="400" height="200"></canvas>
            </div>
            <div class="chart-container">
                <h3>Correct vs Incorrect</h3>
                <canvas id="accuracyChart" width="400" height="200"></canvas>
            </div>
        </div>
        """
    
    def _generate_results_rows(self, results: List[EvalResult]) -> str:
        """Generate table rows for results."""
        rows = []
        for result in results:
            correct_class = "correct" if result.correct else "incorrect"
            correct_text = "✓" if result.correct else "✗"
            
            response_content = ""
            if result.response:
                response_content = result.response.content[:100]
                if len(result.response.content) > 100:
                    response_content += "..."
            
            rows.append(f"""
                <tr>
                    <td>{result.sample_id}</td>
                    <td>{result.score or 'N/A'}</td>
                    <td class="{correct_class}">{correct_text}</td>
                    <td class="response-content">{response_content}</td>
                    <td>{result.error or ''}</td>
                </tr>
            """)
        
        return "".join(rows)
    
    def _generate_chart_script(self, results: List[EvalResult], stats: Dict[str, Any]) -> str:
        """Generate JavaScript for charts."""
        if not self.include_charts:
            return ""
        
        # Prepare data for charts
        scores = [r.score for r in results if r.score is not None]
        correct_count = sum(1 for r in results if r.correct is True)
        incorrect_count = len(results) - correct_count
        
        return f"""
        <script>
        // Score Distribution Chart
        const scoreCtx = document.getElementById('scoreChart').getContext('2d');
        const scoreChart = new Chart(scoreCtx, {{
            type: 'histogram',
            data: {{
                labels: ['0-0.2', '0.2-0.4', '0.4-0.6', '0.6-0.8', '0.8-1.0'],
                datasets: [{{
                    label: 'Score Distribution',
                    data: [{scores}],
                    backgroundColor: 'rgba(54, 162, 235, 0.6)',
                    borderColor: 'rgba(54, 162, 235, 1)',
                    borderWidth: 1
                }}]
            }},
            options: {{
                responsive: true,
                scales: {{
                    y: {{
                        beginAtZero: true
                    }}
                }}
            }}
        }});
        
        // Accuracy Chart
        const accuracyCtx = document.getElementById('accuracyChart').getContext('2d');
        const accuracyChart = new Chart(accuracyCtx, {{
            type: 'doughnut',
            data: {{
                labels: ['Correct', 'Incorrect'],
                datasets: [{{
                    data: [{correct_count}, {incorrect_count}],
                    backgroundColor: ['#10b981', '#ef4444'],
                    borderColor: ['#059669', '#dc2626'],
                    borderWidth: 1
                }}]
            }},
            options: {{
                responsive: true
            }}
        }});
        </script>
        """
