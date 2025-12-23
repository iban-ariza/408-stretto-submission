#!/bin/bash
# Clean Lambda deployment artifacts
# Run this after deployment to save disk space

set -e

echo "🧹 Cleaning Lambda deployment artifacts..."

if [ -d "aws-lambda" ]; then
    # Get size before cleanup
    SIZE_BEFORE=$(du -sh aws-lambda/ | cut -f1)
    echo "Current size: $SIZE_BEFORE"
    
    # Remove the directory
    rm -rf aws-lambda/
    echo "✅ Removed aws-lambda/ directory"
    echo "💾 Freed up $SIZE_BEFORE of disk space"
else
    echo "ℹ️  aws-lambda/ directory not found (already clean)"
fi

echo ""
echo "Note: The directory will be recreated on next 'make aws-build' or 'make aws-deploy'"

