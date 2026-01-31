//! Foreign Function Interface for Python bindings

#[cfg(feature = "python")]
use pyo3::prelude::*;
#[cfg(feature = "python")]
use pyo3::types::PyDict;
#[cfg(feature = "python")]
use std::collections::HashMap;

#[cfg(feature = "python")]
use crate::engine::{Engine, EngineConfig, EvalTask, ModelConfig, GenerationParams, EvalSample};
#[cfg(feature = "python")]
use crate::cache::CacheManager;

#[cfg(feature = "python")]
/// Python wrapper for the Rust engine
#[pyclass(name = "RustEngine")]
pub struct RustEngine {
    inner: Engine,
}

#[cfg(feature = "python")]
#[pymethods]
impl RustEngine {
    #[new]
    fn new(config_dict: &PyDict) -> PyResult<Self> {
        // Convert Python dict to EngineConfig
        let config = convert_pydict_to_engine_config(config_dict)?;
        
        // Create engine
        let engine = Engine::new(config)
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
        
        Ok(Self { inner: engine })
    }
    
    fn evaluate_task(&self, task_dict: &PyDict) -> PyResult<PyObject> {
        let task = conversions::python_to_eval_task(task_dict)?;
        
        // Create a runtime to run the async evaluation
        let rt = tokio::runtime::Runtime::new()
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
            
        let result = rt.block_on(self.inner.evaluate_task(task))
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
        
        Python::with_gil(|py| {
            conversions::eval_result_to_python(py, result)
        })
    }
    
    fn evaluate_tasks(&self, tasks_list: &PyAny) -> PyResult<PyObject> {
        use pyo3::types::PyList;
        let pylist = tasks_list.downcast::<PyList>()?;
        let mut tasks = Vec::new();
        for item in pylist {
            let task_dict = item.downcast::<PyDict>()?;
            tasks.push(conversions::python_to_eval_task(task_dict)?);
        }
        
        let rt = tokio::runtime::Runtime::new()
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
            
        let results = rt.block_on(self.inner.evaluate_tasks(tasks))
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
        
        Python::with_gil(|py| {
            let py_results = PyList::empty(py);
            for res in results {
                py_results.append(conversions::eval_result_to_python(py, res)?)?;
            }
            Ok(py_results.to_object(py))
        })
    }
}

#[cfg(feature = "python")]
/// Python wrapper for the executor
#[pyclass(name = "RustExecutor")]
pub struct RustExecutor {
    inner: crate::executor::Executor,
}

#[cfg(feature = "python")]
#[pymethods]
impl RustExecutor {
    #[new]
    fn new(max_workers: usize, timeout_seconds: u64) -> PyResult<Self> {
        let executor = crate::executor::Executor::new(max_workers, timeout_seconds)
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
        Ok(Self { inner: executor })
    }
    
    fn generate_response(&self, model_dict: &PyDict, messages: &PyAny, params_dict: &PyDict) -> PyResult<PyObject> {
        let model = conversions::python_to_model_config(model_dict)?;
        let params = conversions::python_to_generation_params(params_dict)?;
        
        use pyo3::types::PyList;
        let pylist = messages.downcast::<PyList>()?;
        let mut rust_messages = Vec::new();
        for item in pylist {
            rust_messages.push(conversions::python_to_json(item)?);
        }

        let rt = tokio::runtime::Runtime::new()
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
            
        let response = rt.block_on(self.inner.generate_response(&model, &rust_messages, &params))
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
        
        Python::with_gil(|py| {
            conversions::model_response_to_python(py, response)
        })
    }
}

#[cfg(feature = "python")]
/// Python wrapper for the cache
#[pyclass(name = "RustCache")]
pub struct RustCache {
    inner: crate::cache::CacheManager,
}

#[cfg(feature = "python")]
#[pymethods]
impl RustCache {
    #[new]
    fn new(cache_dir: Option<String>) -> PyResult<Self> {
        let cache_dir = cache_dir.unwrap_or_else(|| "./cache".to_string());
        let cache = crate::cache::CacheManager::new(cache_dir)
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
        
        Ok(Self { inner: cache })
    }
    
