//! Core evaluation engine

use std::sync::Arc;
use tokio::sync::RwLock;
use serde::{Deserialize, Serialize};
use anyhow::Result;
use tracing::{info, warn, error};
use uuid::Uuid;

use crate::executor::Executor;
use crate::cache::CacheManager;
use crate::scoring::Scorer;

/// Configuration for the evaluation engine
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EngineConfig {
    /// Maximum number of parallel workers
    pub max_workers: usize,
    /// Timeout for individual evaluations (seconds)
    pub timeout_seconds: u64,
    /// Whether to enable caching
    pub enable_cache: bool,
    /// Cache directory
    pub cache_dir: Option<String>,
    /// Retry attempts for failed evaluations
    pub retry_attempts: u32,
}

impl Default for EngineConfig {
    fn default() -> Self {
        Self {
            max_workers: 4,
            timeout_seconds: 300,
            enable_cache: true,
            cache_dir: None,
            retry_attempts: 3,
        }
    }
}

/// Evaluation task definition
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EvalTask {
    /// Unique task identifier
    pub id: Uuid,
    /// Model configuration
    pub model: ModelConfig,
    /// Sample to evaluate
    pub sample: EvalSample,
    /// Evaluation configuration
    pub eval_config: serde_json::Value,
}

/// Model configuration
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ModelConfig {
    /// Model name
    pub name: String,
    /// Model provider (openai, anthropic, local)
    pub provider: String,
    /// Model identifier
    pub model_id: String,
    /// API configuration
    pub api_config: Option<serde_json::Value>,
    /// Generation parameters
    pub params: GenerationParams,
}

/// Generation parameters
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GenerationParams {
    /// Maximum tokens to generate
    pub max_tokens: u32,
    /// Temperature for sampling
    pub temperature: f32,
    /// Top-p sampling
    pub top_p: f32,
    /// Additional parameters
    pub extra: serde_json::Value,
}

impl Default for GenerationParams {
    fn default() -> Self {
        Self {
            max_tokens: 2048,
            temperature: 0.0,
            top_p: 1.0,
            extra: serde_json::Value::Object(Default::default()),
        }
    }
}

/// Evaluation sample
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EvalSample {
    /// Sample identifier
    pub id: String,
    /// Question/prompt
    pub question: String,
    /// Expected answer (for scoring)
    pub expected: Option<String>,
    /// Additional context
    pub context: Option<String>,
    /// Sample metadata
    pub metadata: serde_json::Value,
}

/// Evaluation result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EvalResult {
    /// Task identifier
    pub task_id: Uuid,
    /// Sample identifier
    pub sample_id: String,
    /// Model response
    pub response: ModelResponse,
    /// Score (if applicable)
    pub score: Option<f64>,
    /// Whether the response is correct (binary)
    pub correct: Option<bool>,
    /// Error information
    pub error: Option<String>,
    /// Execution time (milliseconds)
    pub execution_time_ms: u64,
    /// Additional metadata
    pub metadata: serde_json::Value,
}

/// Model response
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ModelResponse {
    /// Response content
    pub content: String,
    /// Finish reason
    pub finish_reason: Option<String>,
    /// Token usage information
    pub usage: Option<TokenUsage>,
    /// Response metadata
    pub metadata: serde_json::Value,
}

/// Token usage information
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct TokenUsage {
    /// Prompt tokens
    pub prompt_tokens: u32,
    /// Completion tokens
    pub completion_tokens: u32,
    /// Total tokens
    pub total_tokens: u32,
}

/// Main evaluation engine
pub struct Engine {
    config: EngineConfig,
    executor: Arc<Executor>,
    cache: Option<Arc<CacheManager>>,
    scorer: Arc<Scorer>,
}

impl Engine {
    /// Create a new engine with the given configuration
    pub fn new(config: EngineConfig) -> Result<Self> {
        info!("Initializing evaluation engine with config: {:?}", config);
        
        // Create executor
        let executor = Arc::new(Executor::new(config.max_workers, config.timeout_seconds)?);
        
        // Create cache manager if enabled
        let cache = if config.enable_cache {
            Some(Arc::new(CacheManager::new(
                config.cache_dir.as_deref().unwrap_or("./cache")
            )?))
        } else {
            None
        };
        
        // Create scorer
        let scorer = Arc::new(Scorer::new()?);
        
        Ok(Self {
            config,
            executor,
            cache,
            scorer,
        })
    }
    
