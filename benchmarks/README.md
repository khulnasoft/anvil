# Benchmarks

This directory contains evaluation benchmarks for testing language models across different domains and capabilities.

## Structure

Each benchmark directory contains:
- `eval.yaml` - Benchmark configuration
- `dataset.jsonl` - Evaluation dataset
- `README.md` - Benchmark description and usage

## Available Benchmarks

### Math
Mathematical reasoning and problem-solving capabilities.

### Coding
Code generation, debugging, and algorithmic problem-solving.

### Reasoning
Logical reasoning, critical thinking, and analytical capabilities.

## Adding New Benchmarks

1. Create a new directory under `benchmarks/`
2. Add an `eval.yaml` configuration file
3. Add a `dataset.jsonl` with evaluation samples
4. Include a `README.md` with usage instructions

## Running Benchmarks

```bash
# Run a specific benchmark
forge eval benchmarks/math --models gpt-4o claude-3-sonnet

# Run with custom configuration
forge run examples/math_eval.yaml

# Run multiple benchmarks
forge eval benchmarks/math benchmarks/coding --parallel 8
```
