#!/usr/bin/env python3
import os
from datetime import datetime

import aws_cdk as cdk
from aws_cdk import Tags

from cdk.database_stack import DatabaseStack
from cdk.compute_stack import ComputeStack
from cdk.api_stack import ApiStack
from cdk.apigateway_cloudwatch_role_stack import ApiGatewayCloudWatchRoleStack


app = cdk.App()

# Define environment
env = cdk.Environment(
    account='590183817076',
    region='us-east-1'
)

# Apply tags to all resources in the app
Tags.of(app).add("Owner", "Iban Ariza")
Tags.of(app).add("Environment", "dev")
Tags.of(app).add("Project", "stretto-assessment")
Tags.of(app).add("ManagedBy", "CDK")
Tags.of(app).add("CostCenter", "engineering")
Tags.of(app).add("CreatedDate", datetime.now().strftime("%Y-%m-%d"))

# Create API Gateway CloudWatch role stack (must be deployed first)
apigateway_role_stack = ApiGatewayCloudWatchRoleStack(
    app, 
    "StreettoAssessmentApiGatewayRoleStack", 
    env=env
)

# Create stacks
database_stack = DatabaseStack(app, "StreettoAssessmentDatabaseStack", env=env)
compute_stack = ComputeStack(
    app, 
    "StreettoAssessmentComputeStack", 
    database_stack=database_stack,
    env=env
)
api_stack = ApiStack(
    app, 
    "StreettoAssessmentApiStack", 
    database=database_stack,
    env=env
)

# Set up dependencies
compute_stack.add_dependency(database_stack)
api_stack.add_dependency(apigateway_role_stack)
api_stack.add_dependency(database_stack)

app.synth()
