"""
Database Initialization Handler for Lambda

This handler can be deployed as a separate Lambda function or invoked
to initialize the database tables and seed data.
"""

import json
import logging
from db.connection import init_db, health_check
from db.seed import seed_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def handler(event, context):
    """
    Initialize database tables and seed data
    
    This function:
    1. Checks database connectivity
    2. Creates all tables
    3. Seeds initial data
    
    Returns:
        Success/failure status
    """
    try:
        logger.info("Starting database initialization...")
        
        # 1. Health check
        logger.info("Checking database connection...")
        if not health_check():
            return {
                'statusCode': 500,
                'body': json.dumps({
                    'error': 'Database connection failed',
                    'message': 'Could not connect to database'
                })
            }
        logger.info("✅ Database connection successful")
        
        # 2. Create tables
        logger.info("Creating database tables...")
        init_db()
        logger.info("✅ Tables created successfully")
        
        # 3. Seed data
        logger.info("Seeding test data...")
        seed_data()
        logger.info("✅ Test data seeded successfully")
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'success': True,
                'message': 'Database initialized successfully',
                'tables_created': True,
                'data_seeded': True
            })
        }
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': 'Database initialization failed',
                'message': str(e)
            })
        }

