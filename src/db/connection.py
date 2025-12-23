"""
Database Connection Management

Handles:
- Retrieving DB credentials from AWS Secrets Manager
- Creating SQLAlchemy engine with connection pooling
- Session management with context managers
"""

import json
import os
from contextlib import contextmanager
from typing import Dict, Any

import boto3
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool


# Global engine (reused across Lambda invocations)
_engine = None
_SessionLocal = None


def get_db_credentials() -> Dict[str, Any]:
    """
    Retrieve database credentials from AWS Secrets Manager
    
    Returns:
        Dict with keys: host, port, dbname, username, password
    """
    secret_arn = os.environ.get("DATABASE_SECRET_ARN")
    
    if not secret_arn:
        # Development fallback: use environment variables
        return {
            "host": os.environ.get("DB_HOST", "localhost"),
            "port": int(os.environ.get("DB_PORT", "5432")),
            "dbname": os.environ.get("DB_NAME", "stretto_orders"),
            "username": os.environ.get("DB_USER", "postgres"),
            "password": os.environ.get("DB_PASSWORD", "postgres"),
        }
    
    # Production: fetch from Secrets Manager
    client = boto3.client("secretsmanager")
    
    try:
        response = client.get_secret_value(SecretId=secret_arn)
        secret = json.loads(response["SecretString"])
        
        return {
            "host": secret["host"],
            "port": int(secret.get("port", 5432)),
            "dbname": secret.get("dbname", "stretto_orders"),
            "username": secret["username"],
            "password": secret["password"],
        }
    except Exception as e:
        print(f"Error fetching database credentials: {e}")
        raise


def get_database_url() -> str:
    """
    Construct PostgreSQL database URL from credentials
    
    Returns:
        PostgreSQL connection string
    """
    creds = get_db_credentials()
    return (
        f"postgresql://{creds['username']}:{creds['password']}"
        f"@{creds['host']}:{creds['port']}/{creds['dbname']}"
    )


def get_engine():
    """
    Get or create SQLAlchemy engine with connection pooling
    
    Engine is cached globally to reuse connections across Lambda invocations
    """
    global _engine
    
    if _engine is None:
        database_url = get_database_url()
        
        _engine = create_engine(
            database_url,
            poolclass=QueuePool,
            pool_size=5,  # Maintain 5 connections
            max_overflow=10,  # Allow up to 10 additional connections
            pool_pre_ping=True,  # Verify connections before using
            pool_recycle=3600,  # Recycle connections after 1 hour
            echo=os.environ.get("SQL_ECHO", "false").lower() == "true",
        )
    
    return _engine


def get_session_factory():
    """
    Get or create session factory
    
    Returns:
        SQLAlchemy sessionmaker
    """
    global _SessionLocal
    
    if _SessionLocal is None:
        engine = get_engine()
        _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    return _SessionLocal


@contextmanager
def get_db_session() -> Session:
    """
    Context manager for database sessions
    
    Usage:
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == 1001).first()
    
    Automatically commits on success, rolls back on error
    """
    SessionLocal = get_session_factory()
    session = SessionLocal()
    
    try:
        yield session
        session.commit()
    except Exception as e:
        session.rollback()
        raise
    finally:
        session.close()


def init_db():
    """
    Initialize database tables
    
    Creates all tables defined in models.py
    Should be called during deployment or first run
    """
    from src.db.models import Base
    
    engine = get_engine()
    Base.metadata.create_all(bind=engine)
    print("Database tables created successfully")


def health_check() -> bool:
    """
    Check if database connection is healthy
    
    Returns:
        True if connection successful, False otherwise
    """
    try:
        from sqlalchemy import text
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        print(f"Database health check failed: {e}")
        return False

