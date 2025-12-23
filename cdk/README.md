# Stretto Assessment - CDK Infrastructure

This directory contains AWS CDK infrastructure code for the Stretto Assessment AI Agent Order Management System.

## Overview

The infrastructure is organized into three main stacks:

1. **DatabaseStack** - RDS PostgreSQL, VPC, networking
2. **ComputeStack** - Lambda functions for agent orchestration and tools
3. **ApiStack** - API Gateway REST API with endpoints

## Prerequisites

- AWS Account (ID: 590183817076)
- AWS CLI configured with credentials
- Python 3.12+
- Node.js 22+
- AWS CDK CLI (installed locally via npm)

## Project Structure

```
cdk/
├── app.py                          # CDK app entry point
├── cdk/
│   ├── __init__.py
│   ├── database_stack.py          # Database and VPC resources
│   ├── compute_stack.py           # Lambda functions
│   └── api_stack.py               # API Gateway
├── tests/                          # Unit tests
├── cdk.json                        # CDK configuration
├── requirements.txt                # Python dependencies
└── README.md                       # This file
```

## Setup

### 1. Activate Virtual Environment

```bash
cd cdk
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Bootstrap CDK (One-time setup)

Already completed for account 590183817076 in us-east-1.

```bash
npx cdk bootstrap aws://590183817076/us-east-1
```

## Available Stacks

### ApiGatewayCloudWatchRoleStack (Deploy First)

**Purpose:** Sets up the IAM role that API Gateway needs to write logs to CloudWatch.

**Why it exists:** This is a one-time account-level configuration. API Gateway requires this role to be configured before it can enable logging.

Creates:
- IAM role with CloudWatch Logs write permissions
- Lambda function to configure API Gateway account settings
- Custom CloudFormation resource to trigger the configuration

**Important:** This stack must be deployed before the ApiStack.

### DatabaseStack

Creates:
- VPC with public, private, and isolated subnets across 2 AZs
- RDS PostgreSQL 15 instance (t3.micro)
- Security groups for database access
- Secrets Manager entry for database credentials
- SSM Parameter Store for connection string

**Resources:**
- VPC: 2 AZs, 1 NAT Gateway
- RDS: PostgreSQL 15, 20GB storage, encrypted
- Database name: `stretto_orders`

### ComputeStack

Creates:
- Agent orchestrator Lambda function (Python 3.12)
- Tool Lambda functions:
  - get_order
  - check_policy
  - check_inventory
  - modify_order
- IAM roles with appropriate permissions
- CloudWatch log groups

**Environment Variables:**
- `ENVIRONMENT`: development
- `ANTHROPIC_API_KEY_SECRET`: Path to API key in Secrets Manager

### ApiStack

Creates:
- API Gateway REST API
- `/chat` endpoint (POST) - Main chat interface
- `/health` endpoint (GET) - Health check
- Lambda integrations
- API key and usage plan
- CORS configuration

**Endpoints:**
- `POST /chat` - Send messages to agent
- `GET /health` - Health check

## CDK Commands

### List All Stacks

```bash
npx cdk ls
```

Expected output:
```
StreettoAssessmentApiGatewayRoleStack
StreettoAssessmentDatabaseStack
StreettoAssessmentComputeStack
StreettoAssessmentApiStack
```

### Synthesize CloudFormation Templates

```bash
npx cdk synth
```

This generates CloudFormation templates without deploying.

### View Diff

```bash
npx cdk diff
```

Shows changes between deployed state and current code.

### Deploy All Stacks

**Recommended:** Deploy all at once (CDK handles dependencies automatically):

```bash
npx cdk deploy --all
```

**Or deploy in order manually:**

```bash
# 1. Deploy API Gateway role (required first)
npx cdk deploy StreettoAssessmentApiGatewayRoleStack

# 2. Deploy infrastructure (can be done in parallel)
npx cdk deploy StreettoAssessmentDatabaseStack
npx cdk deploy StreettoAssessmentComputeStack

# 3. Deploy API (depends on ApiGatewayRoleStack and DatabaseStack)
npx cdk deploy StreettoAssessmentApiStack
```

### Destroy Stacks

```bash
npx cdk destroy --all
```

**Warning:** This will delete all resources including databases.

## Stack Outputs

After deployment, the stacks export these values:

### DatabaseStack
- `VPCId` - VPC identifier
- `DatabaseEndpoint` - RDS endpoint hostname
- `DatabaseSecretArn` - Secrets Manager ARN for DB credentials
- `DatabaseSecurityGroupId` - Security group for database

### ComputeStack
- `AgentFunctionArn` - Agent orchestrator Lambda ARN
- `AgentFunctionName` - Lambda function name

### ApiStack
- `ApiEndpoint` - API Gateway base URL
- `ChatEndpoint` - Full URL for /chat endpoint
- `HealthEndpoint` - Full URL for /health endpoint
- `ApiKeyId` - API key identifier

## Viewing Outputs

```bash
aws cloudformation describe-stacks \
  --stack-name StreettoAssessmentApiStack \
  --query 'Stacks[0].Outputs' \
  --region us-east-1
