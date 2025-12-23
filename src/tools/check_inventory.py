"""
Tool: check_inventory
Verifies product availability with rich metadata

Returns contextual information even when stock is insufficient:
- Current stock levels
- Next restock date
- Suggestions for alternatives
"""

import json
import logging
from typing import Dict, Any

from src.db.connection import get_db_session
from src.db.models import Inventory

logger = logging.getLogger(__name__)


def check_inventory_tool(product: str, size: str, quantity: int, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Check if requested quantity is available in inventory
    
    Args:
        product: Product type (shirt, hoodie, hat)
        size: Size (S, M, L, XL)
        quantity: Requested quantity
        context: Security context (for logging)
        
    Returns:
        {
            "available": bool,
            "requested": int,
            "current_stock": int,
            "next_restock": str | None,
            "suggestion": str | None
        }
    """
    company_id = context.get("company_id", "unknown")
    
    logger.info(json.dumps({
        "event": "tool_call",
        "tool": "check_inventory",
        "product": product,
        "size": size,
        "quantity": quantity,
        "company_id": company_id
    }))
    
    try:
        with get_db_session() as db:
            # Query inventory for product + size
            inventory = db.query(Inventory).filter(
                Inventory.product == product.lower(),
                Inventory.size == size.upper()
            ).first()
            
            if not inventory:
                # Product/size combination doesn't exist
                logger.warning(json.dumps({
                    "event": "inventory_not_found",
                    "product": product,
                    "size": size
                }))
                
                return {
                    "available": False,
                    "requested": quantity,
                    "current_stock": 0,
                    "next_restock": None,
                    "suggestion": f"We don't currently stock {product} in size {size}. Please check available sizes."
                }
            
            # Check if requested quantity is available
            available = inventory.available_quantity >= quantity
            
            if available:
                logger.info(json.dumps({
                    "event": "inventory_check",
                    "product": product,
                    "size": size,
                    "requested": quantity,
                    "available": inventory.available_quantity,
                    "result": "sufficient"
                }))
                
                return {
                    "available": True,
                    "requested": quantity,
                    "current_stock": inventory.available_quantity,
                    "next_restock": inventory.next_restock.isoformat() if inventory.next_restock else None,
                    "suggestion": None
                }
            else:
                # Insufficient stock - provide helpful metadata
                suggestion = None
                if inventory.available_quantity > 0:
                    suggestion = f"We can fulfill {inventory.available_quantity} {product}(s) in size {size} immediately."
                    if inventory.next_restock:
                        suggestion += f" Additional stock arrives on {inventory.next_restock.isoformat()}."
                elif inventory.next_restock:
                    suggestion = f"This item is currently out of stock. Next restock: {inventory.next_restock.isoformat()}."
                else:
                    suggestion = f"This item is currently out of stock with no restock date scheduled."
                
                logger.warning(json.dumps({
                    "event": "inventory_check",
                    "product": product,
                    "size": size,
                    "requested": quantity,
                    "available": inventory.available_quantity,
                    "result": "insufficient"
                }))
                
                return {
                    "available": False,
                    "requested": quantity,
                    "current_stock": inventory.available_quantity,
                    "next_restock": inventory.next_restock.isoformat() if inventory.next_restock else None,
                    "suggestion": suggestion
                }
                
    except Exception as e:
        logger.error(json.dumps({
            "event": "tool_error",
            "tool": "check_inventory",
            "product": product,
            "size": size,
            "quantity": quantity,
            "error": str(e)
        }))
        
        return {
            "available": False,
            "requested": quantity,
            "current_stock": 0,
            "next_restock": None,
            "suggestion": f"Error checking inventory: {str(e)}"
        }


def handler(event, context):
    """
    Lambda handler for check_inventory tool
    
    Args:
        event: Contains product, size, quantity, and security context
        context: Lambda context
        
    Returns:
        Inventory availability with metadata
    """
    try:
        # Parse input
        body = json.loads(event.get('body', '{}'))
        product = body.get('product')
        size = body.get('size')
        quantity = body.get('quantity')
        security_context = body.get('context', {})
        
        if not product:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'product is required'})
            }
        
        if not size:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'size is required'})
            }
        
        if not quantity or quantity <= 0:
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'quantity must be a positive integer'})
            }
        
        # Call tool logic
        result = check_inventory_tool(product, size, quantity, security_context)
        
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
