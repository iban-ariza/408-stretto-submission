#!/bin/bash
# Build Lambda deployment package using Docker
# This ensures Linux-compatible binaries

set -e

echo "Building Lambda deployment package with Docker..."

# Clean previous build
rm -rf aws-lambda
mkdir -p aws-lambda

# Copy all source files
echo "Copying source files..."
cp -r src/* aws-lambda/

# Fix imports: replace "from src." with "from " in all Python files
echo "Fixing imports for Lambda deployment..."
find aws-lambda -name "*.py" -type f -exec sed -i '' 's/from src\./from /g' {} \;

# Install dependencies using Docker (Lambda Python 3.12 environment for x86_64)
echo "Installing Python dependencies using Docker (Lambda Python 3.12 x86_64)..."
if [ -f cdk/lambda-requirements.txt ]; then
    docker run --rm \
        --platform linux/amd64 \
        --entrypoint /bin/bash \
        -v "$(pwd)/cdk/lambda-requirements.txt:/tmp/requirements.txt" \
        -v "$(pwd)/aws-lambda:/var/task" \
        public.ecr.aws/lambda/python:3.12 \
        -c "pip install -r /tmp/requirements.txt -t /var/task/ --upgrade"
    
    echo "✅ Dependencies installed with Docker (x86_64)"
else
    echo "⚠️  Warning: cdk/lambda-requirements.txt not found, skipping dependency installation"
fi

# Clean up unnecessary files to reduce package size
echo "Cleaning up unnecessary files..."
find aws-lambda -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find aws-lambda -type d -name "*.dist-info" -exec rm -rf {} + 2>/dev/null || true
find aws-lambda -type d -name "tests" -exec rm -rf {} + 2>/dev/null || true
find aws-lambda -type f -name "*.pyc" -delete 2>/dev/null || true

echo "✅ Lambda deployment package built in aws-lambda/"
echo ""
echo "Package size:"
du -sh aws-lambda/

