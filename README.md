# Stretto Assessment - AI Agent Order Management System

This repository contains the design, documentation, and infrastructure code for an AI-powered order management system using Python and ReAct and Claude 4 Sonnet.

## Project Overview

An intelligent agent that helps customer support teams manage orders through natural language conversations. The system handles order modifications, inventory checks, and policy enforcement while maintaining security and audit trails.

## Repository Structure

```
406-stretto-assessment/
├── README.md                       # This file
├── docs/                           # Documentation
│   ├── ASSIGNMENT.md              # Original assignment requirements
│   ├── PRD.md                     # Product Requirements Document
│   ├── PRD_MVP.md                 # MVP Implementation Plan
│   ├── DESIGN.md                  # Architecture design document
│   ├── ARCHITECTURE.md            # System architecture diagram
│   ├── MVP_REVIEW_SUMMARY.md      # MVP review and compliance
│   ├── aws/                       # AWS-specific documentation
│   │   └── PYTHON_CDK_GUIDE.md   # Complete Python CDK guide
│   └── patterns/                  # Best practices and patterns
│       ├── GUIDE_PRODUCTION_AGENTS.md
│       ├── EFFECTIVE_TOOLS.md
│       └── A_EDGE_CASES.md
├── cdk/                           # AWS CDK infrastructure (Python)
│   ├── app.py                     # CDK app entry point
│   ├── cdk/                       # Stack definitions
│   │   ├── database_stack.py     # RDS PostgreSQL, VPC
│   │   ├── compute_stack.py      # Lambda functions
│   │   └── api_stack.py          # API Gateway
│   ├── requirements.txt           # CDK Python dependencies
│   └── README.md                  # CDK-specific documentation
└── src/                           # Source code (Lambda functions)
    ├── index.py                   # Agent orchestrator
    ├── api.py                     # API handler
    ├── agent/                     # Agent logic
    │   ├── graph.py              # LangGraph orchestration
    │   └── state.py              # Agent state management
    ├── db/                        # Database layer
    │   ├── models.py             # SQLAlchemy models
    │   ├── connection.py         # DB connection
    │   └── seed.py               # Seed data
    └── tools/                     # Tool functions
        ├── get_order.py
        ├── check_policy.py
        ├── check_inventory.py
        └── modify_order.py
```

## Quick Start

### Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) - Fast Python package installer
- Docker & Docker Compose (for local PostgreSQL)
- Anthropic API Key
- AWS Account (optional for CDK deployment)
- AWS CLI configured (for CDK deployment)
- Node.js 18+ (for CDK deployment)

**Install uv:**
```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or with pip
pip install uv
```

### Local Development Setup (Recommended)

The fastest way to get started is using our Makefile commands:

```bash
# 1. Quick start (first time setup)
make quickstart

# This will:
# - Create Python virtual environment (.venv)
# - Install uv if not present
# - Install Python dependencies with uv
# - Create .env file from template
# - Start PostgreSQL in Docker
# - Initialize database with seed data

# 2. Update your API key
# Edit .env and add your Anthropic API key:
# ANTHROPIC_API_KEY=sk-ant-...

# 3. Start the Streamlit UI
make run

# 4. Run tests (optional)
make smoke-test  # Quick validation
make test        # Full test suite
```

### Manual Setup (Alternative)

If you prefer manual setup:

```bash
# 1. Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. Create virtual environment
uv venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# 3. Install dependencies
uv pip install -r requirements.txt
uv pip install streamlit python-dotenv pytest

# 4. Create environment file
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# 5. Start PostgreSQL
docker-compose up -d

# 6. Initialize database
python scripts/init_db.py

# 7. Run the UI
streamlit run app/ui.py
```

### Available Make Commands

```bash
make help        # Show all available commands
make venv        # Create Python virtual environment with uv
make setup       # Install Python dependencies with uv
make activate    # Show how to activate virtual environment
make db-up       # Start PostgreSQL container
make db-down     # Stop PostgreSQL container
make db-init     # Initialize database with seed data
make db-reset    # Reset database (drop + recreate)
make run         # Start Streamlit UI
make test        # Run all tests
make smoke-test  # Run quick smoke test
make clean       # Clean up containers and cache
make clean-all   # Clean everything including virtual environment
```

