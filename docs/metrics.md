# Performance Metrics

Forge Evals automatically tracks comprehensive performance metrics for all evaluations.

## Automatic Metrics Collection

Every evaluation run collects the following metrics without any configuration:

### Latency Metrics

#### Per-Request Latency
- **`execution_time_ms`**: Total time from request to response (milliseconds)
- **`avg_latency_ms`**: Mean latency across all samples
- **`p95_latency_ms`**: 95th percentile latency (useful for SLA monitoring)

#### Example Output
```json
{
  "model_stats": {
    "gpt-4o": {
      "avg_latency_ms": 1247.3,
      "p95_latency_ms": 2103.8
    }
  }
}
```

### Throughput Metrics

#### Token Throughput
- **`tokens_per_sec`**: Completion tokens generated per second
- Calculated as: `total_completion_tokens / total_time_seconds`

#### Example Output
```json
{
  "model_stats": {
    "gpt-4o": {
      "tokens_per_sec": 42.7,
      "total_samples": 100
    }
  }
}
```

### Accuracy Metrics

#### Categorical Accuracy
- **`accuracy`**: Proportion of correct responses (0.0 to 1.0)
- **`accuracy_ci`**: 95% confidence interval margin
- **Interpretation**: True accuracy is likely between `accuracy ± accuracy_ci`

#### Numerical Scores
- **`mean_score`**: Average score across all samples
- **`mean_score_ci`**: 95% confidence interval margin
- **`median_score`**: Median score (robust to outliers)
- **`std_score`**: Standard deviation of scores

#### Example Output
```json
{
  "model_stats": {
    "gpt-4o": {
      "accuracy": 0.85,
      "accuracy_ci": 0.04,
      "mean_score": 0.87,
      "mean_score_ci": 0.03,
      "median_score": 0.90,
      "std_score": 0.12
    }
  }
}
```

**Interpretation**: The model achieved 85% accuracy, and we're 95% confident the true accuracy is between 81% and 89%.

## Statistical Rigor

### Confidence Intervals

Forge Evals uses **NumPy** to calculate scientifically sound confidence intervals:

#### For Categorical Accuracy (Binomial Proportions)
Uses the **Wald interval**:
```
CI = 1.96 × √(p(1-p)/n)
```
Where:
- `p` = observed accuracy
- `n` = sample size
- `1.96` = z-score for 95% confidence

#### For Numerical Scores (Continuous Variables)
Uses **standard error**:
```
CI = 1.96 × (σ / √n)
```
Where:
- `σ` = standard deviation
- `n` = sample size

### Sample Size Recommendations

| Desired CI Width | Minimum Samples |
|------------------|-----------------|
| ±10% | 100 |
| ±5% | 400 |
| ±2% | 2,500 |
| ±1% | 10,000 |

**Example**: To claim "Model A is 5% more accurate than Model B" with 95% confidence, you need at least 400 samples per model.

## Performance Comparison

### Comparing Models

When evaluating multiple models, Forge Evals provides comparative statistics:

```python
results = await runner.run()

# Access per-model stats
gpt4_stats = results['stats']['gpt-4o']
claude_stats = results['stats']['claude-3-sonnet']

# Compare accuracy
accuracy_diff = gpt4_stats['accuracy'] - claude_stats['accuracy']
combined_ci = gpt4_stats['accuracy_ci'] + claude_stats['accuracy_ci']

if abs(accuracy_diff) > combined_ci:
    print(f"Statistically significant difference: {accuracy_diff:.1%}")
else:
    print("No significant difference detected")
```

### Latency Comparison

```python
# Compare P95 latency
gpt4_p95 = gpt4_stats['p95_latency_ms']
claude_p95 = claude_stats['p95_latency_ms']

speedup = claude_p95 / gpt4_p95
print(f"GPT-4 is {speedup:.2f}x faster at P95")
```

### Throughput Comparison

```python
# Compare token throughput
gpt4_tps = gpt4_stats['tokens_per_sec']
claude_tps = claude_stats['tokens_per_sec']

print(f"GPT-4: {gpt4_tps:.1f} tokens/sec")
print(f"Claude: {claude_tps:.1f} tokens/sec")
```

## Accessing Metrics

### Python API

