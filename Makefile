.PHONY: help setup venv db-up db-down db-init db-reset db-view db-orders db-inventory db-items ui run test smoke-test test-scenarios test-stock test-inventory test-policy test-security test-memory test-list-orders clean aws-store-key aws-synth aws-diff aws-deploy aws-destroy aws-outputs aws-clean-logs aws-clean-failed aws-fix-and-deploy

# Python virtual environment
VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
STREAMLIT := $(VENV)/bin/streamlit
PYTEST := $(VENV)/bin/pytest

# Default target
help:
	@echo "Order Support Agent - Development Commands"
	@echo ""
	@echo "Setup:"
	@echo "  make venv        - Create Python virtual environment with uv"
	@echo "  make setup       - Install Python dependencies with uv"
	@echo "  make env         - Create .env file from template"
	@echo "  make quickstart  - Complete first-time setup (venv + setup + db + seed)"
	@echo ""
	@echo "Database:"
	@echo "  make db-up       - Start PostgreSQL container"
	@echo "  make db-down     - Stop PostgreSQL container"
	@echo "  make db-init     - Initialize database with seed data"
	@echo "  make db-reset    - Reset database (drop + recreate + seed)"
	@echo "  make db-logs     - View database logs"
	@echo "  make db-view     - View all database contents in tables"
	@echo "  make db-orders   - View orders table only"
	@echo "  make db-items    - View order items table only"
	@echo "  make db-inventory - View inventory table only"
	@echo ""
	@echo "Development:"
	@echo "  make run         - Start Streamlit UI (alias: make ui)"
	@echo "  make test        - Run all tests"
	@echo "  make smoke-test  - Run quick smoke test"
	@echo ""
	@echo "Test Categories:"
	@echo "  make test-scenarios       - Run MVP scenario tests"
	@echo "  make test-stock           - Run stock check tests"
	@echo "  make test-inventory       - Run inventory constraint tests"
	@echo "  make test-policy          - Run policy validation tests"
	@echo "  make test-security        - Run security & access control tests"
	@echo "  make test-memory          - Run conversation memory tests"
	@echo "  make test-list-orders     - Run list orders tests"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean       - Clean up containers and cache"
	@echo "  make clean-all   - Clean everything including volumes and venv"
	@echo ""
	@echo "AWS Deployment:"
	@echo "  make aws-store-key        - Store Anthropic API key in AWS Secrets Manager"
	@echo "  make aws-build            - Build Lambda deployment package (Docker)"
	@echo "  make aws-synth            - Synthesize CDK stacks (validate)"
	@echo "  make aws-diff             - Show changes that will be deployed"
	@echo "  make aws-deploy           - Deploy all CDK stacks (DB auto-initializes)"
	@echo "  make aws-deploy-and-test  - Deploy and test in one command"
	@echo "  make aws-destroy          - Destroy all CDK stacks (WARNING: deletes resources)"
	@echo "  make aws-outputs          - Show deployed stack outputs (API URLs, etc.)"
	@echo "  make aws-test             - Test deployed API endpoints"
	@echo "  make aws-clean-logs       - Delete existing Lambda log groups"
	@echo "  make aws-clean-failed     - Clean up failed stack deployment"
	@echo "  make aws-clean-build      - Clean Lambda build artifacts (saves ~142MB)"
	@echo "  make aws-fix-and-deploy   - Fix failed deployment and retry (ONE COMMAND)"

# Create virtual environment
venv:
	@echo "Creating Python virtual environment..."
	@if ! command -v uv &> /dev/null; then \
		echo "❌ uv not found. Installing uv..."; \
		curl -LsSf https://astral.sh/uv/install.sh | sh; \
		echo "✅ uv installed. Please restart your shell or run: source $$HOME/.cargo/env"; \
		exit 1; \
	fi
	@if [ ! -d "$(VENV)" ]; then \
		uv venv $(VENV); \
		echo "✅ Virtual environment created at $(VENV)"; \
	else \
		echo "✅ Virtual environment already exists"; \
	fi

# Setup dependencies
setup: venv
	@echo "Installing Python dependencies with uv..."
	@uv pip install --python $(PYTHON) -r requirements.txt
	@uv pip install --python $(PYTHON) streamlit python-dotenv pytest
	@echo "✅ Dependencies installed in virtual environment"

env:
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "✅ Created .env file from template"; \
		echo "⚠️  Please update ANTHROPIC_API_KEY in .env"; \
	else \
		echo "⚠️  .env file already exists"; \
	fi

# Activate helper (prints activation command)
activate:
	@echo "To activate the virtual environment, run:"
	@echo "  source $(VENV)/bin/activate"

