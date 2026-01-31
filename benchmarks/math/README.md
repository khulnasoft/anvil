# Mathematical Reasoning Benchmark

This benchmark evaluates a model's ability to solve mathematical problems across various categories including arithmetic, algebra, geometry, probability, and word problems.

## Categories

- **Arithmetic**: Basic operations, number properties
- **Algebra**: Linear equations, variables, expressions
- **Geometry**: Shapes, areas, perimeters, angles
- **Probability**: Basic probability calculations
- **Rate Problems**: Speed, distance, time calculations
- **Work Problems**: Collaborative work scenarios
- **Percentage**: Discount, interest calculations

## Dataset

- **Format**: Multiple choice with 4 options (A, B, C, D)
- **Size**: 15 problems (expandable)
- **Difficulty**: Easy to Medium
- **Scoring**: Exact match required

## Usage

```bash
# Run with default models
forge eval benchmarks/math

# Run with specific models
forge eval benchmarks/math --models gpt-4o claude-3-sonnet

# Run with custom parallelism
forge eval benchmarks/math --parallel 8

# Generate HTML report
forge eval benchmarks/math --report html
```

## Expected Performance

- **GPT-4**: ~90%+ accuracy
- **Claude-3 Sonnet**: ~85%+ accuracy  
- **Llama3-8B**: ~60-70% accuracy
- **Llama3-70B**: ~75-85% accuracy

## Adding New Problems

Add new problems to `dataset.jsonl` following this format:

```json
{
  "id": "math_XXX",
  "question": "Your math question here",
  "expected": "correct_answer",
  "options": {
    "A": "option1",
    "B": "option2", 
    "C": "option3",
    "D": "option4"
  },
  "metadata": {
    "difficulty": "easy|medium|hard",
    "category": "category_name"
  }
}
```
