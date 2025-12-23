"""
Seed Data Script for Order Support Agent

Creates toy dataset for demonstration:
- 2 companies
- 3 orders with different statuses
- Inventory for shirts, hoodies, hats
"""

from datetime import datetime, timedelta

from src.db.connection import get_db_session
from src.db.models import Order, OrderItem, Inventory, OrderStatus


def seed_data():
    """
    Populate database with test data
    
    Companies:
    - Company #1: "ACME Corp"
    - Company #2: "TechStart Inc"
    
    Orders:
    - Order #1001 (ACME, CREATED): 20 medium shirts
    - Order #1002 (ACME, SHIPPED): 50 large hoodies
    - Order #2001 (TechStart, CREATED): 30 small hats
    
    Inventory:
    - Shirts: M=100, L=50, XL=25
    - Hoodies: M=75, L=50, XL=20
    - Hats: S=200, M=150, L=100
    """
    
    with get_db_session() as db:
        # Check if data already exists
        existing_orders = db.query(Order).count()
        if existing_orders > 0:
            print(f"Database already contains {existing_orders} orders. Skipping seed.")
            return
        
        print("Seeding database with test data...")
        
        # =============================================================================
        # Orders for ACME Corp (company_id=1)
        # =============================================================================
        
        # Order #1001 - CREATED status (all changes allowed)
        order_1001 = Order(
            id=1001,
            company_id=1,
            status=OrderStatus.CREATED,
            created_at=datetime.utcnow() - timedelta(days=2)
        )
        db.add(order_1001)
        
        # Order items for #1001
        db.add(OrderItem(order_id=1001, product="shirt", size="M", quantity=20))
        
        # Order #1002 - SHIPPED status (no changes allowed)
        order_1002 = Order(
            id=1002,
            company_id=1,
            status=OrderStatus.SHIPPED,
            created_at=datetime.utcnow() - timedelta(days=10)
        )
        db.add(order_1002)
        
        # Order items for #1002
        db.add(OrderItem(order_id=1002, product="hoodie", size="L", quantity=50))
        
        # =============================================================================
        # Orders for TechStart Inc (company_id=2)
        # =============================================================================
        
        # Order #2001 - CREATED status (for security testing)
        order_2001 = Order(
            id=2001,
            company_id=2,
            status=OrderStatus.CREATED,
            created_at=datetime.utcnow() - timedelta(days=1)
        )
        db.add(order_2001)
        
        # Order items for #2001
        db.add(OrderItem(order_id=2001, product="hat", size="S", quantity=30))
        
        # =============================================================================
        # Inventory
        # =============================================================================
        
        inventory_data = [
            # Shirts
            {"product": "shirt", "size": "S", "available_quantity": 75, "next_restock": None},
            {"product": "shirt", "size": "M", "available_quantity": 100, "next_restock": None},
            {"product": "shirt", "size": "L", "available_quantity": 50, "next_restock": None},
            {"product": "shirt", "size": "XL", "available_quantity": 25, "next_restock": None},
            
            # Hoodies
            {"product": "hoodie", "size": "S", "available_quantity": 40, "next_restock": None},
            {"product": "hoodie", "size": "M", "available_quantity": 75, "next_restock": None},
            {"product": "hoodie", "size": "L", "available_quantity": 50, "next_restock": None},
            {"product": "hoodie", "size": "XL", "available_quantity": 20, "next_restock": None},
            
            # Hats
            {"product": "hat", "size": "S", "available_quantity": 200, "next_restock": None},
            {"product": "hat", "size": "M", "available_quantity": 150, "next_restock": None},
            {"product": "hat", "size": "L", "available_quantity": 100, "next_restock": None},
        ]
        
        for inv_data in inventory_data:
            inventory = Inventory(
                product=inv_data["product"],
                size=inv_data["size"],
                available_quantity=inv_data["available_quantity"],
                next_restock=inv_data["next_restock"]
            )
            db.add(inventory)
        
        db.commit()
        
        print("✅ Database seeded successfully!")
        print("\nCreated Orders:")
        print("  - Order #1001 (ACME Corp, CREATED): 20 medium shirts")
        print("  - Order #1002 (ACME Corp, SHIPPED): 50 large hoodies")
        print("  - Order #2001 (TechStart Inc, CREATED): 30 small hats")
        print("\nInventory Summary:")
        print("  - Shirts: S=75, M=100, L=50, XL=25")
        print("  - Hoodies: S=40, M=75, L=50, XL=20")
        print("  - Hats: S=200, M=150, L=100")


def clear_data():
    """
    Clear all data from database (use with caution!)
    
    Useful for resetting test environment
    """
    with get_db_session() as db:
        from src.db.models import OrderChangeAudit
        
        # Delete in order due to foreign key constraints
        db.query(OrderChangeAudit).delete()
        db.query(OrderItem).delete()
        db.query(Order).delete()
        db.query(Inventory).delete()
        db.commit()
        
        print("✅ All data cleared from database")


if __name__ == "__main__":
    """
    Run this script to seed the database:
    python -m src.db.seed
    """
    from src.db.connection import init_db
    
    # Create tables if they don't exist
    init_db()
    
    # Seed test data
    seed_data()

