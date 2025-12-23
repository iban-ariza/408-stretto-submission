from aws_cdk import (
    Stack,
    CustomResource,
    aws_iam as iam,
    aws_lambda as lambda_,
    Duration,
    custom_resources as cr,
)
from constructs import Construct
import json

class ApiGatewayCloudWatchRoleStack(Stack):
    """
    API Gateway CloudWatch Role Stack
    
    Sets up the IAM role that API Gateway needs to write logs to CloudWatch.
    This is a one-time account-level configuration.
    
    This stack should be deployed BEFORE the ApiStack.
    """

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Create IAM role for API Gateway to push logs to CloudWatch
        api_gateway_cloudwatch_role = iam.Role(
            self, "ApiGatewayCloudWatchLogsRole",
            assumed_by=iam.ServicePrincipal("apigateway.amazonaws.com"),
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AmazonAPIGatewayPushToCloudWatchLogs"
                )
            ],
            description="Role for API Gateway to push logs to CloudWatch",
        )

        # Create Lambda function that will set the API Gateway account settings
        set_account_role_lambda = lambda_.Function(
            self, "SetApiGatewayAccountRole",
            runtime=lambda_.Runtime.PYTHON_3_12,
            handler="apigateway_account_config.handler",
            code=lambda_.Code.from_asset("../aws-lambda"),
            timeout=Duration.seconds(30),
            description="Sets API Gateway account CloudWatch role",
        )

        # Grant Lambda permission to update API Gateway account settings
        set_account_role_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "apigateway:GET",
                    "apigateway:PATCH",
                    "apigateway:UpdateAccount",
                ],
                resources=["*"],  # Account settings are account-level, not resource-specific
            )
        )
        
        # Grant Lambda permission to pass the CloudWatch role to API Gateway
        set_account_role_lambda.add_to_role_policy(
            iam.PolicyStatement(
                actions=["iam:PassRole"],
                resources=[api_gateway_cloudwatch_role.role_arn],
                conditions={
                    "StringEquals": {
                        "iam:PassedToService": "apigateway.amazonaws.com"
                    }
                }
            )
        )

        # Create custom resource that triggers the Lambda
        custom_resource_provider = cr.Provider(
            self, "ApiGatewayAccountProvider",
            on_event_handler=set_account_role_lambda,
        )

        api_gateway_account_config = CustomResource(
            self, "ApiGatewayAccountConfig",
            service_token=custom_resource_provider.service_token,
            properties={
                'RoleArn': api_gateway_cloudwatch_role.role_arn,
                'Version': '2',  # Increment to force update
            },
        )

        # Store the role ARN for reference
        self.cloudwatch_role = api_gateway_cloudwatch_role
        self.cloudwatch_role_arn = api_gateway_cloudwatch_role.role_arn

