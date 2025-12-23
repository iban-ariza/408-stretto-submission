"""
Tool: modify_order
Executes approved order changes with audit trail

CRITICAL: This tool should ONLY be called after:
1. get_order verified ownership
2. check_policy returned allowed=true
3. check_inventory returned available=true (if adding items)

All changes are transactional (rollback on error)
All changes are logged to audit trail with full context
"""

import json
import logging
from typing import Dict, Any, List
from datetime import datetime

from src.db.connection import get_db_session
from src.db.models import Order, OrderItem, OrderChangeAudit, OrderStatus, Inventory

logger = logging.getLogger(__name__)


def modify_order_tool(
    order_id: int,
    changes: Dict[str, Any],
    user_input: str,
    tool_trace: List[str],
    context: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Execute an approved order change with full audit trail
    
    Args:
        order_id: Order ID to modify
        changes: Dictionary of changes to apply
        user_input: Original user message (for audit)
        tool_trace: List of tools called leading to this mutation
        context: Security context with company_id
        
    Returns:
        {
            "success": bool,
            "order_id": int,
            "updated_items": List[dict],
            "audit_log_id": int
        }
    """
    company_id = context["company_id"]
    
    logger.info(json.dumps({
        "event": "tool_call",
        "tool": "modify_order",
        "order_id": order_id,
        "company_id": company_id,
        "changes": changes
    }))
    
    try:
        with get_db_session() as db:
            # BEGIN TRANSACTION (automatic with context manager)
            
            # 1. Verify order ownership (security check)
            order = db.query(Order).filter(
                Order.id == order_id,
                Order.company_id == company_id
            ).first()
            
            if not order:
                logger.error(json.dumps({
                    "event": "modify_order_failed",
                    "reason": "order_not_found",
                    "order_id": order_id,
                    "company_id": company_id
                }))
                return {
                    "success": False,
                    "error": f"Order #{order_id} not found or access denied"
                }
            
            # 2. Apply changes based on action type
            action = changes.get("action")
            
            if action == "change_size":
                # Change size of specific items
                from_size = changes.get("from_size")
                to_size = changes.get("to_size") or changes.get("new_size")  # Support both formats
                quantity = changes.get("quantity", None)  # Optional: specific quantity
                
                # If from_size not specified, change ALL items
                if from_size:
                    items_to_update = db.query(OrderItem).filter(
                        OrderItem.order_id == order_id,
                        OrderItem.size == from_size
                    ).all()
                else:
                    # Change all items to new size
                    items_to_update = db.query(OrderItem).filter(
                        OrderItem.order_id == order_id
                    ).all()
                
                for item in items_to_update:
                    old_size = item.size
                    item.size = to_size
                    logger.info(f"Changed item {item.id} from {old_size} to {to_size}")
                
                logger.info(f"Changed {len(items_to_update)} item(s) to size {to_size}")
            
            elif action == "add_items":
                # Add new items to order
                product = changes.get("product")
                size = changes.get("size")
                quantity = changes.get("quantity")
                
                # Check if item already exists - if so, increase quantity
                existing_item = db.query(OrderItem).filter(
                    OrderItem.order_id == order_id,
                    OrderItem.product == product,
                    OrderItem.size == size
                ).first()
                
                if existing_item:
                    existing_item.quantity += quantity
                    logger.info(f"Increased {product} (size {size}) quantity by {quantity}")
                else:
                    new_item = OrderItem(
                        order_id=order_id,
                        product=product,
                        size=size,
                        quantity=quantity
                    )
                    db.add(new_item)
                    logger.info(f"Added new item: {product} (size {size}) x{quantity}")
            
            elif action == "cancel":
                # Cancel order by changing status to CANCELLED
                old_status = order.status
                order.status = OrderStatus.CANCELLED
                logger.info(f"Order #{order_id} status changed from {old_status} to CANCELLED")
                
                # Return inventory back to available pool
                order_items = db.query(OrderItem).filter(OrderItem.order_id == order_id).all()
                for item in order_items:
                    inventory = db.query(Inventory).filter(
                        Inventory.product == item.product,
                        Inventory.size == item.size
                    ).first()
                    
                    if inventory:
                        old_quantity = inventory.available_quantity
                        inventory.available_quantity += item.quantity
                        logger.info(
                            f"Returned {item.quantity} {item.product} (size {item.size}) "
                            f"to inventory: {old_quantity} -> {inventory.available_quantity}"
                        )
                    else:
                        logger.warning(
                            f"Inventory not found for {item.product} (size {item.size}) "
                            f"when cancelling order #{order_id}"
                        )
            
            elif action == "change_addr":
                # Address changes would update a separate address table
                # Not implemented in MVP (no address table in schema)
                logger.info(f"Address change for order #{order_id} requested")
            
            else:
                return {
                    "success": False,
                    "error": f"Unknown action: {action}"
                }
            
            # 3. Create audit log entry
            audit_entry = OrderChangeAudit(
                order_id=order_id,
                company_id=company_id,
                action=action,
                user_input=user_input,
                tool_trace=tool_trace,  # JSON array of tool names
                timestamp=datetime.utcnow()
            )
            db.add(audit_entry)
            db.flush()  # Get audit_log_id before commit
            
            audit_log_id = audit_entry.id
            
            # 4. COMMIT TRANSACTION (automatic at end of context manager)
            db.commit()
            
            # 5. Return updated order summary
            updated_items = db.query(OrderItem).filter(
                OrderItem.order_id == order_id
            ).all()
            
            logger.info(json.dumps({
                "event": "modify_order_success",
                "order_id": order_id,
                "company_id": company_id,
                "action": action,
                "audit_log_id": audit_log_id
            }))
            
            return {
                "success": True,
                "order_id": order_id,
                "updated_items": [
                    {
                        "id": item.id,
                        "product": item.product,
                        "size": item.size,
                        "quantity": item.quantity
                    }
                    for item in updated_items
                ],
                "audit_log_id": audit_log_id
            }
            
    except Exception as e:
        # ROLLBACK TRANSACTION (automatic on exception)
        logger.error(json.dumps({
            "event": "modify_order_error",
            "order_id": order_id,
            "company_id": company_id,
            "error": str(e)
        }))
        
        return {
            "success": False,
            "error": f"Failed to modify order: {str(e)}"
        }


def handler(event, context):
    """
    Lambda handler for modify_order tool
    
    Args:
        event: Contains order_id, changes, user_input, tool_trace, and security context
        context: Lambda context
        
    Returns:
        Success confirmation with updated order summary
    """
    try:
        # Parse input
        body = json.loads(event.get('body', '{}'))
        order_id = body.get('order_id')
        changes = body.get('changes', {})
        user_input = body.get('user_input', '')
        tool_trace = body.get('tool_trace', [])
        security_context = body.get('context', {})
        
        if not order_id:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'order_id is required'})
            }
        
        if not changes:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'changes are required'})
            }
        
        if not security_context.get('company_id'):
            return {
                'statusCode': 401,
                'body': json.dumps({'error': 'company_id missing in security context'})
            }
        
        # Call tool logic
        result = modify_order_tool(order_id, changes, user_input, tool_trace, security_context)
        
        # Return result
        if not result.get('success'):
            return {
                'statusCode': 500,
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