```python
from forge_evals import EvalRunner, EvalConfig

config = EvalConfig.from_yaml("benchmarks/math/eval.yaml")
runner = EvalRunner(config)
results = await runner.run()

# Overall statistics
overall = results['stats']['overall']
print(f"Total Samples: {overall['total_samples']}")
print(f"Accuracy: {overall['accuracy']:.1%} ± {overall['accuracy_ci']:.1%}")

# Per-model statistics
for model_name, stats in results['stats'].items():
    if model_name == 'overall':
        continue
    print(f"\n{model_name}:")
    print(f"  Accuracy: {stats['accuracy']:.1%}")
    print(f"  Avg Latency: {stats['avg_latency_ms']:.0f}ms")
    print(f"  P95 Latency: {stats['p95_latency_ms']:.0f}ms")
    print(f"  Throughput: {stats.get('tokens_per_sec', 0):.1f} tok/s")
```

### CLI Output

```bash
forge eval benchmarks/math --models gpt-4o claude-3-sonnet

# Output includes:
# ✅ Evaluation completed!
# 
# Model: gpt-4o
#   Accuracy: 85.0% ± 4.0%
#   Avg Latency: 1247ms
#   P95 Latency: 2104ms
#   Throughput: 42.7 tok/s
#
# Model: claude-3-sonnet
#   Accuracy: 82.0% ± 4.2%
#   Avg Latency: 987ms
#   P95 Latency: 1654ms
#   Throughput: 51.3 tok/s
```

### JSON Reports

All metrics are saved to `results/report.json`:

```json
{
  "stats": {
    "gpt-4o": {
      "total_samples": 100,
      "accuracy": 0.85,
      "accuracy_ci": 0.04,
      "mean_score": 0.87,
      "mean_score_ci": 0.03,
      "avg_latency_ms": 1247.3,
      "p95_latency_ms": 2103.8,
      "tokens_per_sec": 42.7
    }
  },
  "results": [...]
}
```

## Advanced Use Cases

### Cost Analysis

Combine throughput metrics with pricing to estimate costs:

```python
# GPT-4 pricing (example)
PRICE_PER_1M_TOKENS = 30.0  # $30 per 1M tokens

total_tokens = sum(
    r.response.usage.get('total_tokens', 0) 
    for r in results['results']
)

cost = (total_tokens / 1_000_000) * PRICE_PER_1M_TOKENS
print(f"Total cost: ${cost:.2f}")
```

### SLA Monitoring

Track P95 latency against SLA targets:

```python
SLA_P95_MS = 2000  # 2 second SLA

for model, stats in results['stats'].items():
    p95 = stats.get('p95_latency_ms', 0)
    if p95 > SLA_P95_MS:
        print(f"⚠️ {model} violated SLA: {p95:.0f}ms > {SLA_P95_MS}ms")
    else:
        print(f"✅ {model} met SLA: {p95:.0f}ms")
```

### Regression Detection

Compare current run against baseline:

```python
import json

# Load baseline
with open('baseline_results.json') as f:
    baseline = json.load(f)

# Compare accuracy
baseline_acc = baseline['stats']['gpt-4o']['accuracy']
current_acc = results['stats']['gpt-4o']['accuracy']

regression = baseline_acc - current_acc
if regression > 0.05:  # 5% regression threshold
    print(f"⚠️ Accuracy regression detected: -{regression:.1%}")
```

## Exporting Metrics

### Prometheus Format

```python
# Export to Prometheus
with open('metrics.prom', 'w') as f:
    for model, stats in results['stats'].items():
        f.write(f'eval_accuracy{{model="{model}"}} {stats["accuracy"]}\n')
        f.write(f'eval_latency_p95{{model="{model}"}} {stats["p95_latency_ms"]}\n')
```

### CSV Format

```python
import csv

with open('metrics.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['Model', 'Accuracy', 'Avg Latency', 'P95 Latency', 'Throughput'])
    
    for model, stats in results['stats'].items():
        writer.writerow([
            model,
            stats['accuracy'],
            stats['avg_latency_ms'],
            stats['p95_latency_ms'],
            stats.get('tokens_per_sec', 0)
        ])
```

## Best Practices

1. **Run Multiple Times**: Single runs can be noisy; run 3-5 times and average
2. **Use Large Samples**: Aim for 400+ samples for reliable confidence intervals
3. **Control Variables**: Keep temperature, max_tokens consistent across runs
4. **Monitor Trends**: Track metrics over time to detect regressions
5. **Consider Costs**: Balance sample size with API costs

## Troubleshooting

### High Variance in Scores
- **Cause**: Small sample size or inconsistent model behavior
- **Solution**: Increase sample size or set `temperature=0` for determinism

### Missing Token Metrics
- **Cause**: Model doesn't return usage information
- **Solution**: Use models that provide token counts (OpenAI, Anthropic)

### Unrealistic Latency
- **Cause**: Network issues or rate limiting
- **Solution**: Run from stable network, implement retry logic
