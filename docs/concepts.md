# Core Concepts

This document explains the core concepts and architecture of Forge Evals.

## Architecture Overview

Forge Evals follows a layered architecture:

```
┌─────────────────────────────────────────┐
│              Python Layer                │
│  ┌─────────────┐ ┌─────────────────────┐ │
│  │    CLI      │ │   User Interface    │ │
│  └─────────────┘ └─────────────────────┘ │
│  ┌─────────────┐ ┌─────────────────────┐ │
│  │   Models    │ │    Evaluators      │ │
│  └─────────────┘ └─────────────────────┘ │
│  ┌─────────────┐ ┌─────────────────────┐ │
│  │   Scorers   │ │    Reporters       │ │
│  └─────────────┘ └─────────────────────┘ │
└─────────────────────────────────────────┘
┌─────────────────────────────────────────┐
│               Rust Layer                 │
│  ┌─────────────┐ ┌─────────────────────┐ │
│  │    Engine   │ │    Executor        │ │
│  └─────────────┘ └─────────────────────┘ │
│  ┌─────────────┐ ┌─────────────────────┐ │
│  │    Cache    │ │     Sandbox        │ │
│  └─────────────┘ └─────────────────────┘ │
└─────────────────────────────────────────┘
```

## Key Components

### 1. Models

Models are adapters that interface with different LLM providers.

#### Supported Providers
- **OpenAI**: GPT models via OpenAI API
- **Anthropic**: Claude models via Anthropic API  
- **Local**: Local models via command-line tools (Ollama, etc.)

#### Model Configuration
```yaml
models:
  - name: "gpt-4o"
    provider: "openai"
    model_id: "gpt-4o"
    api_key: "${OPENAI_API_KEY}"
    max_tokens: 2048
    temperature: 0.0
    top_p: 1.0
```

#### Model Lifecycle
1. **Initialization**: Create client with API configuration
2. **Generation**: Send prompts and receive responses
3. **Error Handling**: Retry logic and fallback mechanisms
4. **Rate Limiting**: Respect API rate limits

### 2. Evaluators

Evaluators define how to structure prompts and parse responses for different task types.

#### Built-in Evaluators

##### Multiple Choice
```python
class MultipleChoiceEval(BaseEval):
    def prepare_messages(self, sample):
        # Format question with options
        # Add instructions for selecting answer
        pass
    
    def parse_response(self, response, sample):
        # Extract answer letter (A, B, C, D)
        # Extract reasoning if required
        pass
```

##### Freeform
```python
class FreeformEval(BaseEval):
    def prepare_messages(self, sample):
        # Format open-ended question
        # Add context if available
        pass
    
    def parse_response(self, response, sample):
        # Extract answer text
        # Apply length limits if needed
        pass
```

##### Code Generation
```python
class CodeEval(BaseEval):
    def prepare_messages(self, sample):
        # Format coding problem
        # Add language-specific instructions
        pass
    
    def parse_response(self, response, sample):
        # Extract code blocks
        # Validate syntax
        pass
```

#### Custom Evaluators
Create custom evaluators by extending `BaseEval`:

```python
class CustomEval(BaseEval):
    def prepare_messages(self, sample):
        # Your custom prompt formatting
        return messages
    
    def parse_response(self, response, sample):
        # Your custom response parsing
        return {"answer": extracted_answer}
```

### 3. Scorers

Scorers evaluate model responses against expected answers.

#### Scoring Methods

##### Exact Match
- Compares strings after normalization
- Configurable case sensitivity, whitespace handling
- Fast and deterministic

##### LLM Judge
- Uses another LLM to evaluate responses
- Provides nuanced scoring and reasoning
- Configurable judge model and prompt

##### Heuristics
- Keyword matching and similarity metrics
- Customizable rules and weights
- Fast and flexible

##### Fuzzy Matching
- String similarity algorithms (Levenshtein, Jaro-Winkler)
- Handles minor variations and typos
- Configurable similarity thresholds

