#!/bin/bash

# Release script for Forge Evals

set -e

VERSION=${1:-$(python -c "import forge_evals; print(forge_evals.__version__)")}

echo "🚀 Releasing Forge Evals v$VERSION..."

# Check if we're on main branch
CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD)
if [ "$CURRENT_BRANCH" != "main" ]; then
    echo "❌ Error: Must be on main branch to release"
    exit 1
fi

# Check if working directory is clean
if [ -n "$(git status --porcelain)" ]; then
    echo "❌ Error: Working directory is not clean"
    exit 1
fi

# Run tests
echo "🧪 Running tests..."
python -m pytest tests/ -v

# Build the package
echo "🔨 Building package..."
maturin build --release

# Create git tag
echo "🏷️ Creating git tag..."
git tag -a "v$VERSION" -m "Release v$VERSION"
git push origin "v$VERSION"

# Upload to PyPI (if twine is available)
if command -v twine &> /dev/null; then
    echo "📤 Uploading to PyPI..."
    twine upload target/wheels/forge_evals-$VERSION-*.whl
else
    echo "⚠️  twine not found, skipping PyPI upload"
fi

echo "✅ Release v$VERSION completed successfully!"
echo ""
echo "To install the new version:"
echo "  pip install forge-evals==$VERSION"