# Database commands
db-up:
	@echo "Starting PostgreSQL container..."
	docker-compose up -d postgres
	@echo "Waiting for database to be ready..."
	@sleep 5
	@docker-compose exec postgres pg_isready -U postgres || (echo "❌ Database not ready" && exit 1)
	@echo "✅ PostgreSQL is running"

db-down:
	@echo "Stopping PostgreSQL container..."
	docker-compose down
	@echo "✅ PostgreSQL stopped"

db-init: venv
	@echo "Initializing database..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTHON) scripts/init_db.py
	@echo "✅ Database initialized"

db-reset:
	@echo "Resetting database..."
	docker-compose down -v
	@$(MAKE) db-up
	@sleep 2
	@$(MAKE) db-init
	@echo "✅ Database reset complete"

db-logs:
	docker-compose logs -f postgres

db-view: venv
	@echo "Viewing database contents..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTHON) scripts/view_db.py

db-orders: venv
	@echo "Viewing orders..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTHON) scripts/view_db.py orders

db-inventory: venv
	@echo "Viewing inventory..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTHON) scripts/view_db.py inventory

db-items: venv
	@echo "Viewing order items..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTHON) scripts/view_db.py order_items

# Development
ui: run

run: venv
	@echo "Starting Streamlit UI..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@if [ ! -d "$(VENV)" ]; then \
		echo "❌ Virtual environment not found. Run 'make setup' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(STREAMLIT) run app/ui.py

# Testing
test: venv
	@echo "Running tests..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTEST) tests/ -v

smoke-test: venv
	@echo "Running smoke test..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTHON) tests/smoke_test.py

# Test categories
test-scenarios: venv
	@echo "Running MVP scenario tests..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTEST) tests/test_scenarios.py -v

test-stock: venv
	@echo "Running stock check tests..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTEST) tests/test_stock_checks.py -v

test-inventory: venv
	@echo "Running inventory constraint tests..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTEST) tests/test_inventory_constraints.py -v

test-policy: venv
	@echo "Running policy validation tests..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTEST) tests/test_policy_validation.py -v

test-security: venv
	@echo "Running security & access control tests..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTEST) tests/test_security.py -v

test-memory: venv
	@echo "Running conversation memory tests..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTEST) tests/test_memory.py -v

test-list-orders: venv
	@echo "Running list orders tests..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make env' first"; \
		exit 1; \
	fi
	@export $$(grep -v '^#' .env | grep -v '^$$' | xargs) && $(PYTEST) tests/test_list_orders.py -v

# Cleanup
clean:
	@echo "Cleaning up..."
	docker-compose down
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@echo "✅ Cleanup complete"

clean-all: clean
	@echo "Removing volumes and virtual environment..."
	docker-compose down -v
	rm -rf $(VENV)
	@echo "✅ Full cleanup complete (including virtual environment)"

# Quick start (for first time setup)
quickstart: venv env setup db-up db-init
	@echo ""
	@echo "🎉 Quick start complete!"
	@echo ""
	@echo "Next steps:"
	@echo "  1. Update ANTHROPIC_API_KEY in .env"
	@echo "  2. Run 'make run' to start the UI"
	@echo "  3. Run 'make test' to validate"
	@echo ""
	@echo "💡 Virtual environment is at: $(VENV)"
	@echo "💡 To activate manually: source $(VENV)/bin/activate"

# ============================================================================
# AWS Deployment Commands
# ============================================================================

# Store Anthropic API key in AWS Secrets Manager
aws-store-key:
	@echo "📦 Storing Anthropic API key in AWS Secrets Manager..."
	@bash scripts/store_api_key.sh

# Synthesize CDK stacks (validate configuration)
aws-synth:
	@echo "🔨 Synthesizing CDK stacks..."
	@cd cdk && source .venv/bin/activate && npx cdk synth

# Show diff of changes to be deployed
aws-diff:
	@echo "📊 Showing CDK diff..."
	@cd cdk && source .venv/bin/activate && npx cdk diff

# Build Lambda deployment package
aws-build:
	@echo "🔨 Building Lambda deployment package..."
	@bash scripts/build_lambda_docker.sh

# Deploy all CDK stacks to AWS
aws-deploy: aws-store-key aws-build
	@echo "🚀 Deploying CDK stacks to AWS..."
	@echo "⏱️  This will take approximately 15-20 minutes..."
	@cd cdk && source .venv/bin/activate && npx cdk deploy --all --require-approval never
	@echo ""
	@echo "✅ Deployment complete!"
	@echo ""
	@echo "📋 Database will auto-initialize on first API request"
	@echo "📋 Next steps:"
	@echo "  1. View outputs: make aws-outputs"
	@echo "  2. Test API: make aws-test (triggers auto-init)"