#### Scoring Pipeline
1. **Normalization**: Clean and standardize inputs
2. **Comparison**: Apply scoring algorithm
3. **Thresholding**: Convert scores to binary correctness
4. **Aggregation**: Compute statistics across samples

### 4. Reporters

Reporters generate output in different formats.

#### JSON Reporter
- Structured data for programmatic use
- Complete metadata and statistics
- Easy integration with other tools

#### HTML Reporter
- Interactive visualizations
- Charts and graphs
- Detailed sample-by-sample analysis

#### Custom Reporters
```python
class CustomReporter(BaseReporter):
    def generate_report(self, results, output_path, metadata):
        # Your custom report generation
        pass
```

### 5. Rust Engine

The Rust layer provides high-performance execution.

#### Core Components

##### Engine
- Orchestrates the evaluation process
- Manages parallel execution
- Handles caching and retries

##### Executor
- Manages model client connections
- Implements rate limiting and timeouts
- Provides unified interface for different providers

##### Cache
- High-performance caching system
- LRU eviction with configurable TTL
- Both memory and disk-based storage

##### Sandbox
- Safe code execution environment
- Resource limits and timeouts
- Support for multiple programming languages

## Data Flow

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Dataset   │───▶│  Evaluator  │───▶│    Model    │
└─────────────┘    └─────────────┘    └─────────────┘
                           │                   │
                           ▼                   ▼
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Report    │◀───│   Scorer    │◀───│  Response   │
└─────────────┘    └─────────────┘    └─────────────┘
```

1. **Dataset Loading**: Load samples from various formats
2. **Prompt Preparation**: Format prompts using evaluators
3. **Model Inference**: Generate responses via models
4. **Response Parsing**: Extract answers from responses
5. **Scoring**: Evaluate responses against expected answers
6. **Reporting**: Generate reports in desired formats

## Configuration System

### Hierarchical Configuration
```yaml
# Global defaults
default_parallel_workers: 4
default_timeout: 300
cache_enabled: true

# Evaluation-specific
evaluations:
  math:
    type: "multiple_choice"
    scoring:
      method: "exact"
      threshold: 1.0
  
  coding:
    type: "code"
    scoring:
      method: "heuristics"
      keywords: ["def", "class"]
```

### Environment Variable Substitution
```yaml
models:
  - name: "gpt-4o"
    api_key: "${OPENAI_API_KEY}"
    base_url: "${OPENAI_BASE_URL:-https://api.openai.com/v1}"
```

### Configuration Validation
- Schema validation using Pydantic
- Type checking and conversion
- Default value resolution

## Performance Optimizations

### Parallel Execution
- Configurable worker pools
- Async/await for non-blocking I/O
- Load balancing across models

### Caching
- Multi-level caching (memory + disk)
- Intelligent cache keys
- LRU eviction with TTL

### Resource Management
- Memory usage monitoring
- Rate limiting for API calls
- Timeout handling and retries

## Extensibility

### Plugin Architecture
- Registry-based component discovery
- Dynamic loading of custom components
- Configuration-driven component selection

### Custom Components
1. **Model Adapters**: Support new model providers
2. **Evaluators**: Handle new task types
3. **Scorers**: Implement custom scoring logic
4. **Reporters**: Generate custom output formats

### Integration Points
- **Pre-processing Hooks**: Transform samples before evaluation
- **Post-processing Hooks**: Modify results after scoring
- **Middleware**: Cross-cutting concerns (logging, metrics)

## Best Practices

### Dataset Design
- Clear and consistent formatting
- Comprehensive metadata
- Balanced difficulty distribution
- Adequate sample size

### Evaluation Design
- Appropriate task type selection
- Clear instructions and prompts
- Robust response parsing
- Fair scoring methods

### Performance Tuning
- Optimize parallelism for your hardware
- Use caching for repeated evaluations
- Monitor resource usage
- Set appropriate timeouts

### Result Analysis
- Look beyond aggregate metrics
- Analyze failure patterns
- Consider qualitative analysis
- Track performance over time
