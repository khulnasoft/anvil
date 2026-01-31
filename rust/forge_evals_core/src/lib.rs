//! Forge Evals Core - Rust implementation of the evaluation engine
//! 
//! This crate provides the high-performance core functionality for the Forge Evals
//! framework, including parallel execution, caching, and performance optimizations.

pub mod engine;
pub mod executor;
pub mod sandbox;
pub mod scoring;
pub mod cache;
pub mod ffi;

#[cfg(feature = "python")]
use pyo3::prelude::*;

/// Main library entry point
pub fn version() -> &'static str {
    env!("CARGO_PKG_VERSION")
}

/// Initialize the core engine
pub fn init() -> Result<(), Box<dyn std::error::Error>> {
    // Initialize logging
    tracing_subscriber::fmt::init();
    
    tracing::info!("Forge Evals Core v{} initialized", version());
    
    Ok(())
}

#[cfg(feature = "python")]
#[pymodule]
fn _forge_evals_core(_py: Python, m: &PyModule) -> PyResult<()> {
    // Register the module
    m.add("__version__", version())?;
    
    // Register engine functions
    m.add_function(wrap_pyfunction!(ffi::run_evaluation, m)?)?;
    m.add_function(wrap_pyfunction!(ffi::parallel_execute, m)?)?;
    m.add_function(wrap_pyfunction!(ffi::cache_get, m)?)?;
    m.add_function(wrap_pyfunction!(ffi::cache_set, m)?)?;
    
    // Register classes
    m.add_class::<ffi::RustEngine>()?;
    m.add_class::<ffi::RustExecutor>()?;
    m.add_class::<ffi::RustCache>()?;
    
    Ok(())
}
