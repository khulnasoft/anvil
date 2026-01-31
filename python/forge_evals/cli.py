"""Command line interface for Forge Evals."""

import asyncio
import yaml
from pathlib import Path
from typing import Optional
import click
from rich.console import Console

from .config import EvalConfig
from .runner import EvalRunner
from .registry import registry


console = Console()


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """🔨 Forge Evals - High-performance evaluation framework for LLMs."""
    pass


@cli.command()
@click.argument('config_path', type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(), help='Output directory')
@click.option('--parallel', '-p', type=int, help='Number of parallel workers')
@click.option('--models', '-m', multiple=True, help='Specific models to run')
@click.option('--limit', '-l', type=int, help='Limit number of samples')
@click.option('--cache/--no-cache', default=True, help='Enable/disable caching')
@click.option('--report-format', '-r', multiple=True, help='Report formats (json, html)')
def run(config_path: str, output: Optional[str], parallel: Optional[int], 
        models: tuple, limit: Optional[int], cache: bool, report_format: tuple):
    """Run an evaluation from a config file."""
    
    try:
        # Load config
        with open(config_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        config = EvalConfig(**config_data)
        
        # Override config with CLI options
        if output:
            config.output_dir = output
        if parallel:
            config.parallel_workers = parallel
        if limit:
            config.dataset.limit = limit
        if not cache:
            config.cache_results = False
        if report_format:
            config.report_formats = list(report_format)
        
        # Filter models if specified
        if models:
            config.models = [m for m in config.models if m.name in models]
            if not config.models:
                console.print(f"[red]No matching models found: {models}[/red]")
                return
        
        # Run evaluation
        runner = EvalRunner(config)
        results = asyncio.run(runner.run())
        
        # Display summary
        console.print(f"\n[green]✓ Evaluation completed![/green]")
        console.print(f"Duration: {results['duration']:.2f}s")
        
        if 'overall' in results['stats']:
            overall = results['stats']['overall']
            console.print(f"Accuracy: {overall['accuracy']:.1%}")
            console.print(f"Mean Score: {overall.get('mean_score', 'N/A')}")
        
        console.print(f"\nReports generated:")
        for path in results['report_paths']:
            console.print(f"  • {path}")
        
    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")
        raise click.Abort()


@cli.command()
@click.argument('benchmark_path', type=click.Path(exists=True))
@click.option('--models', '-m', multiple=True, required=True, help='Models to evaluate')
@click.option('--parallel', '-p', default=4, help='Number of parallel workers')
@click.option('--output', '-o', default='./results', help='Output directory')
@click.option('--report', '-r', default='html', help='Report format (json, html)')
@click.option('--limit', '-l', type=int, help='Limit number of samples')
@click.option('--scoring', '-s', default='exact', help='Scoring method')
@click.option('--rust', is_flag=True, help='Use Rust performance engine')
def eval(benchmark_path: str, models: tuple, parallel: int, output: str, 
         report: str, limit: Optional[int], scoring: str, rust: bool):
    """Quick evaluation of a benchmark."""
    
    try:
        benchmark_path = Path(benchmark_path)
        
        # Load benchmark config
        eval_config_path = benchmark_path / "eval.yaml"
        if not eval_config_path.exists():
            console.print(f"[red]eval.yaml not found in {benchmark_path}[/red]")
            return
        
        with open(eval_config_path, 'r') as f:
            eval_data = yaml.safe_load(f)
        
        # Create model configs
        model_configs = []
        for model_name in models:
            if ':' in model_name:
                provider, model_id = model_name.split(':', 1)
            else:
                provider = "openai"  # Default
                model_id = model_name
            
            model_configs.append({
                "name": model_name,
                "provider": provider,
                "model_id": model_id,
                "max_tokens": 2048,
                "temperature": 0.0,
            })
        
        # Create evaluation config
        config_data = {
            "name": eval_data.get("name", benchmark_path.name),
            "description": eval_data.get("description", ""),
            "dataset": {
                "name": eval_data.get("dataset", {}).get("name", benchmark_path.name),
                "path": benchmark_path / eval_data.get("dataset", {}).get("file", "dataset.jsonl"),
                "format": eval_data.get("dataset", {}).get("format", "jsonl"),
                "limit": limit,
            },
            "models": model_configs,
            "scoring": {
                "method": scoring,
            },
            "output_dir": output,
            "parallel_workers": parallel,
            "cache_results": True,
            "report_formats": [report],
            "use_rust_engine": rust,
            "eval_type": eval_data.get("type", "freeform"),
            "eval_config": eval_data.get("config", {}),
        }
        
        config = EvalConfig(**config_data)
        
        # Run evaluation
        runner = EvalRunner(config)
        results = asyncio.run(runner.run())
        
        # Display summary
        console.print(f"\n[green]✓ Evaluation completed![/green]")
        console.print(f"Duration: {results['duration']:.2f}s")
        
        if 'overall' in results['stats']:
            overall = results['stats']['overall']
            console.print(f"Accuracy: {overall['accuracy']:.1%}")
            console.print(f"Mean Score: {overall.get('mean_score', 'N/A')}")
        
        console.print(f"\nReports generated:")
        for path in results['report_paths']:
            console.print(f"  • {path}")
        
    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")
        raise click.Abort()


@cli.command()
def list_components():
    """List available components."""
    
    console.print("[bold]Available Models:[/bold]")
    for name in registry.list_models().keys():
        console.print(f"  • {name}")
    
    console.print(f"\n[bold]Available Evaluations:[/bold]")
    for name in registry.list_evals().keys():
        console.print(f"  • {name}")
    
    console.print(f"\n[bold]Available Scorers:[/bold]")
    for name in registry.list_scorers().keys():
        console.print(f"  • {name}")
    
    console.print(f"\n[bold]Available Reporters:[/bold]")
    for name in registry.list_reporters().keys():
        console.print(f"  • {name}")


@cli.command()
@click.argument('name')
@click.argument('path', type=click.Path())
def init(name: str, path: str):
    """Initialize a new benchmark."""
    
    try:
        benchmark_path = Path(path)
        benchmark_path.mkdir(parents=True, exist_ok=True)
        
        # Create eval.yaml
        eval_config = {
            "name": name,
            "description": f"{name} benchmark",
            "type": "freeform",
            "dataset": {
                "name": name,
                "file": "dataset.jsonl",
                "format": "jsonl"
            },
            "config": {}
        }
        
        with open(benchmark_path / "eval.yaml", 'w') as f:
            yaml.dump(eval_config, f, default_flow_style=False)
        
        # Create sample dataset
        sample_data = [
            {
                "id": "sample_1",
                "question": "What is the capital of France?",
                "expected": "Paris"
            },
            {
                "id": "sample_2", 
                "question": "What is 2 + 2?",
                "expected": "4"
            }
        ]
        
        import json
        with open(benchmark_path / "dataset.jsonl", 'w') as f:
            for item in sample_data:
                f.write(json.dumps(item) + '\n')
        
        console.print(f"[green]✓ Benchmark '{name}' created at {benchmark_path}[/green]")
        console.print("Edit eval.yaml and dataset.jsonl to customize your benchmark.")
        
    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")
        raise click.Abort()


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
