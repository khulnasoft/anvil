//! Sandbox environment for safe code execution

use std::process::Stdio;
use std::time::Duration;
use serde::{Deserialize, Serialize};
use anyhow::{Result, anyhow};
use tokio::process::Command;
use tracing::{info, warn, error};

/// Sandbox configuration
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SandboxConfig {
    /// Maximum execution time in seconds
    pub timeout_seconds: u64,
    /// Maximum memory usage in MB
    pub max_memory_mb: u64,
    /// Whether to allow network access
    pub allow_network: bool,
    /// Working directory for execution
    pub working_dir: Option<String>,
    /// Environment variables to set
    pub env_vars: std::collections::HashMap<String, String>,
}

impl Default for SandboxConfig {
    fn default() -> Self {
        Self {
            timeout_seconds: 30,
            max_memory_mb: 512,
            allow_network: false,
            working_dir: None,
            env_vars: std::collections::HashMap::new(),
        }
    }
}

/// Execution result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ExecutionResult {
    /// Exit code
    pub exit_code: i32,
    /// Standard output
    pub stdout: String,
    /// Standard error
    pub stderr: String,
    /// Execution time in milliseconds
    pub execution_time_ms: u64,
    /// Whether execution timed out
    pub timed_out: bool,
    /// Memory usage in MB (if available)
    pub memory_usage_mb: Option<u64>,
}

/// Sandbox for safe code execution
pub struct Sandbox {
    config: SandboxConfig,
}

impl Sandbox {
    /// Create a new sandbox
    pub fn new(config: SandboxConfig) -> Self {
        info!("Creating sandbox with config: {:?}", config);
        Self { config }
    }
    
    /// Execute code in the sandbox
    pub async fn execute_code(
        &self,
        code: &str,
        language: &str,
    ) -> Result<ExecutionResult> {
        info!("Executing {} code in sandbox", language);
        
        let start_time = std::time::Instant::now();
        
        // Prepare execution based on language
        let execution_cmd = self.prepare_execution_command(code, language)?;
        
        // Execute with timeout
        let result = tokio::time::timeout(
            Duration::from_secs(self.config.timeout_seconds),
            self.run_command(execution_cmd),
        )
        .await;
        
        let execution_time_ms = start_time.elapsed().as_millis() as u64;
        
        match result {
            Ok(Ok(mut exec_result)) => {
                exec_result.execution_time_ms = execution_time_ms;
                exec_result.timed_out = false;
                Ok(exec_result)
            }
            Ok(Err(e)) => Err(e),
            Err(_) => {
                // Timeout occurred
                warn!("Code execution timed out after {}s", self.config.timeout_seconds);
                Ok(ExecutionResult {
                    exit_code: -1,
                    stdout: String::new(),
                    stderr: format!("Execution timed out after {} seconds", self.config.timeout_seconds),
                    execution_time_ms,
                    timed_out: true,
                    memory_usage_mb: None,
                })
            }
        }
    }
    
    /// Prepare execution command based on language
    fn prepare_execution_command(&self, code: &str, language: &str) -> Result<Vec<String>> {
        match language.to_lowercase().as_str() {
            "python" => self.prepare_python_execution(code),
            "javascript" | "js" => self.prepare_javascript_execution(code),
            "bash" | "sh" => self.prepare_bash_execution(code),
            _ => Err(anyhow!("Unsupported language: {}", language)),
        }
    }
    
    /// Prepare Python execution
    fn prepare_python_execution(&self, code: &str) -> Result<Vec<String>> {
        // Create a temporary Python script
        let temp_file = format!("/tmp/forge_eval_{}.py", uuid::Uuid::new_v4());
        
        // Write code to temporary file
        tokio::fs::write(&temp_file, code).await?;
        
        Ok(vec![
            "python3".to_string(),
            "-c".to_string(),
            format!(
                r#"
import sys
import traceback
import time
import signal
import os

# Set up signal handler for timeout
def timeout_handler(signum, frame):
    raise TimeoutError("Execution timed out")

signal.signal(signal.SIGALRM, timeout_handler)
signal.alarm({})

try:
    # Execute the code
    exec(open("{}").read())
except Exception as e:
    print(f"Error: {{e}}", file=sys.stderr)
    traceback.print_exc()
    sys.exit(1)
finally:
    signal.alarm(0)  # Cancel the alarm
"#,
                self.config.timeout_seconds,
                temp_file
            ),
        ])
    }
    
    /// Prepare JavaScript execution
    fn prepare_javascript_execution(&self, code: &str) -> Result<Vec<String>> {
        Ok(vec![
            "node".to_string(),
            "-e".to_string(),
            format!(
                r#"
const timeout = {} * 1000;
const startTime = Date.now();

const timeoutId = setTimeout(() => {{
    console.error('Execution timed out');
    process.exit(1);
}}, timeout);

try {{
    {}
    clearTimeout(timeoutId);
}} catch (error) {{
    console.error('Error:', error.message);
    process.exit(1);
}}
"#,
                self.config.timeout_seconds,
                code
            ),
        ])
    }
    
    /// Prepare bash execution
    fn prepare_bash_execution(&self, code: &str) -> Result<Vec<String>> {
        Ok(vec![
            "bash".to_string(),
            "-c".to_string(),
            code.to_string(),
        ])
    }
    
