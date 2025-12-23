"""
API Gateway Account Configuration Lambda
Sets the CloudWatch Logs role ARN in API Gateway account settings
"""
import json
import boto3
from urllib.request import Request, urlopen

apigateway = boto3.client('apigateway')


def send_response(event, context, response_status, response_data, physical_resource_id=None, reason=None):
    """
    Send response to CloudFormation custom resource.
    
    Since cfnresponse is not available in packaged Lambda functions,
    we implement the response mechanism manually.
    """
    response_url = event['ResponseURL']
    
    response_body = {
        'Status': response_status,
        'Reason': reason or f'See CloudWatch Log Stream: {context.log_stream_name}',
        'PhysicalResourceId': physical_resource_id or context.log_stream_name,
        'StackId': event['StackId'],
        'RequestId': event['RequestId'],
        'LogicalResourceId': event['LogicalResourceId'],
        'Data': response_data
    }
    
    json_response_body = json.dumps(response_body)
    
    print(f"Response body: {json_response_body}")
    
    headers = {
        'content-type': '',
        'content-length': str(len(json_response_body))
    }
    
    try:
        request = Request(response_url, data=json_response_body.encode('utf-8'), headers=headers, method='PUT')
        response = urlopen(request)
        print(f"Status code: {response.status}")
    except Exception as e:
        print(f"Failed to send response: {e}")


def handler(event, context):
    """
    CloudFormation custom resource handler for API Gateway account configuration.
    
    Sets the CloudWatch role ARN that API Gateway needs to push logs to CloudWatch.
    This is a one-time account-level configuration.
    
    Args:
        event: CloudFormation custom resource event
        context: Lambda context
    """
    print(f"Event: {json.dumps(event)}")
    
    SUCCESS = 'SUCCESS'
    FAILED = 'FAILED'
    
    try:
        request_type = event['RequestType']
        role_arn = event['ResourceProperties']['RoleArn']
        physical_resource_id = f"ApiGatewayAccount-{role_arn.split(':')[-1]}"
        
        if request_type in ['Create', 'Update']:
            # Set the CloudWatch role ARN in API Gateway account settings
            response = apigateway.update_account(
                patchOperations=[
                    {
                        'op': 'replace',
                        'path': '/cloudwatchRoleArn',
                        'value': role_arn
                    }
                ]
            )
            print(f"Updated API Gateway account with role: {role_arn}")
            print(f"Response: {json.dumps(response, default=str)}")
            
            send_response(
                event, 
                context, 
                SUCCESS, 
                {
                    'RoleArn': role_arn,
                    'Message': 'API Gateway account configured successfully'
                },
                physical_resource_id=physical_resource_id,
                reason='API Gateway account configured successfully'
            )
        
        elif request_type == 'Delete':
            # On delete, we don't remove the role as it might be used by other APIs
            print("Delete request - leaving API Gateway account settings unchanged")
            send_response(
                event, 
                context, 
                SUCCESS, 
                {
                    'Message': 'API Gateway account settings preserved'
                },
                physical_resource_id=physical_resource_id,
                reason='API Gateway account settings preserved on delete'
            )
        
        else:
            print(f"Unknown request type: {request_type}")
            send_response(
                event, 
                context, 
                SUCCESS, 
                {},
                physical_resource_id=physical_resource_id
            )
            
    except Exception as e:
        error_message = f"Error configuring API Gateway account: {str(e)}"
        print(error_message)
        import traceback
        traceback.print_exc()
        
        send_response(
            event, 
            context, 
            FAILED, 
            {
                'Error': str(e),
                'Message': error_message
            },
            physical_resource_id=physical_resource_id if 'physical_resource_id' in locals() else None,
            reason=error_message
        )

