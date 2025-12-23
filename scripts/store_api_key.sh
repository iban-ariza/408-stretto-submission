#!/bin/bash
# Script to store Anthropic API key in AWS Secrets Manager
# Run this before deploying the CDK stacks

set -e

# Load .env file if it exists and ANTHROPIC_API_KEY is not already set
if [ -z "$ANTHROPIC_API_KEY" ] && [ -f .env ]; then
    echo "Loading ANTHROPIC_API_KEY from .env file..."
    export $(grep -v '^#' .env | grep ANTHROPIC_API_KEY | xargs)
fi

# Check if ANTHROPIC_API_KEY is set
if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "Error: ANTHROPIC_API_KEY environment variable is not set"
    echo "Please either:"
    echo "  1. Add ANTHROPIC_API_KEY to your .env file, or"
    echo "  2. Export it: export ANTHROPIC_API_KEY=your-key-here"
    exit 1
fi

echo "Storing Anthropic API key in AWS Secrets Manager..."

# Try to create the secret
aws secretsmanager create-secret \
    --name stretto-assessment/anthropic-api-key \
    --secret-string "$ANTHROPIC_API_KEY" \
    --region us-east-1 \
    --description "Anthropic API key for Stretto Assessment agent" \
    2>&1 || {
    # If secret already exists, update it
    echo "Secret already exists, updating..."
    aws secretsmanager update-secret \
        --secret-id stretto-assessment/anthropic-api-key \
        --secret-string "$ANTHROPIC_API_KEY" \
        --region us-east-1
}

echo "✅ Anthropic API key stored successfully in Secrets Manager"
echo "Secret ARN: arn:aws:secretsmanager:us-east-1:590183817076:secret:stretto-assessment/anthropic-api-key"