### AWS CDK Deployment

For production deployment to AWS:

**Quick Deploy (Recommended):**
```bash
# Deploy everything in one command
make aws-deploy
```

**Manual Deploy:**
```bash
# Navigate to CDK directory
cd cdk

# Activate virtual environment
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Synthesize CloudFormation templates
npx cdk synth

# Deploy all stacks
npx cdk deploy --all
```

**See Also:**
- [`AWS_DEPLOY_QUICKSTART.md`](AWS_DEPLOY_QUICKSTART.md) - 3-step deployment guide
- [`DEPLOYMENT_READY.md`](DEPLOYMENT_READY.md) - Detailed deployment documentation

### CDK Status

✅ **Bootstrapped**: Account 590183817076, Region us-east-1
✅ **Stacks Created**:
- `StreettoAssessmentDatabaseStack` - VPC, RDS PostgreSQL 15
- `StreettoAssessmentComputeStack` - Lambda functions
- `StreettoAssessmentApiStack` - API Gateway

✅ **Validation**: CDK synth completed successfully
✅ **POC Implementation**: Complete with working agent

## Architecture

### High-Level Components

1. **Client Layer** - User chat interface
2. **API Gateway** - REST API endpoints
3. **Agent Orchestration** - LangGraph + Claude 3.5 Sonnet
4. **Tool Layer** - Deterministic business logic functions
5. **Data Persistence** - PostgreSQL + Redis (optional)
6. **Security Middleware** - Context injection, audit logging

See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed diagrams.

## Key Features

### MVP Capabilities (✅ Implemented)

- ✅ **Natural language order queries** - Claude 3.5 Sonnet intent extraction
- ✅ **Order modification with policy enforcement** - Status-based rules
- ✅ **Inventory availability checks** - Rich metadata responses
- ✅ **Multi-company data isolation** - Security context propagation
- ✅ **Audit logging for all mutations** - Full tool trace + user input
- ✅ **Structured error handling** - Contextual error messages

### POC Implementation Details

**Architecture**: "Deterministic Tools, Probabilistic Interface"
- **Agent Orchestration**: LangGraph + Claude 3.5 Sonnet
- **4 Deterministic Tools**: get_order, check_policy, check_inventory, modify_order
- **Security**: Company-scoped queries (prevents cross-company access)
- **Database**: PostgreSQL 15 with SQLAlchemy ORM
- **Audit Trail**: All changes logged with tool traces

### Production Practices

- **Type Safety**: Pydantic models for all inputs/outputs
- **Structured Logging**: JSON logs for all tool calls
- **Transactional Integrity**: Database rollback on errors
- **Security by Structure**: Context injection (not prompt-based)
- **Infrastructure as Code**: AWS CDK (Python)

## Demo: Testing the POC

### Quick Validation

```bash
# Run smoke test (validates all components)
make smoke-test

# Run full test suite (3 MVP scenarios)
make test
```

### Using the Streamlit UI

The Streamlit UI provides an interactive way to test the agent:

```bash
# Start the UI
make run

# The UI will open at http://localhost:8501
```

**Features:**
- Company selector (test cross-company security)
- Chat interface with message history
- Tool trace visualization (see which tools were called)
- Quick test scenario buttons
- Response time display

**Quick Test Scenarios in UI:**
1. **🟢 Happy Path**: Size change on CREATED order
2. **🔴 Policy Block**: Cancel SHIPPED order
3. **🔒 Security**: Cross-company access test

### Manual Testing via Python

You can also test the agent directly:

```python
from src.agent.graph import create_agent_graph
from src.agent.state import AgentState

# Create agent
graph = create_agent_graph()

# Run a query
state = AgentState(
    messages=[{"role": "user", "content": "Show me order #1001"}],
    company_id=1,
    tool_trace=[],
    context={}
)

result = graph.invoke(state.dict())
print(result)
```

### MVP Test Scenarios

The test suite validates the 3 core MVP user stories:

#### Scenario 1: Happy Path - Size Change (US-MVP-1)