    fn get(&self, key: &str) -> PyResult<PyObject> {
        let rt = tokio::runtime::Runtime::new()
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
            
        let result = rt.block_on(self.inner.get::<serde_json::Value>(key))
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
            
        Python::with_gil(|py| {
            match result {
                Some(val) => conversions::json_to_python(py, &val),
                None => Ok(py.None()),
            }
        })
    }
    
    fn set(&self, key: &str, value: &PyAny) -> PyResult<()> {
        let val = conversions::python_to_json(value)?;
        let rt = tokio::runtime::Runtime::new()
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
            
        rt.block_on(self.inner.set(key, &val))
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
        Ok(())
    }
    
    fn delete(&self, key: &str) -> PyResult<()> {
        let rt = tokio::runtime::Runtime::new()
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
        rt.block_on(self.inner.delete(key))
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
        Ok(())
    }
    
    fn clear(&self) -> PyResult<()> {
        let rt = tokio::runtime::Runtime::new()
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
        rt.block_on(self.inner.clear())
            .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
        Ok(())
    }
}

#[cfg(feature = "python")]
/// Convert Python dict to EngineConfig
fn convert_pydict_to_engine_config(dict: &PyDict) -> PyResult<EngineConfig> {
    let max_workers = dict
        .get_item("max_workers")
        .and_then(|v| v.extract())
        .unwrap_or(4);
    
    let timeout_seconds = dict
        .get_item("timeout_seconds")
        .and_then(|v| v.extract())
        .unwrap_or(300);
    
    let enable_cache = dict
        .get_item("enable_cache")
        .and_then(|v| v.extract())
        .unwrap_or(true);
    
    let cache_dir = dict
        .get_item("cache_dir")
        .and_then(|v| v.extract())
        .unwrap_or(None);
    
    let retry_attempts = dict
        .get_item("retry_attempts")
        .and_then(|v| v.extract())
        .unwrap_or(3);
    
    Ok(EngineConfig {
        max_workers,
        timeout_seconds,
        enable_cache,
        cache_dir,
        retry_attempts,
    })
}

#[cfg(feature = "python")]
/// Standalone functions for Python
#[pyfunction]
pub fn run_evaluation(config_dict: &PyDict, tasks_list: &PyAny) -> PyResult<PyObject> {
    let engine = RustEngine::new(config_dict)?;
    engine.evaluate_tasks(tasks_list)
}

#[cfg(feature = "python")]
#[pyfunction]
pub fn parallel_execute(tasks_list: &PyAny, max_workers: usize) -> PyResult<PyObject> {
    let mut config = EngineConfig::default();
    config.max_workers = max_workers;
    let engine = Engine::new(config)
        .map_err(|e| pyo3::exceptions::PyRuntimeError::new_err(e.to_string()))?;
    let rust_engine = RustEngine { inner: engine };
    rust_engine.evaluate_tasks(tasks_list)
}

#[cfg(feature = "python")]
#[pyfunction]
pub async fn cache_get(cache_dir: &str, key: &str) -> PyResult<PyObject> {
    Python::with_gil(|py| {
        let result = py.None();
        Ok(result)
    })
}

#[cfg(feature = "python")]
#[pyfunction]
pub async fn cache_set(cache_dir: &str, key: &str, value: &PyAny) -> PyResult<()> {
    Ok(())
}

#[cfg(feature = "python")]
/// Utility functions for converting between Python and Rust types
mod conversions {
    use super::*;
    use pyo3::types::PyDict;
    
