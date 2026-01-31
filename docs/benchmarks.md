# Benchmarks

This document covers the built-in benchmarks and how to create your own.

## Built-in Benchmarks

### Math Benchmark

#### Overview
Tests mathematical reasoning and problem-solving capabilities across various domains.

#### Categories
- **Arithmetic**: Basic operations, number properties
- **Algebra**: Equations, variables, expressions
- **Geometry**: Shapes, areas, perimeters, angles
- **Probability**: Basic probability calculations
- **Rate Problems**: Speed, distance, time
- **Work Problems**: Collaborative scenarios
- **Percentage**: Discounts, interest calculations

#### Dataset Statistics
- **Samples**: 15 problems (expandable)
- **Format**: Multiple choice (4 options)
- **Difficulty**: Easy to Medium
- **Languages**: English

#### Usage
```bash
# Run with default settings
forge eval benchmarks/math

# Run with specific models
forge eval benchmarks/math --models gpt-4o claude-3-sonnet

# Generate detailed report
forge eval benchmarks/math --report html --parallel 8
```

#### Expected Performance
| Model | Expected Accuracy |
|-------|------------------|
| GPT-4 | 90%+ |
| Claude-3 Sonnet | 85%+ |
| Llama3-70B | 75-85% |
| Llama3-8B | 60-70% |

### Coding Benchmark

#### Overview
Evaluates code generation, debugging, and algorithmic problem-solving skills.

#### Categories
- **Algorithms**: Sorting, searching, graph algorithms
- **Data Structures**: Arrays, trees, hash tables
- **String Manipulation**: Pattern matching, parsing
- **Mathematical Functions**: Numerical computations
- **File I/O**: Reading and writing files
- **API Integration**: Working with external services

#### Dataset Statistics
- **Samples**: 20 problems (planned)
- **Format**: Code generation with tests
- **Languages**: Python, JavaScript, Java
- **Difficulty**: Medium to Hard

#### Usage
```bash
# Run coding benchmark
forge eval benchmarks/coding

# Test specific language
forge eval benchmarks/coding --config language=python

# Enable code execution testing
forge eval benchmarks/coding --config execute_tests=true
```

### Reasoning Benchmark

#### Overview
Tests logical reasoning, critical thinking, and analytical capabilities.

#### Categories
- **Logical Deduction**: Syllogisms, logical puzzles
- **Causal Reasoning**: Cause and effect relationships
- **Analogical Reasoning**: Pattern recognition and analogies
- **Spatial Reasoning**: Mental rotation and visualization
- **Temporal Reasoning**: Time-based reasoning
- **Quantitative Reasoning**: Numerical analysis

#### Dataset Statistics
- **Samples**: 25 problems (planned)
- **Format**: Freeform responses
- **Difficulty**: Medium to Hard
- **Evaluation**: LLM Judge scoring

#### Usage
```bash
# Run reasoning benchmark
forge eval benchmarks/reasoning

# Use LLM judge for scoring
forge eval benchmarks/reasoning --scoring llm_judge

# Generate detailed analysis
forge eval benchmarks/reasoning --report html --verbose
```

## Creating Custom Benchmarks

### Step 1: Create Benchmark Directory

```bash
mkdir benchmarks/my_benchmark
cd benchmarks/my_benchmark
```

### Step 2: Create Configuration

Create `eval.yaml`:

```yaml
name: "My Custom Benchmark"
description: "Description of what this benchmark tests"

type: "freeform"  # or "multiple_choice", "code"
dataset:
  name: "my_dataset"
  file: "dataset.jsonl"
  format: "jsonl"

config:
  # Task-specific configuration
  system_message: "You are an expert assistant..."
  instructions: "Answer the following questions..."
  require_context: false

scoring:
  method: "exact"  # or "llm_judge", "heuristics"
  threshold: 0.8
  case_sensitive: false

models:
  - name: "gpt-4o"
    provider: "openai"
    model_id: "gpt-4o"
    max_tokens: 1024
    temperature: 0.0
```

### Step 3: Create Dataset

Create `dataset.jsonl` with your evaluation samples.

#### Multiple Choice Format
```json
{"id": "sample_001", "question": "What is 2 + 2?", "expected": "B", "options": {"A": "3", "B": "4", "C": "5", "D": "6"}, "metadata": {"difficulty": "easy"}}
{"id": "sample_002", "question": "What is the capital of France?", "expected": "A", "options": {"A": "Paris", "B": "London", "C": "Berlin", "D": "Madrid"}, "metadata": {"difficulty": "easy"}}
```

#### Freeform Format
```json
{"id": "sample_001", "question": "Explain the concept of gravity.", "expected": "Gravity is a fundamental force...", "context": "Consider everyday examples", "metadata": {"difficulty": "medium"}}
{"id": "sample_002", "question": "What are the benefits of renewable energy?", "expected": "Renewable energy offers several benefits...", "metadata": {"difficulty": "medium"}}
```

#### Code Generation Format
```json
{"id": "sample_001", "question": "Write a function to check if a number is prime.", "expected": "def is_prime(n): ...", "metadata": {"difficulty": "medium", "language": "python"}}
{"id": "sample_002", "question": "Implement binary search algorithm.", "expected": "def binary_search(arr, target): ...", "metadata": {"difficulty": "medium", "language": "python"}}
```

### Step 4: Add Documentation

Create `README.md`:

```markdown
# My Custom Benchmark

## Description
Brief description of what this benchmark tests.

## Categories
- Category 1: Description
- Category 2: Description

## Dataset
- Size: X samples
- Format: Multiple choice / Freeform / Code
- Difficulty: Easy / Medium / Hard
- Languages: English / Other

## Usage
```bash
forge eval benchmarks/my_benchmark
```

## Expected Performance
- GPT-4: X%+
- Claude-3: Y%+
- Other models: Z%+

## Adding New Problems
Instructions for adding new problems...
```