**Test**: Change order #1001 from medium to large

**Expected**:
- ✅ Tools called: `get_order` → `check_policy` → `check_inventory` → `modify_order`
- ✅ Order updated successfully
- ✅ Response confirms the change

#### Scenario 2: Policy Block - Shipped Order (US-MVP-2)

**Test**: Cancel order #1003 (status=SHIPPED)

**Expected**:
- ✅ Tools called: `get_order` → `check_policy`
- ❌ `modify_order` NOT called (blocked by policy)
- ✅ Response explains why cancellation is not allowed
- ✅ Order status remains SHIPPED

#### Scenario 3: Security Test - Cross-Company Access (US-MVP-3)

**Test**: Company 1 tries to access Company 2's order #2001

**Expected**:
- ✅ Tools called: `get_order`
- ❌ Order not found (security filter)
- ✅ Response indicates order not found
- ✅ No data leakage from Company 2

### Test Database

The seed data includes:

**Company 1 Orders:**
- Order #1001: CREATED (20 medium shirts)
- Order #1002: APPROVED (15 large hoodies)
- Order #1003: SHIPPED (30 small shirts)

**Company 2 Orders:**
- Order #2001: CREATED (25 medium shirts)
- Order #2002: IN_PRODUCTION (10 large hoodies)

**Inventory:**
- Shirts: M=100, L=150, XL=50
- Hoodies: M=80, L=120, XL=40

## Documentation

### 📘 Core Documentation

- [**PRD**](docs/PRD.md) - Product requirements and scope
- [**MVP PRD**](docs/PRD_MVP.md) - MVP implementation plan
- [**Design**](docs/DESIGN.md) - System design and trade-offs
- [**MVP Design**](docs/MVP_DESIGN.md) - Complete design with diagrams
- [**Architecture**](docs/ARCHITECTURE.md) - System architecture overview
- [**Assignment**](docs/ASSIGNMENT.md) - Original assignment requirements

### 🚀 Getting Started (Numbered by Order)

1. [**Quick Start Guide**](QUICKSTART.md) - 5-minute setup
2. [**Local Development**](docs/2-LOCAL_DEVELOPMENT.md) - Complete dev guide
3. [**Deployment**](docs/3-DEPLOYMENT.md) - AWS deployment instructions
4. [**Demo Script**](docs/4-DEMO_SCRIPT.md) - Demo walkthrough

### 🛠️ Reference Documentation

- [**Logging Guide**](docs/LOGGING_GUIDE.md) - Logging configuration
- [**UV Setup**](docs/UV_SETUP.md) - uv dependency management
- [**AWS CDK Guide**](docs/aws/PYTHON_CDK_GUIDE.md) - Complete CDK guide
- [**CDK README**](cdk/README.md) - Infrastructure documentation

### 📊 Status & Progress

**Progress Milestones** (`docs/progress/`):
1. [MVP Review Summary](docs/progress/1-MVP_REVIEW_SUMMARY.md)
2. [CDK Setup Complete](docs/progress/2-CDK_SETUP_COMPLETE.md)
3. [API Gateway CloudWatch Fix](docs/progress/3-API_GATEWAY_CLOUDWATCH_FIX.md)
4. [Deployment Ready](docs/progress/4-DEPLOYMENT_READY.md)
5. [Tagging Strategy](docs/progress/5-TAGGING_STRATEGY.md)
6. [Tagging Quick Reference](docs/progress/6-TAGGING_QUICK_REFERENCE.md)
7. [MVP Implementation Summary](docs/progress/7-MVP_IMPLEMENTATION_SUMMARY.md)
8. [**Final Implementation**](docs/progress/8-FINAL_IMPLEMENTATION.md) - ✅ Complete status

**Validation Results** (`docs/validation/`):
1. [**Testing Summary**](docs/validation/1-TESTING_SUMMARY.md) - All test results
2. [**Validation Complete**](docs/validation/2-VALIDATION_COMPLETE.md) - ✅ Ready
3. [**Upgrade Complete**](docs/validation/3-UPGRADE_COMPLETE.md) - Package upgrades

### 📚 Best Practices

