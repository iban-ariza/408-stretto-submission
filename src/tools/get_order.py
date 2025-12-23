"""
Tool: get_order
Retrieves order details with company-scoped security

Security: CRITICAL - All queries MUST include WHERE company_id = ?
This prevents cross-company data access (Confused Deputy problem)
"""

import json
import logging
from typing import Dict, Any

from src.db.connection import get_db_session
from src.db.models import Order, OrderItem, OrderSchema

logger = logging.getLogger(__name__)


def get_order_tool(order_id: int, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Retrieve order details with company_id filter (security)
    
    Args:
        order_id: Order ID to retrieve
        context: Security context with company_id (from middleware)
        
    Returns:
        Order details OR contextual error
    """
    company_id = context["company_id"]
    
    logger.info(json.dumps({
        "event": "tool_call",
        "tool": "get_order",
        "order_id": order_id,
        "company_id": company_id
    }))
    
    try:
        with get_db_session() as db:
            # SECURITY: Query includes company_id filter
            order = db.query(Order).filter(
                Order.id == order_id,
                Order.company_id == company_id
            ).first()
            
            if not order:
                # Security filter prevented access OR order doesn't exist
                logger.warning(json.dumps({
                    "event": "order_not_found",
                    "order_id": order_id,
                    "company_id": company_id
                }))
                
                return {
                    "error": f"Order #{order_id} not found in your account",
                    "suggestion": "Please verify the order number",
                    "available_action": "You can list your recent orders to find the correct order ID"
                }
            
            # Serialize order with items
            order_schema = OrderSchema.model_validate(order)
            
            logger.info(json.dumps({
                "event": "tool_result",
                "tool": "get_order",
                "order_id": order_id,
                "company_id": company_id,
                "status": order.status.value,
                "result": "success"
            }))
            
            return {
                "order_id": order_schema.id,
                "company_id": order_schema.company_id,
                "status": order_schema.status.value,
                "items": [
                    {
                        "id": item.id,
                        "product": item.product,
                        "size": item.size,
                        "quantity": item.quantity
                    }
                    for item in order_schema.items
                ],
                "created_at": order_schema.created_at.isoformat()
            }
            
    except Exception as e:
        logger.error(json.dumps({
            "event": "tool_error",
            "tool": "get_order",
            "order_id": order_id,
            "company_id": company_id,
            "error": str(e)
        }))
        
        return {
            "error": "Failed to retrieve order",
            "details": str(e)
        }


def handler(event, context):
    """
    Lambda handler for get_order tool
    
    Args:
        event: Contains order_id and security context
        context: Lambda context
        
    Returns:
        Order details or error message
    """
    try:
        # Parse input
        body = json.loads(event.get('body', '{}'))
        order_id = body.get('order_id')
        security_context = body.get('context', {})
        
        if not order_id:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'order_id is required'})
            }
        
        if not security_context.get('company_id'):
            return {
                'statusCode': 401,
                'body': json.dumps({'error': 'company_id missing in security context'})
            }
        
        # Call tool logic
        result = get_order_tool(order_id, security_context)
        
        # Return result
        if 'error' in result:
            status_code = 404 if "not found" in result['error'] else 500
            return {
                'statusCode': status_code,
                'body': json.dumps(result)
            }
        
        return {
            'statusCode': 200,
            'body': json.dumps(result)
        }
        
    except Exception as e:
        logger.error(f"Handler error: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
