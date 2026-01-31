#!/bin/bash

# CI benchmark script for Forge Evals

set -e

echo "🏃 Running CI benchmarks..."

# Set up environment
export PYTHONPATH="${PYTHONPATH}:$(pwd)/python"

# Install dependencies
pip install -e ".[dev]"

# Run quick benchmarks with limited samples
echo "📊 Running math benchmark (5 samples)..."
forge eval benchmarks/math --models gpt-4o --limit 5 --parallel 2 --report json --output ./ci_results/math

echo "📊 Running coding benchmark (3 samples)..."
forge eval benchmarks/coding --models gpt-4o --limit 3 --parallel 1 --report json --output ./ci_results/coding

echo "📊 Running reasoning benchmark (3 samples)..."
forge eval benchmarks/reasoning --models gpt-4o --limit 3 --parallel 1 --report json --output ./ci_results/reasoning

# Simple validation check
if [ -d "./ci_results" ]; then
    echo "✅ CI Benchmarks completed successfully"
else
    echo "❌ Benchmark results directory missing"
    exit 1
fi

echo "🎉 CI benchmarks passed!"
