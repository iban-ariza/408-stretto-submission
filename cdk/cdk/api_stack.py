from aws_cdk import (
    Stack,
    Duration,
    CfnOutput,
    aws_apigateway as apigateway,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_ec2,
    aws_logs as logs,
    RemovalPolicy,
)
from constructs import Construct

class ApiStack(Stack):
    """
    API Stack for Stretto Assessment
    
    Creates:
    - API Gateway REST API
    - /chat endpoint with POST method
    - Integration with Agent Lambda function
    - CORS configuration
    - API Gateway logging
    """

    def __init__(
        self, 
        scope: Construct, 
        construct_id: str, 
        database,
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Store reference to database stack
        self.database = database

        # Create API Gateway REST API
        self.api = apigateway.RestApi(
            self, "StreettoAssessmentApi",
            rest_api_name="Stretto Assessment API",
            description="API for AI Agent Order Management System",
            deploy_options=apigateway.StageOptions(
                stage_name="dev",
                logging_level=apigateway.MethodLoggingLevel.INFO,
                data_trace_enabled=True,
                metrics_enabled=True,
            ),
            default_cors_preflight_options=apigateway.CorsOptions(
                allow_origins=apigateway.Cors.ALL_ORIGINS,  # In production, restrict this
                allow_methods=apigateway.Cors.ALL_METHODS,
                allow_headers=[
                    "Content-Type",
                    "X-Amz-Date",
                    "Authorization",
                    "X-Api-Key",
                    "X-Amz-Security-Token",
                ],
            ),
        )

        # Import VPC and security group from database stack
        vpc = database.vpc
        
        # Create security group for API handler Lambda
        api_lambda_sg = aws_ec2.SecurityGroup(
            self, "ApiLambdaSecurityGroup",
            vpc=vpc,
            description="Security group for API handler Lambda",
            allow_all_outbound=True,
        )
        
        # Create Lambda function for API handler
        api_handler = lambda_.Function(
            self, "ApiHandlerFunction",
            function_name="stretto-assessment-api-handler",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="api.handler",
            code=lambda_.Code.from_asset("../aws-lambda"),
            timeout=Duration.seconds(120),  # Increased for agent processing
            memory_size=512,
            vpc=vpc,
            vpc_subnets=aws_ec2.SubnetSelection(
                subnet_type=aws_ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            security_groups=[api_lambda_sg],
            environment={
                "ENVIRONMENT": "development",
                "DATABASE_SECRET_ARN": database.database.secret.secret_arn,
                "ANTHROPIC_API_KEY_SECRET": "stretto-assessment/anthropic-api-key",
            },
        )

        # Grant Lambda permission to access database secret
        database.database.secret.grant_read(api_handler)
        
        # Grant Lambda permission to access Anthropic API key secret
        api_handler.add_to_role_policy(
            iam.PolicyStatement(
                actions=["secretsmanager:GetSecretValue"],
                resources=[
                    f"arn:aws:secretsmanager:{self.region}:{self.account}:secret:stretto-assessment/anthropic-api-key*"
                ],
            )
        )

        # Create /chat resource
        chat_resource = self.api.root.add_resource("chat")

        # Add POST method to /chat
        chat_integration = apigateway.LambdaIntegration(
            api_handler,
            request_templates={
                "application/json": '{"statusCode": "200"}'
            },
        )

        chat_resource.add_method(
            "POST",
            chat_integration,
            method_responses=[
                apigateway.MethodResponse(
                    status_code="200",
                    response_models={
                        "application/json": apigateway.Model.EMPTY_MODEL,
                    },
                ),
                apigateway.MethodResponse(
                    status_code="400",
                    response_models={
                        "application/json": apigateway.Model.ERROR_MODEL,
                    },
                ),
                apigateway.MethodResponse(
                    status_code="500",
                    response_models={
                        "application/json": apigateway.Model.ERROR_MODEL,
                    },
                ),
            ],
        )

        # Create /health endpoint for health checks
        health_resource = self.api.root.add_resource("health")
        
        health_handler = lambda_.Function(
            self, "HealthCheckFunction",
            function_name="stretto-assessment-health-check",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="index.handler",
            code=lambda_.Code.from_inline(
                """
def handler(event, context):
    return {
        'statusCode': 200,
        'body': '{"status": "healthy", "service": "stretto-assessment-api"}'
    }
"""
            ),
            timeout=Duration.seconds(10),
            memory_size=128,
        )

        health_integration = apigateway.LambdaIntegration(health_handler)
        health_resource.add_method("GET", health_integration)

        # Create API Key and Usage Plan (optional, for rate limiting)
        api_key = self.api.add_api_key(
            "ApiKey",
            api_key_name="stretto-assessment-api-key",
        )

        usage_plan = self.api.add_usage_plan(
            "UsagePlan",
            name="Stretto Assessment Usage Plan",
            throttle=apigateway.ThrottleSettings(
                rate_limit=100,  # requests per second
                burst_limit=200,  # burst capacity
            ),
            quota=apigateway.QuotaSettings(
                limit=10000,  # requests per day
                period=apigateway.Period.DAY,
            ),
        )

        usage_plan.add_api_key(api_key)
        usage_plan.add_api_stage(
            stage=self.api.deployment_stage,
        )

        # Outputs
        CfnOutput(
            self, "ApiEndpoint",
            value=self.api.url,
            description="API Gateway endpoint URL",
            export_name="StreettoAssessmentApiEndpoint",
        )

        CfnOutput(
            self, "ApiId",
            value=self.api.rest_api_id,
            description="API Gateway ID",
        )

        CfnOutput(
            self, "ApiKeyId",
            value=api_key.key_id,
            description="API Key ID",
        )

        CfnOutput(
            self, "ChatEndpoint",
            value=f"{self.api.url}chat",
            description="Chat endpoint URL",
        )

        CfnOutput(
            self, "HealthEndpoint",
            value=f"{self.api.url}health",
            description="Health check endpoint URL",
        )