# Destroy all CDK stacks (WARNING: deletes all resources)
aws-destroy:
	@echo "⚠️  WARNING: This will destroy all AWS resources!"
	@echo "Press Ctrl+C to cancel, or wait 5 seconds to continue..."
	@sleep 5
	@cd cdk && source .venv/bin/activate && npx cdk destroy --all --force

# Show stack outputs (API URLs, endpoints, etc.)
aws-outputs:
	@echo "📋 Stack Outputs:"
	@echo ""
	@echo "=== API Stack ==="
	@aws cloudformation describe-stacks \
		--stack-name StreettoAssessmentApiStack \
		--query 'Stacks[0].Outputs' \
		--output table 2>/dev/null || echo "Stack not deployed yet"
	@echo ""
	@echo "=== Database Stack ==="
	@aws cloudformation describe-stacks \
		--stack-name StreettoAssessmentDatabaseStack \
		--query 'Stacks[0].Outputs' \
		--output table 2>/dev/null || echo "Stack not deployed yet"
	@echo ""
	@echo "=== Compute Stack ==="
	@aws cloudformation describe-stacks \
		--stack-name StreettoAssessmentComputeStack \
		--query 'Stacks[0].Outputs' \
		--output table 2>/dev/null || echo "Stack not deployed yet"

# Test deployed API endpoints
aws-test:
	@echo "🧪 Testing deployed API..."
	@API_URL=$$(aws cloudformation describe-stacks \
		--stack-name StreettoAssessmentApiStack \
		--query 'Stacks[0].Outputs[?OutputKey==`ChatEndpoint`].OutputValue' \
		--output text 2>/dev/null) && \
	echo "Testing health endpoint..." && \
	curl -s "$${API_URL%/chat}/health" | jq . && \
	echo "" && \
	echo "Testing chat endpoint (list orders)..." && \
	curl -s -X POST "$$API_URL" \
		-H "Content-Type: application/json" \
		-H "X-Company-ID: 1" \
		-d '{"message": "Show me all my orders"}' | jq .

# Complete AWS deployment workflow (deploy + test)
aws-deploy-and-test: aws-deploy
	@echo ""
	@echo "🧪 Testing API (this will trigger database auto-initialization)..."
	@sleep 5
	@$(MAKE) aws-test
	@echo ""
	@echo "🎉 Deployment complete and verified!"
	@echo ""
	@echo "📋 View all outputs: make aws-outputs"

# Clean up existing Lambda log groups (if deployment fails due to existing logs)
aws-clean-logs:
	@echo "🧹 Deleting existing Lambda log groups..."
	@aws logs delete-log-group --log-group-name /aws/lambda/stretto-assessment-agent-orchestrator 2>/dev/null || true
	@aws logs delete-log-group --log-group-name /aws/lambda/stretto-assessment-get-order 2>/dev/null || true
	@aws logs delete-log-group --log-group-name /aws/lambda/stretto-assessment-list-orders 2>/dev/null || true
	@aws logs delete-log-group --log-group-name /aws/lambda/stretto-assessment-check-policy 2>/dev/null || true
	@aws logs delete-log-group --log-group-name /aws/lambda/stretto-assessment-check-inventory 2>/dev/null || true
	@aws logs delete-log-group --log-group-name /aws/lambda/stretto-assessment-modify-order 2>/dev/null || true
	@aws logs delete-log-group --log-group-name /aws/lambda/stretto-assessment-api-handler 2>/dev/null || true
	@aws logs delete-log-group --log-group-name /aws/lambda/stretto-assessment-health-check 2>/dev/null || true
	@echo "✅ Log groups deleted"

# Clean up failed stack deployment
aws-clean-failed:
	@echo "🧹 Cleaning up failed stack deployments..."
	@echo "Deleting ComputeStack (if exists)..."
	@aws cloudformation delete-stack --stack-name StreettoAssessmentComputeStack 2>/dev/null || true
	@echo "Deleting ApiStack (if exists)..."
	@aws cloudformation delete-stack --stack-name StreettoAssessmentApiStack 2>/dev/null || true
	@echo "⏳ Waiting for stack deletions to complete (this may take a few minutes)..."
	@aws cloudformation wait stack-delete-complete --stack-name StreettoAssessmentComputeStack 2>/dev/null || true
	@aws cloudformation wait stack-delete-complete --stack-name StreettoAssessmentApiStack 2>/dev/null || true
	@echo "✅ Failed stacks cleaned up"
	@echo ""
	@echo "Now you can retry deployment with: make aws-deploy"

# One-command fix: Clean up failed deployment and retry
aws-fix-and-deploy: aws-clean-failed aws-clean-logs
	@echo ""
	@echo "🚀 Retrying deployment..."
	@$(MAKE) aws-deploy

# Clean up Lambda build artifacts (saves ~142MB)
aws-clean-build:
	@bash scripts/clean_lambda.sh