    /// Run a single evaluation task
    pub async fn evaluate_task(&self, task: EvalTask) -> Result<EvalResult> {
        let start_time = std::time::Instant::now();
        
        // Check cache first
        if let Some(cache) = &self.cache {
            let cache_key = self.generate_cache_key(&task);
            if let Some(cached_result) = cache.get(&cache_key).await? {
                info!("Cache hit for task {}", task.id);
                return Ok(cached_result);
            }
        }
        
        // Execute the task with retries
        let mut last_error = None;
        for attempt in 0..=self.config.retry_attempts {
            match self.execute_task_internal(&task).await {
                Ok(mut result) => {
                    result.execution_time_ms = start_time.elapsed().as_millis() as u64;
                    
                    // Cache the result
                    if let Some(cache) = &self.cache {
                        let cache_key = self.generate_cache_key(&task);
                        cache.set(&cache_key, &result).await?;
                    }
                    
                    return Ok(result);
                }
                Err(e) => {
                    warn!("Attempt {} failed for task {}: {}", attempt + 1, task.id, e);
                    last_error = Some(e);
                }
            }
        }
        
        Err(last_error.unwrap_or_else(|| anyhow::anyhow!("All retry attempts failed")))
    }
    
    /// Run multiple evaluation tasks in parallel
    pub async fn evaluate_tasks(&self, tasks: Vec<EvalTask>) -> Result<Vec<EvalResult>> {
        info!("Evaluating {} tasks with {} workers", tasks.len(), self.config.max_workers);
        
        let semaphore = Arc::new(tokio::sync::Semaphore::new(self.config.max_workers));
        let mut handles = Vec::new();
        
        for task in tasks {
            let engine = self.clone();
            let semaphore = semaphore.clone();
            
            let handle = tokio::spawn(async move {
                let _permit = semaphore.acquire().await.unwrap();
                engine.evaluate_task(task).await
            });
            
            handles.push(handle);
        }
        
        // Collect results
        let mut results = Vec::new();
        for handle in handles {
            match handle.await? {
                Ok(result) => results.push(result),
                Err(e) => {
                    error!("Task failed: {}", e);
                    // Continue with other tasks
                }
            }
        }
        
        info!("Completed {} evaluations", results.len());
        Ok(results)
    }
    
    /// Internal task execution
    async fn execute_task_internal(&self, task: &EvalTask) -> Result<EvalResult> {
        // Prepare messages for the model
        let messages = self.prepare_messages(&task.sample, &task.eval_config)?;
        
        // Generate response
        let response = self.executor.generate_response(
            &task.model,
            &messages,
            &task.model.params,
        ).await?;
        
        // Score the response if expected answer is available
        let (score, correct) = if let Some(expected) = &task.sample.expected {
            let score_result = self.scorer.score_response(
                expected,
                &response.content,
                &task.eval_config,
            ).await?;
            (Some(score_result.score), Some(score_result.correct))
        } else {
            (None, None)
        };
        
        Ok(EvalResult {
            task_id: task.id,
            sample_id: task.sample.id.clone(),
            response,
            score,
            correct,
            error: None,
            execution_time_ms: 0, // Will be set by caller
            metadata: serde_json::json!({}),
        })
    }
    
    /// Generate cache key for a task
    fn generate_cache_key(&self, task: &EvalTask) -> String {
        use std::collections::hash_map::DefaultHasher;
        use std::hash::{Hash, Hasher};
        
        let mut hasher = DefaultHasher::new();
        
        // Hash task components
        task.model.name.hash(&mut hasher);
        task.model.model_id.hash(&mut hasher);
        task.sample.id.hash(&mut hasher);
        task.sample.question.hash(&mut hasher);
        
        // Include relevant parameters in hash
        task.model.params.max_tokens.hash(&mut hasher);
        task.model.params.temperature.to_bits().hash(&mut hasher);
        
        format!("task_{:x}", hasher.finish())
    }
    
    /// Prepare messages for the model
    fn prepare_messages(&self, sample: &EvalSample, eval_config: &serde_json::Value) -> Result<Vec<serde_json::Value>> {
        let mut messages = Vec::new();
        
        // Add system message if specified in eval config
        if let Some(system_msg) = eval_config.get("system_message") {
            messages.push(serde_json::json!({
                "role": "system",
                "content": system_msg
            }));
        }
        
        // Build user message
        let mut content = sample.question.clone();
        
        // Add context if available
        if let Some(context) = &sample.context {
            content = format!("Context: {}\n\nQuestion: {}", context, content);
        }
        
        messages.push(serde_json::json!({
            "role": "user",
            "content": content
        }));
        
        Ok(messages)
    }
}

impl Clone for Engine {
    fn clone(&self) -> Self {
        Self {
            config: self.config.clone(),
            executor: Arc::clone(&self.executor),
            cache: self.cache.clone(),
            scorer: Arc::clone(&self.scorer),
        }
    }
}
