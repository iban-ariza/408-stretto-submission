"""
Tool: list_orders
Retrieves all orders for the current company

This tool allows users to see all their orders with basic information.
Useful for discovering order IDs and getting an overview of all orders.
"""

import json
import logging
from typing import Dict, Any, List
from datetime import datetime

from src.db.connection import get_db_session
from src.db.models import Order, OrderItem, OrderStatus

logger = logging.getLogger(__name__)


def list_orders_tool(context: Dict[str, Any]) -> Dict[str, Any]:
    """
    List all orders for the current company
    
    Args:
        context: Security context with company_id
        
    Returns:
        {
            "success": bool,
            "orders": List[{
                "order_id": int,
                "status": str,
                "created_at": str,
                "item_count": int,
                "items_summary": str  # e.g., "20 medium shirts, 10 large hoodies"
            }],
            "total_orders": int
        }
    """
    company_id = context["company_id"]
    
    logger.info(json.dumps({
        "event": "tool_call",
        "tool": "list_orders",
        "company_id": company_id
    }))
    
    try:
        with get_db_session() as db:
            # Query all orders for this company
            orders = db.query(Order).filter(
                Order.company_id == company_id
            ).order_by(Order.created_at.desc()).all()
            
            if not orders:
                logger.info(json.dumps({
                    "event": "list_orders_empty",
                    "company_id": company_id
                }))
                return {
                    "success": True,
                    "orders": [],
                    "total_orders": 0,
                    "message": "No orders found for your company"
                }
            
            # Build order summaries
            order_list = []
            for order in orders:
                # Get items for this order
                items = db.query(OrderItem).filter(
                    OrderItem.order_id == order.id
                ).all()
                
                # Create items summary
                items_summary_parts = []
                for item in items:
                    items_summary_parts.append(f"{item.quantity} {item.size} {item.product}{'s' if item.quantity > 1 else ''}")
                items_summary = ", ".join(items_summary_parts)
                
                order_list.append({
                    "order_id": order.id,
                    "status": order.status.value,
                    "created_at": order.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "item_count": len(items),
                    "items_summary": items_summary
                })
            
            logger.info(json.dumps({
                "event": "list_orders_success",
                "company_id": company_id,
                "order_count": len(order_list)
            }))
            
            return {
                "success": True,
                "orders": order_list,
                "total_orders": len(order_list)
            }
            
    except Exception as e:
        logger.error(json.dumps({
            "event": "list_orders_error",
            "company_id": company_id,
            "error": str(e)
        }), exc_info=True)
        
        return {
            "success": False,
            "error": f"Failed to retrieve orders: {str(e)}",
            "orders": [],
            "total_orders": 0
        }


# Lambda handler for API Gateway (future AWS deployment)
def handler(event, context):
    """AWS Lambda handler for list_orders API endpoint"""
    try:
        # Extract security context from event
        company_id = event.get('requestContext', {}).get('authorizer', {}).get('company_id')
        
        if not company_id:
            return {
                'statusCode': 401,
                'body': json.dumps({'error': 'Unauthorized - missing company_id'})
            }
        
        # Call tool
        result = list_orders_tool({"company_id": company_id})
        
        return {
            'statusCode': 200 if result['success'] else 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(result)
        }
        
    except Exception as e:
        logger.error(f"Lambda handler error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

