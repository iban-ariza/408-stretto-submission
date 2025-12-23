# CDK Quick Start Guide

## Important: Always Run Commands from the `cdk` Directory

All `npx cdk` commands **must** be run from the `cdk` directory:

```bash
cd /Users/arizai/Documents/repos/AI/406-stretto-assessment/cdk
```

## Essential Commands

### 1. List All Stacks
```bash
cd cdk
npx cdk ls
```

Expected output:
```
StreettoAssessmentDatabaseStack
StreettoAssessmentComputeStack
StreettoAssessmentApiStack
```

### 2. Synthesize (Validate Without Deploying)
```bash
cd cdk
npx cdk synth
```

### 3. View Differences
```bash
cd cdk
npx cdk diff
```

### 4. Deploy All Stacks
```bash
cd cdk
npx cdk deploy --all
```

### 5. Deploy Specific Stack
```bash
cd cdk
npx cdk deploy StreettoAssessmentDatabaseStack
```

### 6. Destroy All Stacks
```bash
cd cdk
npx cdk destroy --all
```

## Common Issues

### Error: "--app is required"

**Cause**: Running CDK commands from wrong directory

**Solution**: 
```bash
# Make sure you're in the cdk directory
cd /Users/arizai/Documents/repos/AI/406-stretto-assessment/cdk

# Then run your command
npx cdk ls
```

### Error: "command not found: cdk"

**Cause**: CDK not installed globally, need to use `npx`

**Solution**: Always prefix commands with `npx`:
```bash
npx cdk ls    # ✅ Correct
cdk ls        # ❌ Wrong (unless installed globally)
```

## Virtual Environment

If you need to run Python scripts or tests:

```bash
cd cdk
source .venv/bin/activate    # macOS/Linux
# or
.venv\Scripts\activate       # Windows
```

## Quick Deployment Checklist

1. ✅ Navigate to cdk directory
   ```bash
   cd /Users/arizai/Documents/repos/AI/406-stretto-assessment/cdk
   ```

2. ✅ Verify stacks
   ```bash
   npx cdk ls
   ```

3. ✅ Synthesize to validate
   ```bash
   npx cdk synth
   ```

4. ✅ Review changes
   ```bash
   npx cdk diff
   ```

5. ✅ Deploy
   ```bash
   npx cdk deploy --all
   ```

6. ✅ Get outputs
   ```bash
   aws cloudformation describe-stacks \
     --stack-name StreettoAssessmentApiStack \
     --query 'Stacks[0].Outputs'
   ```

## Directory Structure

```
406-stretto-assessment/
├── cdk/                    ← Run CDK commands from HERE
│   ├── app.py
│   ├── cdk.json            ← This file tells CDK where app.py is
│   ├── cdk/
│   │   ├── database_stack.py
│   │   ├── compute_stack.py
│   │   └── api_stack.py
│   └── .venv/
├── lambda/
└── docs/
```

## One-Liner Commands

For convenience, you can run everything in one line:

```bash
# List stacks
cd /Users/arizai/Documents/repos/AI/406-stretto-assessment/cdk && npx cdk ls

# Synthesize
cd /Users/arizai/Documents/repos/AI/406-stretto-assessment/cdk && npx cdk synth

# Deploy all
cd /Users/arizai/Documents/repos/AI/406-stretto-assessment/cdk && npx cdk deploy --all
```

Or create an alias in your shell:

```bash
# Add to ~/.zshrc or ~/.bashrc
alias cdkcmd='cd /Users/arizai/Documents/repos/AI/406-stretto-assessment/cdk && npx cdk'

# Then use:
cdkcmd ls
cdkcmd synth
cdkcmd deploy --all
```

## Next Steps

After deployment, test the API:

```bash
# Get API endpoint
ENDPOINT=$(aws cloudformation describe-stacks \
  --stack-name StreettoAssessmentApiStack \
  --query 'Stacks[0].Outputs[?OutputKey==`ApiEndpoint`].OutputValue' \
  --output text)

# Test health endpoint
curl ${ENDPOINT}health

# Test chat endpoint
curl -X POST ${ENDPOINT}chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!"}'
```

## Help

For more information:
- Full documentation: `README.md` in this directory
- AWS CDK Guide: `../docs/aws/PYTHON_CDK_GUIDE.md`
- Project README: `../README.md`

