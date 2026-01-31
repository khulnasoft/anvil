# Evaluation Methods

This document covers the different evaluation methods and how to use them effectively.

## Evaluation Types

### 1. Multiple Choice

Multiple choice evaluations test a model's ability to select the correct answer from a set of options.

#### When to Use
- Knowledge testing
- Reading comprehension
- Logical reasoning with discrete choices
- Standardized testing scenarios

#### Configuration
```yaml
type: "multiple_choice"
config:
  options: ["A", "B", "C", "D"]        # Available answer choices
  require_reasoning: true              # Require step-by-step reasoning
  case_sensitive: false               # Case sensitivity for matching
```

#### Dataset Format
```json
{
  "id": "mcq_001",
  "question": "What is the capital of France?",
  "expected": "B",
  "options": {
    "A": "London",
    "B": "Paris", 
    "C": "Berlin",
    "D": "Madrid"
  },
  "metadata": {
    "difficulty": "easy",
    "category": "geography"
  }
}
```

#### Response Format
Models should respond with:
```
Reasoning: France is a country in Western Europe. The capital city of France is Paris, which has been its political and cultural center for centuries.

Answer: B
```

#### Scoring
- **Exact Match**: Requires exact letter match
- **Case Insensitive**: 'b' matches 'B'
- **Partial Credit**: Can be configured for partial matches

### 2. Freeform

Freeform evaluations test a model's ability to generate open-ended responses.

#### When to Use
- Creative writing
- Detailed explanations
- Summarization tasks
- Open-ended problem solving

#### Configuration
```yaml
type: "freeform"
config:
  max_length: 1000                    # Maximum response length
  require_context: false              # Whether context is required
  instructions: "Answer thoroughly"  # Custom instructions
```

#### Dataset Format
```json
{
  "id": "free_001",
  "question": "Explain the process of photosynthesis.",
  "expected": "Photosynthesis is the process by which plants convert sunlight into energy...",
  "context": "Consider a typical green plant in a sunny environment.",
  "metadata": {
    "difficulty": "medium",
    "category": "biology"
  }
}
```

#### Response Format
Models should provide a complete answer to the question.

#### Scoring
- **Exact Match**: String comparison with normalization
- **LLM Judge**: Uses another LLM to evaluate quality
- **Heuristics**: Keyword matching and similarity

### 3. Code Generation

Code generation evaluations test a model's ability to write functional code.

#### When to Use
- Programming challenges
- Algorithm implementation
- Code debugging tasks
- API usage examples

#### Configuration
```yaml
type: "code"
config:
  language: "python"                  # Target programming language
  require_tests: true                 # Require unit tests
  max_lines: 50                       # Maximum code length
  allow_imports: true                 # Allow external imports
```

#### Dataset Format
```json
{
  "id": "code_001",
  "question": "Write a function that returns the factorial of a number.",
  "expected": "def factorial(n):\n    if n <= 1:\n        return 1\n    return n * factorial(n-1)",
  "metadata": {
    "difficulty": "easy",
    "category": "algorithms",
    "language": "python"
  }
}
```

#### Response Format
Models should provide working code, optionally with tests:
```python
def factorial(n):
    """Calculate the factorial of a non-negative integer."""
    if n < 0:
        raise ValueError("Factorial is not defined for negative numbers")
    if n <= 1:
        return 1
    return n * factorial(n - 1)

# Test cases
def test_factorial():
    assert factorial(0) == 1
    assert factorial(1) == 1
    assert factorial(5) == 120
    assert factorial(10) == 3628800
```

#### Scoring
- **Syntax Validation**: Check if code is syntactically correct
- **Execution Testing**: Run code against test cases
- **Code Quality**: Check for good practices
- **Keyword Matching**: Ensure required elements are present

## Scoring Methods

### 1. Exact Match

Compares responses with expected answers using exact string matching.

#### Configuration
```yaml
scoring:
  method: "exact"
  case_sensitive: false               # Ignore case differences
  strip_whitespace: true              # Remove leading/trailing whitespace
  ignore_punctuation: true            # Remove punctuation
  normalize_numbers: true             # Convert number words to digits
```

#### Examples
- `"Paris"` matches `"paris"` (case insensitive)
- `"  Paris  "` matches `"Paris"` (whitespace stripped)
- `"Paris!"` matches `"Paris"` (punctuation ignored)
- `"four"` matches `"4"` (number normalization)

#### Best Practices
- Use for factual questions with clear answers
- Good for multiple choice and short answers
- Less suitable for creative or subjective responses

### 2. LLM Judge

Uses another LLM to evaluate response quality and correctness.

#### Configuration
```yaml
scoring:
  method: "llm_judge"
  judge_model: "gpt-4"               # Model to use for judging
  threshold: 0.7                     # Minimum score for correctness
  judge_prompt: "Evaluate the following response..."  # Custom prompt
```

#### Judge Prompt Template
```
You are an expert evaluator. Compare the expected answer with the actual answer and provide:

1. A score from 0.0 to 1.0 where:
   - 1.0 = Perfect match
   - 0.8 = Mostly correct with minor issues
   - 0.6 = Partially correct
   - 0.4 = Mostly incorrect
   - 0.0 = Completely wrong

2. Brief reasoning for your score

Expected Answer: {expected}
Actual Answer: {actual}

Score: [0.0-1.0]
Reasoning: [Your reasoning]
```

#### Advantages
- Handles nuanced and subjective responses
- Can evaluate quality, not just correctness
- Flexible for different task types

#### Disadvantages
- Slower than exact matching
- Requires additional API calls
- May have consistency issues