```

## Configuration

### Environment Variables

Set these in the Lambda functions via the stacks:
- `ENVIRONMENT` - development/staging/production
- `DATABASE_SECRET_ARN` - ARN of database credentials
- `ANTHROPIC_API_KEY_SECRET` - Path to Anthropic API key

### Account and Region

Configured in `app.py`:
```python
env = cdk.Environment(
    account='590183817076',
    region='us-east-1'
)
```

## Development Workflow

1. **Make changes** to stack definitions in `cdk/` directory
2. **Synthesize** to validate: `npx cdk synth`
3. **Review diff**: `npx cdk diff`
4. **Deploy**: `npx cdk deploy StackName`
5. **Test** the deployed resources
6. **Iterate** as needed

## Lambda Code

Lambda function code is located in `../lambda/`:
- `index.py` - Agent orchestrator
- `api.py` - API handler
- `tools/` - Individual tool functions

To update Lambda code:
1. Modify files in `../lambda/`
2. Run `npx cdk deploy StreettoAssessmentComputeStack`
3. CDK will package and deploy the updated code

## Testing

### Unit Tests

```bash
pytest tests/
```

### Integration Tests

After deployment, test the API:

```bash
# Health check
curl https://YOUR-API-ID.execute-api.us-east-1.amazonaws.com/dev/health

# Chat endpoint
curl -X POST https://YOUR-API-ID.execute-api.us-east-1.amazonaws.com/dev/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Show me order #1001"}'
```

## Cost Optimization

Current configuration uses:
- **RDS**: t3.micro (free tier eligible)
- **Lambda**: Free tier includes 1M requests/month
- **API Gateway**: Free tier includes 1M requests/month
- **NAT Gateway**: ~$32/month (consider removing for dev)

**To reduce costs:**
- Use a single NAT Gateway (already configured)
- Stop RDS when not in use
- Use Lambda@Edge for static content
- Consider LocalStack for local development

## Troubleshooting

### Issue: CDK synth fails

```bash
# Ensure virtual environment is activated
source .venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: Deployment fails with permission errors

```bash
# Verify AWS credentials
aws sts get-caller-identity

# Ensure IAM user has necessary permissions
```

### Issue: Lambda function can't connect to database

1. Check security groups allow Lambda to access RDS
2. Verify Lambda is deployed in VPC
3. Check database credentials in Secrets Manager

### Issue: API returns 502 Bad Gateway

1. Check Lambda function logs in CloudWatch
2. Verify Lambda function code is correct
3. Check Lambda timeout settings

## Production Considerations

Before deploying to production:

1. **Security**
   - Enable deletion protection on RDS
   - Restrict API CORS origins
   - Use custom domain with SSL/TLS
   - Implement proper authentication (Cognito, OAuth)
   - Scope IAM permissions (principle of least privilege)

2. **Reliability**
   - Enable Multi-AZ for RDS
   - Add CloudWatch alarms
   - Implement circuit breakers
   - Add retry logic with exponential backoff

3. **Performance**
   - Increase Lambda memory as needed
   - Add ElastiCache for session state
   - Configure Auto Scaling for API Gateway
   - Use Lambda provisioned concurrency for critical functions

4. **Monitoring**
   - Enable X-Ray tracing
   - Add custom CloudWatch metrics
   - Set up dashboards
   - Configure SNS alerts

5. **Backup and Disaster Recovery**
   - Enable automated RDS backups
   - Test backup restoration
   - Implement cross-region replication
   - Document recovery procedures

## References

- [AWS CDK Python Documentation](https://docs.aws.amazon.com/cdk/api/v2/python/)
- [AWS Well-Architected Framework](https://aws.amazon.com/architecture/well-architected/)
- [Project PRD](../docs/PRD_MVP.md)
- [Architecture Design](../docs/DESIGN.md)

## Support

For questions or issues, refer to:
- Project documentation in `docs/`
- AWS CDK guide in `docs/aws/PYTHON_CDK_GUIDE.md`
- AWS CloudWatch logs for debugging
