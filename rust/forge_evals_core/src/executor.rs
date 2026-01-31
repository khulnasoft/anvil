//! Model executor for handling different model providers

use std::time::Duration;
use serde::{Deserialize, Serialize};
use anyhow::{Result, anyhow};
use tracing::{info, warn, error};
use async_trait::async_trait;

use crate::engine::{ModelConfig, GenerationParams, ModelResponse, TokenUsage};

/// Executor for handling model inference
pub struct Executor {
    max_workers: usize,
    timeout: Duration,
    clients: dashmap::DashMap<String, Box<dyn ModelClient>>,
}

impl Executor {
    /// Create a new executor
    pub fn new(max_workers: usize, timeout_seconds: u64) -> Result<Self> {
        info!("Creating executor with {} workers and {}s timeout", max_workers, timeout_seconds);
        
        Ok(Self {
            max_workers,
            timeout: Duration::from_secs(timeout_seconds),
            clients: dashmap::DashMap::new(),
        })
    }
    
    /// Generate response from a model
    pub async fn generate_response(
        &self,
        model: &ModelConfig,
        messages: &[serde_json::Value],
        params: &GenerationParams,
    ) -> Result<ModelResponse> {
        // Get or create client for this model
        let client = self.get_or_create_client(model).await?;
        
        // Generate response with timeout
        tokio::time::timeout(self.timeout, client.generate(messages, params))
            .await
            .map_err(|_| anyhow!("Model inference timed out after {:?}", self.timeout))?
    }
    
    /// Get or create a client for the model
    async fn get_or_create_client(&self, model: &ModelConfig) -> Result<Box<dyn ModelClient>> {
        let client_key = format!("{}:{}", model.provider, model.model_id);
        
        // Check if client already exists
        if let Some(client) = self.clients.get(&client_key) {
            return Ok(client.clone());
        }
        
        // Create new client based on provider
        let client: Box<dyn ModelClient> = match model.provider.as_str() {
            "openai" => Box::new(OpenAIClient::new(model).await?),
            "anthropic" => Box::new(AnthropicClient::new(model).await?),
            "local" => Box::new(LocalClient::new(model).await?),
            _ => return Err(anyhow!("Unsupported model provider: {}", model.provider)),
        };
        
        // Store client
        self.clients.insert(client_key, client.clone());
        
        Ok(client)
    }
}

/// Trait for model clients
#[async_trait]
pub trait ModelClient: Send + Sync {
    /// Generate response from the model
    async fn generate(
        &self,
        messages: &[serde_json::Value],
        params: &GenerationParams,
    ) -> Result<ModelResponse>;
    
    /// Clone the client
    fn clone_box(&self) -> Box<dyn ModelClient>;
}

impl Clone for Box<dyn ModelClient> {
    fn clone(&self) -> Box<dyn ModelClient> {
        self.clone_box()
    }
}

/// OpenAI client
pub struct OpenAIClient {
    client: reqwest::Client,
    api_key: String,
    base_url: String,
    model_id: String,
}

impl OpenAIClient {
    async fn new(config: &ModelConfig) -> Result<Self> {
        let api_key = config.api_config
            .as_ref()
            .and_then(|c| c.get("api_key"))
            .and_then(|k| k.as_str())
            .ok_or_else(|| anyhow!("OpenAI API key not provided"))?
            .to_string();
        
        let base_url = config.api_config
            .as_ref()
            .and_then(|c| c.get("base_url"))
            .and_then(|u| u.as_str())
            .unwrap_or("https://api.openai.com/v1")
            .to_string();
        
        Ok(Self {
            client: reqwest::Client::new(),
            api_key,
            base_url,
            model_id: config.model_id.clone(),
        })
    }
}