- [Production Agent Patterns](docs/patterns/GUIDE_PRODUCTION_AGENTS.md)
- [Effective Tool Design](docs/patterns/EFFECTIVE_TOOLS.md)
- [Edge Cases](docs/patterns/A_EDGE_CASES.md)

## Tech Stack

### Runtime
- Python 3.12
- Streamlit (local UI)
- LangGraph (agent orchestration)
- Claude 3.5 Sonnet (via Anthropic API)

### Data
- PostgreSQL 15 (Docker locally, RDS on AWS)
- SQLAlchemy (ORM)
- Pydantic (data validation)

### Infrastructure
- AWS CDK (Python) - Infrastructure as Code
- AWS Lambda - Serverless compute
- API Gateway - REST API
- RDS - Managed PostgreSQL
- Secrets Manager - Credential storage
- CloudWatch - Logging and monitoring

## AWS Resources

### Deployed Resources

After running `cdk deploy --all`, you'll have:

**Networking**
- VPC with 2 AZs
- Public, private, and isolated subnets
- 1 NAT Gateway
- Security groups

**Database**
- RDS PostgreSQL 15 (t3.micro)
- 20GB encrypted storage
- Automated backups (7 days)
- Secrets Manager integration

**Compute**
- 5 Lambda functions (Python 3.12)
  - Agent orchestrator
  - API handler
  - 3 tool functions
- CloudWatch log groups

**API**
- API Gateway REST API
- `/chat` endpoint (POST)
- `/health` endpoint (GET)
- API key and usage plan
- CORS configuration

### Cost Estimate

Development environment (us-east-1):
- **RDS t3.micro**: Free tier / ~$15/month
- **Lambda**: Free tier (1M requests/month)
- **API Gateway**: Free tier (1M requests/month)
- **NAT Gateway**: ~$32/month
- **Data Transfer**: Variable
- **CloudWatch Logs**: ~$0.50/GB

**Estimated monthly cost**: ~$50-70 for development

## Development Workflow

### 1. Make Infrastructure Changes

```bash
cd cdk
# Edit stack files in cdk/
npx cdk diff  # Review changes
npx cdk deploy StackName
```

### 2. Update Lambda Code

```bash
# Edit files in lambda/
cd cdk
npx cdk deploy StreettoAssessmentComputeStack
```

### 3. Test Changes

```bash
# Get API endpoint from stack outputs
aws cloudformation describe-stacks \
  --stack-name StreettoAssessmentApiStack \
  --query 'Stacks[0].Outputs'

# Test health endpoint
curl https://YOUR-API-ID.execute-api.us-east-1.amazonaws.com/dev/health
```

## Testing

### Unit Tests

```bash
cd cdk
pytest tests/
```

### Integration Tests

```bash
# After deployment
curl -X POST https://YOUR-API-URL/dev/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Show me order #1001"}'
```

## Deployment

### Development

```bash
cd cdk
npx cdk deploy --all
```

### Production

Before production deployment:

1. Update `RemovalPolicy` to `RETAIN` for RDS
2. Enable Multi-AZ for RDS
3. Enable deletion protection
4. Configure custom domain
5. Add authentication (Cognito/OAuth)
6. Set up monitoring and alarms
7. Implement backup and disaster recovery

See [CDK README](cdk/README.md) for detailed production checklist.

## Monitoring

### CloudWatch Logs

Lambda functions log to:
```
/aws/lambda/stretto-assessment-agent-orchestrator
/aws/lambda/stretto-assessment-api-handler
/aws/lambda/stretto-assessment-get-order
/aws/lambda/stretto-assessment-check-policy
/aws/lambda/stretto-assessment-check-inventory
/aws/lambda/stretto-assessment-modify-order
```

### Metrics

Monitor:
- Lambda invocations, errors, duration
- API Gateway requests, latency, errors
- RDS CPU, memory, connections
- Database query performance

## Security

### IAM Roles

Each Lambda function has a dedicated IAM role with:
- CloudWatch Logs write permissions
- Secrets Manager read access (scoped)
- SSM Parameter Store read access (scoped)
- RDS access (via security groups)

### Network Security