    /// Run the prepared command
    async fn run_command(&self, mut cmd: Vec<String>) -> Result<ExecutionResult> {
        // Apply macOS sandbox if applicable
        #[cfg(target_os = "macos")]
        {
            if !self.config.allow_network {
                let mut sandboxed_cmd = vec![
                    "sandbox-exec".to_string(),
                    "-p".to_string(),
                    "(version 1) (deny default) (allow process*) (allow file-read*) (allow file-write* (subpath \"/tmp\")) (deny network*)".to_string(),
                ];
                sandboxed_cmd.extend(cmd);
                cmd = sandboxed_cmd;
            }
        }

        // Apply Linux sandbox if applicable
        #[cfg(target_os = "linux")]
        {
            if !self.config.allow_network {
                // Using bubblewrap (bwrap) for Linux sandboxing
                // It provides namespace isolation similar to seatbelt on macOS
                let mut sandboxed_cmd = vec![
                    "bwrap".to_string(),
                    "--unshare-net".to_string(),             // Isolate network
                    "--unshare-pid".to_string(),             // Isolate PIDs
                    "--die-with-parent".to_string(),         // Kill sandbox if parent dies
                    "--ro-bind".to_string(), "/usr".to_string(), "/usr".to_string(), // Read-only system libs
                    "--ro-bind".to_string(), "/bin".to_string(), "/bin".to_string(),
                    "--ro-bind".to_string(), "/lib".to_string(), "/lib".to_string(),
                    #[cfg(target_pointer_width = "64")]
                    "--ro-bind".to_string(), "/lib64".to_string(), "/lib64".to_string(),
                    "--proc".to_string(), "/proc".to_string(),
                    "--dev".to_string(), "/dev".to_string(),
                    "--tmpfs".to_string(), "/tmp".to_string(), // Writable tmpfs
                    "--bind".to_string(), "/tmp".to_string(), "/tmp".to_string(),
                ];
                
                // Add working directory if specified
                if let Some(wd) = &self.config.working_dir {
                     sandboxed_cmd.push("--bind".to_string());
                     sandboxed_cmd.push(wd.clone());
                     sandboxed_cmd.push(wd.clone());
                }

                sandboxed_cmd.push("--".to_string());
                sandboxed_cmd.extend(cmd);
                cmd = sandboxed_cmd;
            }
        }

        let mut command = Command::new(&cmd[0]);
        if cmd.len() > 1 {
            command.args(&cmd[1..]);
        }
        
        // Set working directory if specified
        if let Some(working_dir) = &self.config.working_dir {
            command.current_dir(working_dir);
        }
        
        // Set environment variables
        for (key, value) in &self.config.env_vars {
            command.env(key, value);
        }
        
        // Configure I/O
        command
            .stdin(Stdio::null())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped());
        
        // Execute command
        let output = command.output().await?;
        
        Ok(ExecutionResult {
            exit_code: output.status.code().unwrap_or(-1),
            stdout: String::from_utf8_lossy(&output.stdout).to_string(),
            stderr: String::from_utf8_lossy(&output.stderr).to_string(),
            execution_time_ms: 0, // Will be set by caller
            timed_out: false,
            memory_usage_mb: None,
        })
    }
    
    /// Clean up temporary files
    pub async fn cleanup(&self) -> Result<()> {
        // Clean up temporary files created during execution
        let mut entries = tokio::fs::read_dir("/tmp").await?;
        
        while let Some(entry) = entries.next_entry().await? {
            let file_name = entry.file_name();
            let file_name_str = file_name.to_string_lossy();
            
            if file_name_str.starts_with("forge_eval_") {
                if let Err(e) = tokio::fs::remove_file(entry.path()).await {
                    warn!("Failed to remove temporary file {}: {}", entry.path().display(), e);
                }
            }
        }
        
        Ok(())
    }
}

/// Code execution interface for different languages
pub struct CodeExecutor {
    sandbox: Sandbox,
}

impl CodeExecutor {
    /// Create a new code executor
    pub fn new(config: SandboxConfig) -> Self {
        Self {
            sandbox: Sandbox::new(config),
        }
    }
    
    /// Execute Python code
    pub async fn execute_python(&self, code: &str) -> Result<ExecutionResult> {
        self.sandbox.execute_code(code, "python").await
    }
    
    /// Execute JavaScript code
    pub async fn execute_javascript(&self, code: &str) -> Result<ExecutionResult> {
        self.sandbox.execute_code(code, "javascript").await
    }
    
    /// Execute bash code
    pub async fn execute_bash(&self, code: &str) -> Result<ExecutionResult> {
        self.sandbox.execute_code(code, "bash").await
    }
    
    /// Execute code with automatic language detection
    pub async fn execute(&self, code: &str, language: Option<&str>) -> Result<ExecutionResult> {
        let lang = language.unwrap_or_else(|| self.detect_language(code));
        self.sandbox.execute_code(code, lang).await
    }
    
    /// Detect programming language from code
    fn detect_language(&self, code: &str) -> &str {
        // Simple heuristics for language detection
        if code.contains("def ") || code.contains("import ") || code.contains("print(") {
            "python"
        } else if code.contains("function ") || code.contains("const ") || code.contains("let ") {
            "javascript"
        } else if code.contains("#!/bin/bash") || code.contains("echo ") || code.contains("ls ") {
            "bash"
        } else {
            "python" // Default to Python
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    
    #[tokio::test]
    async fn test_python_execution() {
        let config = SandboxConfig::default();
        let executor = CodeExecutor::new(config);
        
        let result = executor.execute_python("print('Hello, World!')").await.unwrap();
        
        assert_eq!(result.exit_code, 0);
        assert!(result.stdout.contains("Hello, World!"));
    }
    
    #[tokio::test]
    async fn test_javascript_execution() {
        let config = SandboxConfig::default();
        let executor = CodeExecutor::new(config);
        
        let result = executor.execute_javascript("console.log('Hello, World!')").await.unwrap();
        
        assert_eq!(result.exit_code, 0);
        assert!(result.stdout.contains("Hello, World!"));
    }
}
