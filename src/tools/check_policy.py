"""
Tool: check_policy
Validates if an action is allowed based on order status

Policy Rules Matrix:
| Action       | CREATED | APPROVED | IN_PRODUCTION | SHIPPED |
|--------------|---------|----------|---------------|---------|
| change_size  | ✅       | ✅        | ❌             | ❌       |
| add_items    | ✅       | ✅        | ❌             | ❌       |
| cancel       | ✅       | ❌        | ❌             | ❌       |
| change_addr  | ✅       | ✅        | ✅             | ❌       |
"""

import json
import logging
from typing import Dict, Any, List

from src.db.connection import get_db_session
from src.db.models import Order, OrderStatus

logger = logging.getLogger(__name__)


# Policy rules matrix
POLICY_RULES = {
    OrderStatus.CREATED: {
        "change_size": True,
        "add_items": True,
        "cancel": True,
        "change_addr": True,
    },
    OrderStatus.APPROVED: {
        "change_size": True,
        "add_items": True,
        "cancel": False,
        "change_addr": True,
    },
    OrderStatus.IN_PRODUCTION: {
        "change_size": False,
        "add_items": False,
        "cancel": False,
        "change_addr": True,
    },
    OrderStatus.SHIPPED: {
        "change_size": False,
        "add_items": False,
        "cancel": False,
        "change_addr": False,
    },
}

# Helpful alternative messages when action is blocked
POLICY_ALTERNATIVES = {
    (OrderStatus.APPROVED, "cancel"): [
        "You can request expedited cancellation by contacting our support team",
        "If the order hasn't entered production yet, we may be able to help"
    ],
    (OrderStatus.IN_PRODUCTION, "change_size"): [
        "Once production completes, you can place a new order with the correct sizes",
        "Contact support if this is urgent - we may be able to adjust the production queue"
    ],
    (OrderStatus.IN_PRODUCTION, "add_items"): [
        "You can place a separate order for additional items",
        "We can combine shipping if both orders are ready at the same time"
    ],
    (OrderStatus.SHIPPED, "cancel"): [
        "You can arrange a return once the order arrives",
        "Refunds are processed within 5-7 business days of receiving the return"
    ],
    (OrderStatus.SHIPPED, "change_size"): [
        "You can return the items and place a new order with the correct sizes",
        "We offer free return shipping for size exchanges"
    ],
}


def check_policy_tool(order_id: int, action: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Check if a proposed action is allowed based on order status
    
    Args:
        order_id: Order ID to check
        action: Action to validate (change_size, add_items, cancel, change_addr)
        context: Security context with company_id
        
    Returns:
        {
            "allowed": bool,
            "reason": str,
            "alternatives": List[str] (if blocked)
        }
    """
    company_id = context["company_id"]
    
    logger.info(json.dumps({
        "event": "tool_call",
        "tool": "check_policy",
        "order_id": order_id,
        "action": action,
        "company_id": company_id
    }))
    
    try:
        with get_db_session() as db:
            # Get order with company_id filter (security)
            order = db.query(Order).filter(
                Order.id == order_id,
                Order.company_id == company_id
            ).first()
            
            if not order:
                return {
                    "allowed": False,
                    "reason": f"Order #{order_id} not found",
                    "alternatives": []
                }
            
            # Get policy rule for this status + action combination
            status_rules = POLICY_RULES.get(order.status, {})
            allowed = status_rules.get(action, False)
            
            if allowed:
                logger.info(json.dumps({
                    "event": "policy_check",
                    "order_id": order_id,
                    "action": action,
                    "status": order.status.value,
                    "result": "allowed"
                }))
                
                return {
                    "allowed": True,
                    "reason": f"Order #{order_id} is in {order.status.value} state. Action '{action}' is permitted.",
                    "alternatives": []
                }
            else:
                # Action blocked - provide helpful alternatives
                alternatives = POLICY_ALTERNATIVES.get((order.status, action), [
                    "Please contact our support team for assistance with this change"
                ])
                
                logger.warning(json.dumps({
                    "event": "policy_check",
                    "order_id": order_id,
                    "action": action,
                    "status": order.status.value,
                    "result": "blocked"
                }))
                
                return {
                    "allowed": False,
                    "reason": f"Order #{order_id} has status {order.status.value}. Changes of type '{action}' are not allowed at this stage.",
                    "alternatives": alternatives
                }
                
    except Exception as e:
        logger.error(json.dumps({
            "event": "tool_error",
            "tool": "check_policy",
            "order_id": order_id,
            "action": action,
            "error": str(e)
        }))
        
        return {
            "allowed": False,
            "reason": f"Error checking policy: {str(e)}",
            "alternatives": []
        }


def handler(event, context):
    """
    Lambda handler for check_policy tool
    
    Args:
        event: Contains order_id, action, and security context
        context: Lambda context
        
    Returns:
        Policy decision
    """
    try:
        # Parse input
        body = json.loads(event.get('body', '{}'))
        order_id = body.get('order_id')
        action = body.get('action')
        security_context = body.get('context', {})
        
        if not order_id:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'order_id is required'})
            }
        
        if not action:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'action is required'})
            }
        
        if not security_context.get('company_id'):
            return {
                'statusCode': 401,
                'body': json.dumps({'error': 'company_id missing in security context'})
            }
        
        # Call tool logic
        result = check_policy_tool(order_id, action, security_context)
        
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