- RDS in isolated subnets (no internet access)
- Lambda functions in VPC
- Security groups restrict access
- All traffic encrypted in transit

### Secrets Management

- Database credentials in Secrets Manager
- Anthropic API key in Secrets Manager
- No hardcoded credentials

## Troubleshooting

### CDK Issues

```bash
# Ensure virtual environment is activated
cd cdk
source .venv/bin/activate

# Verify CDK version
npx cdk --version

# Check AWS credentials
aws sts get-caller-identity
```

### Lambda Issues

```bash
# View logs
aws logs tail /aws/lambda/stretto-assessment-agent-orchestrator --follow

# Test function directly
aws lambda invoke \
  --function-name stretto-assessment-api-handler \
  --payload '{"test": "data"}' \
  response.json
```

### Database Issues

```bash
# Get database endpoint
aws rds describe-db-instances \
  --db-instance-identifier YOUR-DB-IDENTIFIER

# Check security groups
aws ec2 describe-security-groups \
  --group-ids sg-xxxxx
```

## Cleanup

To delete all resources:

```bash
cd cdk
npx cdk destroy --all
```

**Warning**: This will permanently delete:
- All Lambda functions
- API Gateway
- RDS database (and all data)
- VPC and networking resources

## Project Status

### Phase 1: Infrastructure ✅ Complete

- [x] AWS CDK setup and bootstrapping
- [x] Three-stack architecture (Database, Compute, API)
- [x] VPC with proper subnet configuration
- [x] RDS PostgreSQL 15 instance
- [x] Lambda functions with environment variables
- [x] API Gateway with REST endpoints
- [x] IAM roles and security groups
- [x] CloudWatch logging
- [x] CDK synthesis validation

### Phase 2: POC Implementation ✅ Complete

- [x] **Agent Orchestration** - LangGraph + Claude 3.5 Sonnet
- [x] **4 Deterministic Tools** - get_order, check_policy, check_inventory, modify_order
- [x] **Security Middleware** - Context injection prevents cross-company access
- [x] **Database Models** - SQLAlchemy with Pydantic schemas
- [x] **Database Seeding** - Toy dataset with 3 orders, 2 companies
- [x] **Structured Logging** - JSON logs for all tool calls
- [x] **Audit Trail** - Full tool trace for compliance
- [x] **API Handler** - REST endpoint with error handling
- [x] **Comprehensive Documentation** - Design doc with diagrams

### Ready for Demo 🎯

The POC is fully functional and demonstrates:
- **US-MVP-1**: Happy path (size change) ✅
- **US-MVP-2**: Policy block (shipped order) ✅
- **US-MVP-3**: Security test (cross-company access blocked) ✅

### Next Steps for Production 🚀

1. **Testing Suite**
   - Unit tests for all 4 tools
   - Integration tests for 3 core scenarios
   - Golden Questions LLM evaluation (10 test cases)

2. **Deployment**
   - Deploy Lambda functions to AWS
   - Configure Anthropic API key in Secrets Manager
   - Connect Lambda to RDS via VPC
   - Test end-to-end via API Gateway

3. **Production Enhancements**
   - WebSocket support (migrate to Fargate)
   - Multi-turn conversation history (Redis)
   - Human handoff integration (CRM API)
   - Idempotency keys (prevent double-spend)
   - Advanced monitoring (Langfuse/LangSmith)

4. **Security Hardening**
   - JWT authentication (replace X-Company-ID header)
   - API throttling and WAF rules
   - Database row-level security policies
   - Secrets rotation automation

## References

- [Assignment Requirements](docs/ASSIGNMENT.md)
- [Product Requirements](docs/PRD.md)
- [Architecture Design](docs/DESIGN.md)
- [AWS CDK Guide](docs/aws/PYTHON_CDK_GUIDE.md)
- [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/)

## License

This project is for interview and evaluation purposes only. All rights reserved.

## Contact

For questions or issues, refer to the documentation in `docs/` or AWS CloudWatch logs for debugging.

---

**Last Updated**: December 19, 2025
**CDK Status**: ✅ Bootstrapped and validated
**AWS Account**: 590183817076
**Region**: us-east-1