### Step 5: Test Your Benchmark

```bash
# Test with a small sample
forge eval benchmarks/my_benchmark --limit 5 --verbose

# Validate configuration
forge validate benchmarks/my_benchmark/eval.yaml

# Validate dataset
forge validate benchmarks/my_benchmark/dataset.jsonl
```

## Benchmark Management

### Listing Benchmarks
```bash
# List all available benchmarks
forge list-benchmarks

# Get benchmark info
forge info benchmarks/math
```

### Running Benchmarks

#### Single Benchmark
```bash
forge eval benchmarks/math
```

#### Multiple Benchmarks
```bash
forge eval benchmarks/math benchmarks/coding benchmarks/reasoning
```

#### With Custom Configuration
```bash
forge eval benchmarks/math --models gpt-4o claude-3-sonnet --parallel 8 --report html
```

### Benchmark Suites

Create a suite configuration to run multiple benchmarks:

```yaml
# suite.yaml
name: "Comprehensive Evaluation"
benchmarks:
  - benchmarks/math
  - benchmarks/coding
  - benchmarks/reasoning

models:
  - name: "gpt-4o"
    provider: "openai"
    model_id: "gpt-4o"
  - name: "claude-3-sonnet"
    provider: "anthropic"
    model_id: "claude-3-sonnet-20240229"

config:
  parallel: 8
  report: html
  output: "./suite_results"
```

Run the suite:
```bash
forge run-suite suite.yaml
```

## Dataset Management

### Dataset Formats

#### JSONL (Recommended)
```json
{"id": "1", "question": "Question 1", "expected": "Answer 1"}
{"id": "2", "question": "Question 2", "expected": "Answer 2"}
```

#### JSON
```json
[
  {"id": "1", "question": "Question 1", "expected": "Answer 1"},
  {"id": "2", "question": "Question 2", "expected": "Answer 2"}
]
```

#### CSV
```csv
id,question,expected
1,Question 1,Answer 1
2,Question 2,Answer 2
```

### Dataset Validation

```bash
# Validate dataset format
forge validate dataset.jsonl --type multiple_choice

# Check for missing fields
forge validate dataset.jsonl --check-required

# Analyze dataset statistics
forge analyze dataset.jsonl
```

### Dataset Augmentation

#### Adding Metadata
```json
{
  "id": "sample_001",
  "question": "What is 2 + 2?",
  "expected": "4",
  "metadata": {
    "difficulty": "easy",
    "category": "arithmetic",
    "subcategory": "addition",
    "source": "custom",
    "tags": ["basic", "math"],
    "author": "benchmark_creator",
    "created_date": "2024-01-01"
  }
}
```

#### Quality Checks
- **Uniqueness**: No duplicate questions
- **Balance**: Even distribution across categories
- **Clarity**: Clear and unambiguous questions
- **Accuracy**: Correct expected answers

## Performance Analysis

### Benchmark Metrics

#### Accuracy Metrics
- **Overall Accuracy**: Percentage of correct answers
- **Category Accuracy**: Performance by category
- **Difficulty Accuracy**: Performance by difficulty level

#### Quality Metrics
- **Response Length**: Average response length
- **Response Time**: Time to generate responses
- **Token Usage**: Average tokens per response
- **Cost**: API costs per evaluation

#### Comparative Metrics
- **Model Rankings**: Relative performance
- **Improvement Over Time**: Progress tracking
- **Consistency**: Result stability

### Analysis Tools

#### Statistical Analysis
```bash
# Generate statistics
forge analyze benchmarks/math --stats

# Compare models
forge compare benchmarks/math --models gpt-4o claude-3-sonnet

# Trend analysis
forge trend benchmarks/math --time-range "2024-01-01:2024-12-31"
```

#### Error Analysis
```bash
# Show incorrect answers
forge errors benchmarks/math --model gpt-4o

# Analyze by category
forge analyze benchmarks/math --by-category

# Export for further analysis
forge export benchmarks/math --format csv --output analysis.csv
```

## Best Practices

### Dataset Design
1. **Clear Objectives**: Define what you're testing
2. **Balanced Content**: Even distribution across topics
3. **Appropriate Difficulty**: Match target skill level
4. **Quality Control**: Review and validate all samples
5. **Documentation**: Clear instructions and metadata

### Evaluation Design
1. **Consistent Formatting**: Standardized sample structure
2. **Fair Evaluation**: Unbiased scoring methods
3. **Reproducible Results**: Deterministic settings
4. **Comprehensive Coverage**: Test relevant skills
5. **Regular Updates**: Keep content current

### Performance Tracking
1. **Baseline Establishment**: Initial performance metrics
2. **Regular Testing**: Consistent evaluation schedule
3. **Version Control**: Track benchmark changes
4. **Result Archiving**: Store historical results
5. **Trend Analysis**: Monitor performance over time

## Contributing Benchmarks

### Submission Guidelines
1. **Quality Standards**: Meet quality criteria
2. **Documentation**: Complete documentation
3. **Testing**: Thorough testing required
4. **License**: Appropriate licensing
5. **Review**: Peer review process

### Review Process
1. **Initial Review**: Basic quality checks
2. **Technical Review**: Technical validation
3. **Community Review**: Community feedback
4. **Integration**: Integration into main repository
5. **Maintenance**: Ongoing maintenance plan

### Community Standards
- **Collaboration**: Work with community
- **Feedback**: Accept and incorporate feedback
- **Improvement**: Continuously improve benchmarks
- **Sharing**: Share insights and findings
- **Support**: Provide support to users