    pub fn python_to_eval_task(dict: &PyDict) -> PyResult<EvalTask> {
        let id_str = dict.get_item("id")
            .and_then(|v| v.extract::<String>().ok())
            .unwrap_or_else(|| uuid::Uuid::new_v4().to_string());
        let id = uuid::Uuid::parse_str(&id_str)
            .map_err(|e| pyo3::exceptions::PyValueError::new_err(e.to_string()))?;
            
        let model_dict = dict.get_item("model")
            .ok_or_else(|| pyo3::exceptions::PyKeyError::new_err("model"))?
            .downcast::<PyDict>()?;
            
        let sample_dict = dict.get_item("sample")
            .ok_or_else(|| pyo3::exceptions::PyKeyError::new_err("sample"))?
            .downcast::<PyDict>()?;
            
        let eval_config = python_to_json(
            dict.get_item("eval_config").unwrap_or_else(|| Python::with_gil(|py| py.None().into_ref(py)))
        )?;

        Ok(EvalTask {
            id,
            model: python_to_model_config(model_dict)?,
            sample: python_to_eval_sample(sample_dict)?,
            eval_config,
        })
    }

    fn python_to_model_config(dict: &PyDict) -> PyResult<ModelConfig> {
        let name = dict.get_item("name").ok_or_else(|| pyo3::exceptions::PyKeyError::new_err("name"))?.extract()?;
        let provider = dict.get_item("provider").ok_or_else(|| pyo3::exceptions::PyKeyError::new_err("provider"))?.extract()?;
        let model_id = dict.get_item("model_id").ok_or_else(|| pyo3::exceptions::PyKeyError::new_err("model_id"))?.extract()?;
        
        let api_config = if let Some(val) = dict.get_item("api_config") {
            Some(python_to_json(val)?)
        } else {
            None
        };

        let params_dict = dict.get_item("params").map(|v| v.downcast::<PyDict>()).transpose()?;
        let params = if let Some(d) = params_dict {
            python_to_generation_params(d)?
        } else {
            GenerationParams::default()
        };

        Ok(ModelConfig {
            name,
            provider,
            model_id,
            api_config,
            params,
        })
    }

    fn python_to_generation_params(dict: &PyDict) -> PyResult<GenerationParams> {
        let max_tokens = dict.get_item("max_tokens").and_then(|v| v.extract().ok()).unwrap_or(2048);
        let temperature = dict.get_item("temperature").and_then(|v| v.extract().ok()).unwrap_or(0.0);
        let top_p = dict.get_item("top_p").and_then(|v| v.extract().ok()).unwrap_or(1.0);
        let extra = if let Some(val) = dict.get_item("extra") {
            python_to_json(val)?
        } else {
            serde_json::Value::Object(Default::default())
        };

        Ok(GenerationParams {
            max_tokens,
            temperature,
            top_p,
            extra,
        })
    }

    fn python_to_eval_sample(dict: &PyDict) -> PyResult<EvalSample> {
        let id = dict.get_item("id").ok_or_else(|| pyo3::exceptions::PyKeyError::new_err("id"))?.extract()?;
        let question = dict.get_item("question").ok_or_else(|| pyo3::exceptions::PyKeyError::new_err("question"))?.extract()?;
        let expected = dict.get_item("expected").and_then(|v| v.extract().ok());
        let context = dict.get_item("context").and_then(|v| v.extract().ok());
        let metadata = if let Some(val) = dict.get_item("metadata") {
            python_to_json(val)?
        } else {
            serde_json::Value::Null
        };

        Ok(EvalSample {
            id,
            question,
            expected,
            context,
            metadata,
        })
    }

    pub fn eval_result_to_python(py: Python, res: crate::engine::EvalResult) -> PyResult<PyObject> {
        let dict = PyDict::new(py);
        dict.set_item("task_id", res.task_id.to_string())?;
        dict.set_item("sample_id", res.sample_id)?;
        dict.set_item("response", model_response_to_python(py, res.response)?)?;
        dict.set_item("score", res.score)?;
        dict.set_item("correct", res.correct)?;
        dict.set_item("error", res.error)?;
        dict.set_item("execution_time_ms", res.execution_time_ms)?;
        dict.set_item("metadata", json_to_python(py, &res.metadata)?)?;
        Ok(dict.to_object(py))
    }