#[async_trait]
impl ModelClient for OpenAIClient {
    async fn generate(
        &self,
        messages: &[serde_json::Value],
        params: &GenerationParams,
    ) -> Result<ModelResponse> {
        let request_body = serde_json::json!({
            "model": self.model_id,
            "messages": messages,
            "max_tokens": params.max_tokens,
            "temperature": params.temperature,
            "top_p": params.top_p,
        });
        
        let response = self.client
            .post(&format!("{}/chat/completions", self.base_url))
            .bearer_auth(&self.api_key)
            .json(&request_body)
            .send()
            .await?;
        
        if !response.status().is_success() {
            let error_text = response.text().await?;
            return Err(anyhow!("OpenAI API error: {}", error_text));
        }
        
        let response_json: serde_json::Value = response.json().await?;
        
        let choice = response_json
            .get("choices")
            .and_then(|c| c.as_array())
            .and_then(|a| a.first())
            .ok_or_else(|| anyhow!("No choices in response"))?;
        
        let message = choice
            .get("message")
            .ok_or_else(|| anyhow!("No message in choice"))?;
        
        let content = message
            .get("content")
            .and_then(|c| c.as_str())
            .unwrap_or("")
            .to_string();
        
        let finish_reason = choice
            .get("finish_reason")
            .and_then(|r| r.as_str())
            .map(|s| s.to_string());
        
        let usage = response_json.get("usage").map(|u| TokenUsage {
            prompt_tokens: u.get("prompt_tokens").and_then(|t| t.as_u64()).unwrap_or(0) as u32,
            completion_tokens: u.get("completion_tokens").and_then(|t| t.as_u64()).unwrap_or(0) as u32,
            total_tokens: u.get("total_tokens").and_then(|t| t.as_u64()).unwrap_or(0) as u32,
        });
        
        Ok(ModelResponse {
            content,
            finish_reason,
            usage,
            metadata: serde_json::json!({
                "model": response_json.get("model"),
                "created": response_json.get("created"),
            }),
        })
    }
    
    fn clone_box(&self) -> Box<dyn ModelClient> {
        Box::new(Self {
            client: reqwest::Client::new(),
            api_key: self.api_key.clone(),
            base_url: self.base_url.clone(),
            model_id: self.model_id.clone(),
        })
    }
}

/// Anthropic client
pub struct AnthropicClient {
    client: reqwest::Client,
    api_key: String,
    base_url: String,
    model_id: String,
}

impl AnthropicClient {
    async fn new(config: &ModelConfig) -> Result<Self> {
        let api_key = config.api_config
            .as_ref()
            .and_then(|c| c.get("api_key"))
            .and_then(|k| k.as_str())
            .ok_or_else(|| anyhow!("Anthropic API key not provided"))?
            .to_string();
        
        let base_url = config.api_config
            .as_ref()
            .and_then(|c| c.get("base_url"))
            .and_then(|u| u.as_str())
            .unwrap_or("https://api.anthropic.com/v1")
            .to_string();
        
        Ok(Self {
            client: reqwest::Client::new(),
            api_key,
            base_url,
            model_id: config.model_id.clone(),
        })
    }
}

#[async_trait]
impl ModelClient for AnthropicClient {
    async fn generate(
        &self,
        messages: &[serde_json::Value],
        params: &GenerationParams,
    ) -> Result<ModelResponse> {
        // Convert messages to Anthropic format
        let (system_message, user_messages) = self.convert_messages(messages)?;
        
        let request_body = serde_json::json!({
            "model": self.model_id,
            "messages": user_messages,
            "max_tokens": params.max_tokens,
            "temperature": params.temperature,
            "top_p": params.top_p,
        });
        
        if let Some(system) = system_message {
            request_body.as_object_mut()
                .unwrap()
                .insert("system".to_string(), system);
        }
        
        let response = self.client
            .post(&format!("{}/messages", self.base_url))
            .header("x-api-key", &self.api_key)
            .header("anthropic-version", "2023-06-01")
            .header("content-type", "application/json")
            .json(&request_body)
            .send()
            .await?;
        
        if !response.status().is_success() {
            let error_text = response.text().await?;
            return Err(anyhow!("Anthropic API error: {}", error_text));
        }
        
        let response_json: serde_json::Value = response.json().await?;
        
        let content = response_json
            .get("content")
            .and_then(|c| c.as_array())
            .and_then(|a| a.first())
            .and_then(|item| item.get("text"))
            .and_then(|t| t.as_str())
            .unwrap_or("")
            .to_string();
        
        let finish_reason = response_json
            .get("stop_reason")
            .and_then(|r| r.as_str())
            .map(|s| s.to_string());
        
        let usage = response_json.get("usage").map(|u| TokenUsage {
            prompt_tokens: u.get("input_tokens").and_then(|t| t.as_u64()).unwrap_or(0) as u32,
            completion_tokens: u.get("output_tokens").and_then(|t| t.as_u64()).unwrap_or(0) as u32,
            total_tokens: {
                let input = u.get("input_tokens").and_then(|t| t.as_u64()).unwrap_or(0);
                let output = u.get("output_tokens").and_then(|t| t.as_u64()).unwrap_or(0);
                (input + output) as u32
            },
        });
        
        Ok(ModelResponse {
            content,
            finish_reason,
            usage,
            metadata: serde_json::json!({
                "model": response_json.get("model"),
                "id": response_json.get("id"),
            }),
        })
    }
    
