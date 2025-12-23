# Quick Start Guide

Get the Order Support Agent running locally in **5 minutes**.

## Prerequisites

- Python 3.12+
- Docker Desktop
- [uv](https://github.com/astral-sh/uv) - Fast Python package installer
- Anthropic API Key

### Install uv

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or with pip
pip install uv
```

## Steps

### 1. Quick Setup

```bash
# From project root
make quickstart
make db-reset
```

This will:
- ✅ Create Python virtual environment (`.venv`)
- ✅ Install `uv` if not present
- ✅ Install Python dependencies with `uv`
- ✅ Create `.env` file
- ✅ Start PostgreSQL in Docker
- ✅ Initialize database with seed data

### 2. Add API Key

Edit `.env` and add your Anthropic API key:

```bash
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

**Note:** The `.env` file is automatically created from `.env.example` during quickstart.

### 3. Start the UI

```bash
make run
```

Browser will open at **http://localhost:8501**

### 4. Test the Agent

In the Streamlit UI, try these quick test scenarios:

1. **🟢 Happy Path**: Click "Happy Path: Size Change" button
   - Changes order #1001 from medium to large
   - Should call: `get_order` → `check_policy` → `check_inventory` → `modify_order`

2. **🔴 Policy Block**: Click "Policy Block: Cancel Shipped" button
   - Tries to cancel order #1003 (already shipped)
   - Should block the change and explain why

3. **🔒 Security**: Click "Security: Cross-Company" button
   - Tries to access another company's order
   - Should return "order not found" (security filter)

## Verify Everything Works

```bash
# Run smoke test
make smoke-test

# Run full test suite
make test
```

## What's Next?

- 📖 Read [Local Development Guide](docs/LOCAL_DEVELOPMENT.md) for details
- 🏗️ Review [MVP Design](docs/MVP_DESIGN.md) for architecture
- ☁️ Deploy to AWS using `cd cdk && npx cdk deploy --all`

## Common Issues

**Database not starting?**
```bash
docker ps | grep stretto-postgres
# If not running:
make db-up
```

**Import errors?**
```bash
# Make sure you're in project root
pwd  # Should be: .../406-stretto-assessment

# Recreate virtual environment
make clean-all
make setup
```

**Virtual environment issues?**
```bash
# Manually activate the virtual environment
source .venv/bin/activate

# Or recreate it
make clean-all
make venv
make setup
```

**Port already in use?**
```bash
# Kill existing processes
pkill -f streamlit
docker stop stretto-postgres
```

## Help

- Full documentation: `docs/LOCAL_DEVELOPMENT.md`
- Troubleshooting: See "Troubleshooting" section in docs
- Architecture: `docs/MVP_DESIGN.md`