    fn model_response_to_python(py: Python, resp: crate::engine::ModelResponse) -> PyResult<PyObject> {
        let dict = PyDict::new(py);
        dict.set_item("content", resp.content)?;
        dict.set_item("finish_reason", resp.finish_reason)?;
        if let Some(usage) = resp.usage {
            let usage_dict = PyDict::new(py);
            usage_dict.set_item("prompt_tokens", usage.prompt_tokens)?;
            usage_dict.set_item("completion_tokens", usage.completion_tokens)?;
            usage_dict.set_item("total_tokens", usage.total_tokens)?;
            dict.set_item("usage", usage_dict)?;
        }
        dict.set_item("metadata", json_to_python(py, &resp.metadata)?)?;
        Ok(dict.to_object(py))
    }

    pub fn pydict_to_hashmap(dict: &PyDict) -> PyResult<HashMap<String, serde_json::Value>> {
        let mut map = HashMap::new();
        
        for item in dict.items() {
            let (key, value) = item.extract::<(String, &PyAny)>()?;
            let json_value = python_to_json(value)?;
            map.insert(key, json_value);
        }
        
        Ok(map)
    }
    
    pub fn python_to_json(value: &PyAny) -> PyResult<serde_json::Value> {
        use pyo3::types::{PyList, PyDict, PyBool, PyFloat, PyInt, PyString};
        
        if value.is_none() {
            Ok(serde_json::Value::Null)
        } else if let Ok(b) = value.downcast::<PyBool>() {
            Ok(serde_json::Value::Bool(b.is_true()))
        } else if let Ok(s) = value.downcast::<PyString>() {
            Ok(serde_json::Value::String(s.to_string()))
        } else if let Ok(i) = value.downcast::<PyInt>() {
            Ok(serde_json::Value::Number(serde_json::Number::from(i.extract::<i64>()?)))
        } else if let Ok(f) = value.downcast::<PyFloat>() {
            let val = f.value();
            if let Some(n) = serde_json::Number::from_f64(val) {
                Ok(serde_json::Value::Number(n))
            } else {
                Ok(serde_json::Value::Null)
            }
        } else if let Ok(list) = value.downcast::<PyList>() {
            let mut vec = Vec::new();
            for item in list {
                vec.push(python_to_json(item)?);
            }
            Ok(serde_json::Value::Array(vec))
        } else if let Ok(dict) = value.downcast::<PyDict>() {
            let mut map = serde_json::Map::new();
            for (key, val) in dict {
                let key_str = key.extract::<String>()?;
                map.insert(key_str, python_to_json(val)?);
            }
            Ok(serde_json::Value::Object(map))
        } else {
            Ok(serde_json::Value::String(format!("{:?}", value)))
        }
    }
    
    pub fn json_to_python(py: Python, json_value: &serde_json::Value) -> PyResult<PyObject> {
        match json_value {
            serde_json::Value::String(s) => Ok(s.to_object(py)),
            serde_json::Value::Number(n) => {
                if let Some(i) = n.as_i64() {
                    Ok(i.to_object(py))
                } else if let Some(f) = n.as_f64() {
                    Ok(f.to_object(py))
                } else {
                    Ok(n.to_string().to_object(py))
                }
            }
            serde_json::Value::Bool(b) => Ok(b.to_object(py)),
            serde_json::Value::Null => Ok(py.None()),
            serde_json::Value::Array(arr) => {
                let list = PyList::empty(py);
                for item in arr {
                    list.append(json_to_python(py, item)?)?;
                }
                Ok(list.to_object(py))
            }
            serde_json::Value::Object(obj) => {
                let dict = PyDict::new(py);
                for (key, value) in obj {
                    dict.set_item(key, json_to_python(py, value)?)?;
                }
                Ok(dict.to_object(py))
            }
        }
    }
}

#[cfg(not(feature = "python"))]
pub struct RustEngine;

#[cfg(not(feature = "python"))]
pub struct RustExecutor;

#[cfg(not(feature = "python"))]
pub struct RustCache;