    fn clone_box(&self) -> Box<dyn ModelClient> {
        Box::new(Self {
            client: reqwest::Client::new(),
            api_key: self.api_key.clone(),
            base_url: self.base_url.clone(),
            model_id: self.model_id.clone(),
        })
    }
}

impl AnthropicClient {
    fn convert_messages(&self, messages: &[serde_json::Value]) -> Result<(Option<serde_json::Value>, Vec<serde_json::Value>)> {
        let mut system_message = None;
        let mut user_messages = Vec::new();
        
        for message in messages {
            let role = message.get("role").and_then(|r| r.as_str()).unwrap_or("user");
            let content = message.get("content").and_then(|c| c.as_str()).unwrap_or("");
            
            match role {
                "system" => {
                    system_message = Some(serde_json::Value::String(content.to_string()));
                }
                _ => {
                    user_messages.push(serde_json::json!({
                        "role": role,
                        "content": content
                    }));
                }
            }
        }
        
        Ok((system_message, user_messages))
    }
}

/// Local model client
pub struct LocalClient {
    command: String,
    model_name: String,
}

impl LocalClient {
    async fn new(config: &ModelConfig) -> Result<Self> {
        let command = config.api_config
            .as_ref()
            .and_then(|c| c.get("command"))
            .and_then(|cmd| cmd.as_str())
            .unwrap_or("ollama")
            .to_string();
        
        Ok(Self {
            command,
            model_name: config.model_id.clone(),
        })
    }
}

#[async_trait]
impl ModelClient for LocalClient {
    async fn generate(
        &self,
        messages: &[serde_json::Value],
        params: &GenerationParams,
    ) -> Result<ModelResponse> {
        // Build prompt from messages
        let prompt = self.build_prompt(messages)?;
        
        // Prepare command
        let mut cmd = tokio::process::Command::new(&self.command);
        cmd.args(["run", &self.model_name, "--format", "json"]);
        
        if params.max_tokens > 0 {
            cmd.args(["--num-predict", &params.max_tokens.to_string()]);
        }
        
        if params.temperature != 0.0 {
            cmd.args(["--temperature", &params.temperature.to_string()]);
        }
        
        // Execute command
        let output = cmd
            .stdin(std::process::Stdio::piped())
            .stdout(std::process::Stdio::piped())
            .stderr(std::process::Stdio::piped())
            .output()
            .await?;
        
        if !output.status.success() {
            let stderr = String::from_utf8_lossy(&output.stderr);
            return Err(anyhow!("Local model error: {}", stderr));
        }
        
        let stdout = String::from_utf8(output.stdout)?;
        
        // Parse response
        let content = if let Ok(response_json) = serde_json::from_str::<serde_json::Value>(&stdout) {
            response_json
                .get("response")
                .and_then(|r| r.as_str())
                .unwrap_or(&stdout)
                .to_string()
        } else {
            stdout.trim().to_string()
        };
        
        Ok(ModelResponse {
            content,
            finish_reason: Some("stop".to_string()),
            usage: None, // Local models typically don't provide usage stats
            metadata: serde_json::json!({
                "command": format!("{} run {}", self.command, self.model_name),
            }),
        })
    }
    
    fn clone_box(&self) -> Box<dyn ModelClient> {
        Box::new(Self {
            command: self.command.clone(),
            model_name: self.model_name.clone(),
        })
    }
}

impl LocalClient {
    fn build_prompt(&self, messages: &[serde_json::Value]) -> Result<String> {
        let mut prompt_parts = Vec::new();
        
        for message in messages {
            let role = message.get("role").and_then(|r| r.as_str()).unwrap_or("user");
            let content = message.get("content").and_then(|c| c.as_str()).unwrap_or("");
            
            match role {
                "system" => {
                    prompt_parts.push(format!("System: {}", content));
                }
                "user" => {
                    prompt_parts.push(format!("User: {}", content));
                }
                "assistant" => {
                    prompt_parts.push(format!("Assistant: {}", content));
                }
                _ => {
                    prompt_parts.push(content.to_string());
                }
            }
        }
        
        prompt_parts.push("Assistant: ".to_string());
        
        Ok(prompt_parts.join("\n\n"))
    }
}
