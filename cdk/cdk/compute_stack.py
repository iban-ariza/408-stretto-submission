from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    CfnOutput,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_ec2 as ec2,
    aws_logs as logs,
)
from constructs import Construct

class ComputeStack(Stack):
    """
    Compute Stack for Stretto Assessment
    
    Creates:
    - Lambda function for agent orchestration
    - IAM roles with appropriate permissions
    - CloudWatch log groups
    - Lambda layers for dependencies (if needed)
    """

    def __init__(self, scope: Construct, construct_id: str, database_stack, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Import VPC and database from Database Stack
        self.database_stack = database_stack
        vpc = database_stack.vpc
        database = database_stack.database

        # Security group for Lambda functions
        lambda_security_group = ec2.SecurityGroup(
            self, "LambdaSecurityGroup",
            vpc=vpc,
            description="Security group for Lambda functions",
            allow_all_outbound=True,
        )
        
        # Export the security group ID so it can be used to configure RDS access
        # Note: The database security group will need to allow ingress from this SG
        # This can be done manually or via a separate configuration step
        CfnOutput(
            self, "LambdaSecurityGroupId",
            value=lambda_security_group.security_group_id,
            description="Security group ID for Lambda functions",
            export_name="StreettoAssessmentLambdaSecurityGroupId",
        )

        # Note: CloudWatch Log Groups are created automatically by Lambda
        # We don't explicitly create them to avoid conflicts with existing log groups

        # IAM Role for Lambda
        lambda_role = iam.Role(
            self, "AgentLambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                ),
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaVPCAccessExecutionRole"
                ),
            ],
        )

        # Add permissions for Secrets Manager (to access DB credentials)
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "secretsmanager:GetSecretValue",
                ],
                resources=["*"],  # In development, scope this to specific secrets
            )
        )

        # Add permissions for SSM Parameter Store
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "ssm:GetParameter",
                    "ssm:GetParameters",
                ],
                resources=["*"],  # In development, scope this to specific parameters
            )
        )

        # Add permissions for Anthropic API (if credentials stored in Secrets Manager)
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel",  # If using AWS Bedrock
                ],
                resources=["*"],
            )
        )

        # Lambda Layer for Python dependencies
        # This layer contains all third-party packages from lambda-requirements.txt
        # Note: For development, build this layer using Docker to ensure compatibility
        # For now, we'll use bundling with the Lambda function code
        # Uncomment below to create a separate layer:
        """
        dependencies_layer = lambda_.LayerVersion(
            self, "DependenciesLayer",
            code=lambda_.Code.from_asset(
                "lambda-layer",
                bundling={
                    "image": lambda_.Runtime.PYTHON_3_12.bundling_image,
                    "command": [
                        "bash", "-c",
                        "pip install -r requirements.txt -t /asset-output/python && "
                        "rm -rf /asset-output/python/*.dist-info"
                    ],
                }
            ),
            compatible_runtimes=[lambda_.Runtime.PYTHON_3_12],
            description="Python dependencies for Stretto Assessment Lambda functions",
        )
        """

        # Agent Orchestrator Lambda Function
        self.agent_function = lambda_.Function(
            self, "AgentOrchestratorFunction",
            function_name="stretto-assessment-agent-orchestrator",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=lambda_.Code.from_asset("../aws-lambda"),
            timeout=Duration.seconds(900),  # 15 minutes max
            memory_size=1024,  # MB
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            security_groups=[lambda_security_group],
            environment={
                "ENVIRONMENT": "development",
                "LOG_LEVEL": "INFO",
                "ANTHROPIC_API_KEY_SECRET": "stretto-assessment/anthropic-api-key",
                "DATABASE_SECRET_ARN": database.secret.secret_arn,
            },
        )
        
        # Grant Lambda permission to read database secret
        database.secret.grant_read(self.agent_function)

        # Tool Functions (individual Lambda functions for each tool)
        # These are deterministic operations that the agent can call
        # Note: In the current architecture, tools are called directly from agent_function
        # These separate Lambda functions are kept for future microservices architecture

        # Get Order Tool
        self.get_order_function = lambda_.Function(
            self, "GetOrderFunction",
            function_name="stretto-assessment-get-order",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="tools.get_order.handler",
            code=lambda_.Code.from_asset("../aws-lambda"),
            timeout=Duration.seconds(30),
            memory_size=256,
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            security_groups=[lambda_security_group],
            environment={
                "ENVIRONMENT": "development",
                "DATABASE_SECRET_ARN": database.secret.secret_arn,
            },
        )
        database.secret.grant_read(self.get_order_function)

        # List Orders Tool (NEW)
        self.list_orders_function = lambda_.Function(
            self, "ListOrdersFunction",
            function_name="stretto-assessment-list-orders",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="tools.list_orders.handler",
            code=lambda_.Code.from_asset("../aws-lambda"),
            timeout=Duration.seconds(30),
            memory_size=256,
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            security_groups=[lambda_security_group],
            environment={
                "ENVIRONMENT": "development",
                "DATABASE_SECRET_ARN": database.secret.secret_arn,
            },
        )
        database.secret.grant_read(self.list_orders_function)

        # Check Policy Tool
        self.check_policy_function = lambda_.Function(
            self, "CheckPolicyFunction",
            function_name="stretto-assessment-check-policy",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="tools.check_policy.handler",
            code=lambda_.Code.from_asset("../aws-lambda"),
            timeout=Duration.seconds(30),
            memory_size=256,
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            security_groups=[lambda_security_group],
            environment={
                "ENVIRONMENT": "development",
                "DATABASE_SECRET_ARN": database.secret.secret_arn,
            },
        )
        database.secret.grant_read(self.check_policy_function)

        # Check Inventory Tool
        self.check_inventory_function = lambda_.Function(
            self, "CheckInventoryFunction",
            function_name="stretto-assessment-check-inventory",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="tools.check_inventory.handler",
            code=lambda_.Code.from_asset("../aws-lambda"),
            timeout=Duration.seconds(30),
            memory_size=256,
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            security_groups=[lambda_security_group],
            environment={
                "ENVIRONMENT": "development",
                "DATABASE_SECRET_ARN": database.secret.secret_arn,
            },
        )
        database.secret.grant_read(self.check_inventory_function)

        # Modify Order Tool
        self.modify_order_function = lambda_.Function(
            self, "ModifyOrderFunction",
            function_name="stretto-assessment-modify-order",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="tools.modify_order.handler",
            code=lambda_.Code.from_asset("../aws-lambda"),
            timeout=Duration.seconds(60),
            memory_size=512,
            role=lambda_role,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            security_groups=[lambda_security_group],
            environment={
                "ENVIRONMENT": "development",
                "DATABASE_SECRET_ARN": database.secret.secret_arn,
            },
        )
        database.secret.grant_read(self.modify_order_function)

        # Outputs
        CfnOutput(
            self, "AgentFunctionArn",
            value=self.agent_function.function_arn,
            description="Agent orchestrator function ARN",
            export_name="StreettoAssessmentAgentFunctionArn",
        )

        CfnOutput(
            self, "AgentFunctionName",
            value=self.agent_function.function_name,
            description="Agent orchestrator function name",
        )
        
        CfnOutput(
            self, "ListOrdersFunctionArn",
            value=self.list_orders_function.function_arn,
            description="List orders tool function ARN",
        )

