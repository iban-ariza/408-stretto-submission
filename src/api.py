"""
API Handler Lambda Function
Handles /chat endpoint requests
"""

import json
import logging
import os
from src.agent.graph import run_agent
from src.middleware.context import inject_security_context, UnauthorizedException

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(name)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global flag to track if DB has been initialized
_db_initialized = False


def ensure_database_initialized():
    """
    Ensure database tables exist, create them if they don't.
    This runs once per Lambda container lifecycle.
    """
    global _db_initialized
    
    if _db_initialized:
        return
    
    try:
        from src.db.connection import init_db, health_check
        from src.db.seed import seed_data
        from sqlalchemy import text, inspect
        from src.db.connection import get_engine
        
        logger.info("Checking database initialization...")
        
        # Check if tables exist
        engine = get_engine()
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        if not tables or 'orders' not in tables:
            logger.info("Database tables not found, initializing...")
            init_db()
            logger.info("✅ Tables created")
            
            # Check if data exists
            with engine.connect() as conn:
                result = conn.execute(text("SELECT COUNT(*) FROM orders"))
                count = result.scalar()
                
                if count == 0:
                    logger.info("Seeding initial data...")
                    seed_data()
                    logger.info("✅ Data seeded")
        
        _db_initialized = True
        logger.info("✅ Database ready")
        
    except Exception as e:
        logger.warning(f"Database initialization check failed: {e}")
        # Don't fail the request, just log the warning
        # The actual database operation will fail with a proper error


def handler(event, context):
    """
    API Gateway handler for /chat endpoint
    
    Flow:
    1. Ensure database is initialized
    2. Extract security context from headers
    3. Parse request body
    4. Invoke agent orchestrator
    5. Return response with structured logging
    
    Args:
        event: API Gateway event with headers and body
        context: Lambda context
        
    Returns:
        Response with statusCode and body
    """
    try:
        # Ensure database tables exist (runs once per container)
        ensure_database_initialized()
        
        logger.info("Chat API handler invoked")
        
        # 1. Extract security context from headers
        try:
            security_context = inject_security_context(event)
        except UnauthorizedException as e:
            logger.warning(f"Unauthorized request: {e}")
            return {
                'statusCode': 401,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                },
                'body': json.dumps({
                    'error': 'Unauthorized',
                    'message': str(e)
                })
            }
        
        # 2. Parse request body
        body = json.loads(event.get('body', '{}'))
        message = body.get('message', '')
        
        if not message:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                },
                'body': json.dumps({
                    'error': 'Bad Request',
                    'message': 'message field is required'
                })
            }
        
        logger.info(json.dumps({
            "event": "chat_request",
            "company_id": security_context['company_id'],
            "user_id": security_context['user_id'],
            "message_length": len(message),
            "request_id": security_context.get('request_id')
        }))
        
        # 3. Invoke agent orchestrator
        result = run_agent(message, security_context)
        
        # 4. Log response
        logger.info(json.dumps({
            "event": "chat_response",
            "company_id": security_context['company_id'],
            "user_id": security_context['user_id'],
            "tool_trace": result.get('tool_trace', []),
            "duration_ms": result.get('duration_ms', 0),
            "request_id": security_context.get('request_id')
        }))
        
        # 5. Return response
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
            },
            'body': json.dumps({
                'response': result['response'],
                'tool_trace': result['tool_trace'],
                'metadata': {
                    'duration_ms': result.get('duration_ms', 0),
                    'request_id': security_context.get('request_id')
                }
            })
        }
        
    except Exception as e:
        logger.error(f"API handler error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
            },
            'body': json.dumps({
                'error': 'Internal Server Error',
                'message': 'An error occurred while processing your request',
                'details': str(e)
            })
        }
