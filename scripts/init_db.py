#!/usr/bin/env python3
"""
Database Initialization Script

Run this script to:
1. Create all database tables
2. Seed test data

Usage:
    python scripts/init_db.py
"""

import sys
import os

# Add parent directory to path so we can import src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.db.connection import init_db, health_check
from src.db.seed import seed_data


def main():
    """Initialize database with tables and seed data"""
    print("=" * 60)
    print("Database Initialization Script")
    print("=" * 60)
    print()
    
    # 1. Check database connection
    print("1. Checking database connection...")
    if not health_check():
        print("❌ Database connection failed!")
        print("   Please check your database credentials and ensure PostgreSQL is running.")
        sys.exit(1)
    print("✅ Database connection successful")
    print()
    
    # 2. Create tables
    print("2. Creating database tables...")
    try:
        init_db()
        print("✅ Tables created successfully")
    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        sys.exit(1)
    print()
    
    # 3. Seed test data
    print("3. Seeding test data...")
    try:
        seed_data()
        print("✅ Test data seeded successfully")
    except Exception as e:
        print(f"❌ Error seeding data: {e}")
        sys.exit(1)
    print()
    
    print("=" * 60)
    print("✅ Database initialization complete!")
    print("=" * 60)
    print()
    print("You can now start the agent:")
    print("  python scripts/test_agent.py")


if __name__ == "__main__":
    main()

