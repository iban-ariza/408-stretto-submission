"""
Security Context Middleware

Extracts company_id from request headers and injects it into all tool calls.
This ensures that the LLM cannot override security context.

CRITICAL: This is the primary defense against cross-company data access.
"""

import json
import logging
from typing import Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class UnauthorizedException(Exception):
    """Raised when security context is invalid"""
    pass


def inject_security_context(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract company_id from request headers and create security context
    
    Args:
        event: API Gateway event
        
    Returns:
        Security context dict with:
        - company_id: int
        - user_id: str
        - timestamp: datetime
        
    Raises:
        UnauthorizedException: If company_id is missing or invalid
    """
    headers = event.get('headers', {})
    
    # Extract company_id from X-Company-ID header
    # In production, this would come from JWT token validation
    company_id_str = headers.get('X-Company-ID') or headers.get('x-company-id')
    
    if not company_id_str:
        logger.error(json.dumps({
            "event": "security_error",
            "reason": "missing_company_id",
            "headers": list(headers.keys())  # Log available headers for debugging
        }))
        raise UnauthorizedException("X-Company-ID header is required")
    
    try:
        company_id = int(company_id_str)
    except ValueError:
        logger.error(json.dumps({
            "event": "security_error",
            "reason": "invalid_company_id",
            "company_id_str": company_id_str
        }))
        raise UnauthorizedException("X-Company-ID must be an integer")
    
    # Extract user_id (optional for MVP)
    user_id_str = headers.get('X-User-ID', headers.get('x-user-id'))
    user_id = None
    if user_id_str:
        try:
            user_id = int(user_id_str)
        except ValueError:
            logger.warning(f"Invalid user_id format: {user_id_str}, using None")
    
    # Create security context
    context = {
        "company_id": company_id,
        "user_id": user_id,
        "timestamp": datetime.utcnow().isoformat(),
        "request_id": event.get('requestContext', {}).get('requestId', 'unknown')
    }
    
    logger.info(json.dumps({
        "event": "security_context_created",
        "company_id": company_id,
        "user_id": user_id,
        "request_id": context["request_id"]
    }))
    
    return context


def validate_jwt(token: str) -> Dict[str, Any]:
    """
    Validate JWT token and extract claims
    
    NOT IMPLEMENTED IN MVP - Using simple header-based auth
    
    In production, this would:
    1. Verify JWT signature
    2. Check expiration
    3. Extract company_id and user_id from claims
    4. Validate against session store
    
    Args:
        token: JWT token from Authorization header
        
    Returns:
        Claims dict with company_id and user_id
        
    Raises:
        UnauthorizedException: If token is invalid
    """
    raise NotImplementedError("JWT validation not implemented in MVP")


def extract_company_id_from_jwt(event: Dict[str, Any]) -> int:
    """
    Extract company_id from JWT token in Authorization header
    
    NOT IMPLEMENTED IN MVP - Using X-Company-ID header instead
    
    In production flow:
    1. Extract token from Authorization: Bearer <token>
    2. Validate JWT signature and expiration
    3. Extract company_id from claims
    4. Return company_id
    
    Args:
        event: API Gateway event
        
    Returns:
        company_id as integer
        
    Raises:
        UnauthorizedException: If token missing or invalid
    """
    headers = event.get('headers', {})
    auth_header = headers.get('Authorization', headers.get('authorization', ''))
    
    if not auth_header.startswith('Bearer '):
        raise UnauthorizedException("Bearer token required")
    
    token = auth_header[7:]  # Remove 'Bearer ' prefix
    
    # Validate and decode JWT
    claims = validate_jwt(token)
    
    return claims['company_id']

