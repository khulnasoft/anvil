# Getting Started

Welcome to Forge Evals! This guide will help you get up and running with the framework quickly.

## Installation

### Prerequisites

- Python 3.8+
- Rust 1.70+ (for building the Rust components)
- Git

### Step 1: Clone the Repository

```bash
git clone https://github.com/your-org/forge-evals.git
cd forge-evals
```

### Step 2: Build and Install

```bash
# Run the build script
./scripts/build.sh
```

This will:
- Install Python dependencies
- Build the Rust components
- Install the package in development mode

### Step 3: Verify Installation

```bash
forge --help
forge list-components
```

You should see the help message and a list of available components.

## Your First Evaluation

### Quick Start with Built-in Benchmark

```bash
# Run the math benchmark with default settings
forge eval benchmarks/math
```

This will:
- Load the math benchmark dataset
- Run evaluation with default models
- Generate a JSON report in `./results/`

### Running with Specific Models

```bash
# Run with OpenAI and Anthropic models
forge eval benchmarks/math --models gpt-4o claude-3-sonnet

# Run with a local model via Ollama
forge eval benchmarks/math --models llama3:70b
```

### Customizing the Evaluation

```bash
# Increase parallelism for faster execution
forge eval benchmarks/math --parallel 8

# Limit the number of samples (useful for testing)
forge eval benchmarks/math --limit 10

# Generate an HTML report with visualizations
forge eval benchmarks/math --report html
```

## Configuration

### Environment Variables

Set up your API keys:

```bash
export OPENAI_API_KEY="your-openai-key"
export ANTHROPIC_API_KEY="your-anthropic-key"
```

### Model Configuration

You can configure models in several ways:

#### 1. Command Line
```bash
forge eval benchmarks/math --models openai:gpt-4o anthropic:claude-3-sonnet
```

#### 2. Configuration File
```yaml
# config.yaml
models:
  - name: "gpt-4o"
    provider: "openai"
    model_id: "gpt-4o"
    api_key: "${OPENAI_API_KEY}"
    max_tokens: 2048
    temperature: 0.0
```

#### 3. Environment Variables
```bash
export FORGE_DEFAULT_MODELS="gpt-4o,claude-3-sonnet"
```

## Creating Your Own Evaluation

### Step 1: Create a Dataset

Create a JSONL file with your evaluation samples:

```json
{"id": "sample_1", "question": "What is 2 + 2?", "expected": "4"}
{"id": "sample_2", "question": "What is the capital of France?", "expected": "Paris"}
```

### Step 2: Create Evaluation Config

```yaml
# my_eval.yaml
name: "My Custom Evaluation"
description: "Testing my custom dataset"

type: "freeform"
dataset:
  name: "my_dataset"
  file: "my_data.jsonl"
  format: "jsonl"

config:
  instructions: "Answer the following question accurately."

scoring:
  method: "exact"
  case_sensitive: false

models:
  - name: "gpt-4o"
    provider: "openai"
    model_id: "gpt-4o"
```

### Step 3: Run the Evaluation

```bash
forge run my_eval.yaml
```

## Understanding the Results

### JSON Report Structure

```json
{
  "timestamp": "2024-01-01T12:00:00Z",
  "total_samples": 100,
  "summary": {
    "accuracy": 0.85,
    "mean_score": 0.82,
    "correct_count": 85
  },
  "results": [
    {
      "sample_id": "sample_1",
      "score": 1.0,
      "correct": true,
      "response": {
        "content": "4",
        "usage": {"total_tokens": 10}
      }
    }
  ]
}
```

### HTML Report

The HTML report provides:
- 📊 Interactive charts
- 📋 Detailed result tables
- 🔍 Sample-by-sample analysis
- 📈 Performance metrics

Open `results/report.html` in your browser to view it.

## Advanced Usage

### Parallel Execution

```bash
# Use 16 parallel workers
forge eval benchmarks/math --parallel 16

# Auto-detect optimal parallelism based on CPU cores
forge eval benchmarks/math --parallel auto
```

### Caching

Forge Evals automatically caches results to avoid redundant computations:

```bash
# Enable/disable caching
forge eval benchmarks/math --cache
forge eval benchmarks/math --no-cache

# Clear cache
forge cache clear
```

### Custom Scoring

Create a custom scoring method:

```python
# python/forge_evals/scoring/custom.py
from .base import BaseScorer

class CustomScorer(BaseScorer):
    def score(self, sample, result):
        # Your custom scoring logic
        return {"score": 0.5, "correct": False}
```

Register it in the registry and use it in your config.

## Troubleshooting

### Common Issues

#### 1. Build Failures
```bash
# Update Rust toolchain
rustup update stable

# Clean and rebuild
cargo clean
./scripts/build.sh
```

#### 2. Model Connection Issues
```bash
# Check API keys
echo $OPENAI_API_KEY
echo $ANTHROPIC_API_KEY

# Test model connection
forge test-model openai:gpt-4o
```

#### 3. Memory Issues
```bash
# Reduce parallelism
forge eval benchmarks/math --parallel 2

# Limit dataset size
forge eval benchmarks/math --limit 100
```

### Getting Help

- 📖 Check the [Documentation](concepts.md)
- 🐛 [Report Issues](https://github.com/your-org/forge-evals/issues)
- 💬 [Join Discussions](https://github.com/your-org/forge-evals/discussions)

## Next Steps

- Read about [Core Concepts](concepts.md)
- Learn about [Evaluation Methods](evals.md)
- Explore [Benchmarking](benchmarks.md)
- Check out the [API Reference](../python/forge_evals/)
