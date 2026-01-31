#!/bin/bash

# Build script for Forge Evals

set -e

echo "🔨 Building Forge Evals..."

# Check if we're in the right directory
if [ ! -f "pyproject.toml" ]; then
    echo "❌ Error: pyproject.toml not found. Please run from the root directory."
    exit 1
fi

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install -e ".[dev]"

# Build Rust components
echo "🦀 Building Rust components..."
cd rust/forge_evals_core
cargo build --release
cd ../..

# Install the package in development mode
echo "🔧 Installing package..."
maturin develop

echo "✅ Build completed successfully!"
echo ""
echo "To verify the installation:"
echo "  forge --help"
echo "  forge list-components"
