"""
Agent Orchestrator Lambda Function
Main handler for LangGraph-based agent orchestration
"""

import json
import logging
from src.agent.graph import run_agent
from src.middleware.context import inject_security_context, UnauthorizedException

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(name)s - %(message)s'
)
logger = logging.getLogger(__name__)


def handler(event, context):
    """
    Main handler for agent orchestrator
    
    This Lambda is invoked by the API handler Lambda.
    It runs the agent loop and returns the final response.
    
    Args:
        event: Contains message and security context
        context: Lambda context
        
    Returns:
        Response with statusCode and body containing agent response
    """
    try:
        logger.info(f"Agent orchestrator invoked")
        
        # Parse input
        body = json.loads(event.get('body', '{}'))
        message = body.get('message', '')
        security_context = body.get('context', {})
        
        if not message:
            return {
                'statusCode': 400,
                'body': json.dumps({
                    'error': 'message is required'
                })
            }
        
        if not security_context.get('company_id'):
            return {
                'statusCode': 401,
                'body': json.dumps({
                    'error': 'security context missing company_id'
                })
            }
        
        logger.info(json.dumps({
            "event": "agent_invocation",
            "company_id": security_context.get('company_id'),
            "message_length": len(message)
        }))
        
        # Run agent
        result = run_agent(message, security_context)
        
        logger.info(json.dumps({
            "event": "agent_response",
            "company_id": security_context.get('company_id'),
            "tool_trace": result.get('tool_trace', []),
            "duration_ms": result.get('duration_ms', 0)
        }))
        
    return {
        'statusCode': 200,
            'body': json.dumps({
                'response': result['response'],
                'tool_trace': result['tool_trace'],
                'duration_ms': result.get('duration_ms', 0)
            })
        }
        
    except Exception as e:
        logger.error(f"Agent orchestrator error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Internal server error',
                'details': str(e)
            })
        }