### 3. Heuristics

Uses rule-based approaches and similarity metrics for scoring.

#### Configuration
```yaml
scoring:
  method: "heuristics"
  algorithm: "fuzzy"                  # fuzzy, keyword, semantic
  threshold: 0.8                     # Similarity threshold
  keywords: ["important", "keywords"] # Required keywords
  weights:                           # Keyword weights
    "important": 0.5
    "keywords": 0.5
```

#### Algorithms

##### Fuzzy Matching
- **Levenshtein Distance**: Edit distance between strings
- **Jaro-Winkler**: Similarity for short strings
- **Cosine Similarity**: Vector-based similarity

##### Keyword Matching
- Checks for presence of important keywords
- Assigns weights to different keywords
- Calculates coverage percentage

##### Semantic Matching
- Uses embeddings for semantic similarity
- Handles paraphrasing and synonyms
- More computationally intensive

#### Use Cases
- Partial credit for partially correct answers
- Checking for required concepts or terms
- Evaluating code for specific patterns

## Advanced Evaluation Techniques

### 1. Chain of Thought

Encourage models to show their reasoning process:

```yaml
config:
  system_message: "Think step by step and explain your reasoning before giving the final answer."
  require_reasoning: true
```

### 2. Few-Shot Learning

Provide examples in the prompt:

```yaml
config:
  few_shot_examples:
    - question: "What is 2 + 2?"
      answer: "4"
    - question: "What is 5 + 3?"
      answer: "8"
```

### 3. Self-Consistency

Generate multiple responses and select the most consistent:

```yaml
config:
  num_samples: 3                      # Generate 3 responses
  consistency_threshold: 0.7           # Minimum agreement
```

### 4. Comparative Evaluation

Compare models directly on the same samples:

```bash
# Compare multiple models
forge eval benchmarks/math --models gpt-4o claude-3-sonnet llama3-70b

# Generate comparison report
forge eval benchmarks/math --models gpt-4o claude-3-sonnet --report html --output comparison_results
```

## Evaluation Design Best Practices

### 1. Dataset Quality

#### Sample Design
- **Clear Questions**: Unambiguous and well-defined
- **Appropriate Difficulty**: Match target skill level
- **Balanced Categories**: Even distribution across topics
- **Sufficient Size**: Statistical significance

#### Metadata
```json
{
  "metadata": {
    "difficulty": "easy|medium|hard",
    "category": "category_name",
    "subcategory": "specific_topic",
    "source": "source_reference",
    "author": "question_author",
    "created_date": "2024-01-01",
    "tags": ["tag1", "tag2"]
  }
}
```

### 2. Prompt Engineering

#### System Messages
```yaml
config:
  system_message: |
    You are an expert in the subject matter.
    Provide accurate, concise answers.
    Show your work when appropriate.
    If you're unsure, state your uncertainty.
```

#### Instructions
- Be specific about expected format
- Include examples of good responses
- Set appropriate tone and style
- Specify any constraints

### 3. Evaluation Metrics

#### Accuracy Metrics
- **Overall Accuracy**: Percentage of correct answers
- **Category-wise Accuracy**: Performance by topic
- **Difficulty-wise Accuracy**: Performance by difficulty

#### Quality Metrics
- **Response Length**: Average response length
- **Response Time**: Time to generate responses
- **Token Usage**: Average tokens per response

#### Error Analysis
- **Common Errors**: Frequently made mistakes
- **Error Patterns**: Types of errors
- **Failure Cases**: Specific failure scenarios

### 4. Statistical Analysis

Forge Evals automatically performs rigorous statistical analysis on all evaluation runs using its high-performance NumPy-based stats engine.

#### Automated Confidence Intervals
The framework calculates 95% confidence intervals (CI) for:
- **Accuracy (Categorical)**: Using Wald intervals for binomial proportions.
- **Mean Scores (Numerical)**: Using standard error for normally distributed scores.

These metrics are included in the reports and CLI summary to help you determine if performance differences between models are statistically significant.

#### Example Report Output
```json
{
  "summary": {
    "accuracy": 0.85,
    "accuracy_ci": 0.04,  // Real accuracy is likely between 0.81 and 0.89
    "mean_score": 0.87,
    "mean_score_ci": 0.03,
    "std_score": 0.12
  }
}
```

#### Significance Testing
- Compare model performance differences
- Use appropriate statistical tests
- Consider multiple comparisons

## Troubleshooting

### Common Issues

#### 1. Low Accuracy
- Check dataset quality and clarity
- Review prompt instructions
- Verify model configuration
- Consider different scoring methods

#### 2. Inconsistent Results
- Ensure deterministic settings (temperature = 0)
- Check for randomness in evaluation
- Verify reproducibility setup

#### 3. Performance Issues
- Reduce parallelism if resource constrained
- Use caching for repeated evaluations
- Optimize dataset size for testing

#### 4. Scoring Problems
- Verify expected answer format
- Check scoring configuration
- Test scoring on known examples

### Debugging Tools

#### Sample Testing
```bash
# Test single sample
forge eval --sample-id "sample_001" --debug

# Test with verbose output
forge eval benchmarks/math --verbose --limit 5
```

#### Model Testing
```bash
# Test model connection
forge test-model openai:gpt-4o

# Test model with custom prompt
forge test-model openai:gpt-4o --prompt "What is 2+2?"
```

#### Configuration Validation
```bash
# Validate configuration file
forge validate config.yaml

# Check dataset format
forge validate dataset.jsonl --type multiple_choice
```
