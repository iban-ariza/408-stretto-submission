"""
Smoke Test - Quick validation that all components work

Tests:
1. Database connection
2. Database has seed data
3. Tools can be imported
4. Agent graph can be created
"""

import os
import sys
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Load environment
load_dotenv()


def test_database_connection():
    """Test that we can connect to the database"""
    print("🔍 Testing database connection...")
    
    from src.db.connection import health_check
    
    if not health_check():
        print("❌ Database connection failed")
        return False
    
    print("✅ Database connection successful")
    return True


def test_database_has_data():
    """Test that database has seed data"""
    print("\n🔍 Testing database seed data...")
    
    from src.db.connection import get_db_session
    from src.db.models import Order, Inventory
    
    with get_db_session() as db:
        order_count = db.query(Order).count()
        inventory_count = db.query(Inventory).count()
        
        if order_count == 0:
            print(f"❌ No orders found in database")
            return False
        
        if inventory_count == 0:
            print(f"❌ No inventory found in database")
            return False
        
        print(f"✅ Found {order_count} orders and {inventory_count} inventory items")
        return True


def test_tools_import():
    """Test that all tools can be imported"""
    print("\n🔍 Testing tool imports...")
    
    try:
        from src.tools.get_order import handler as get_order
        from src.tools.check_policy import handler as check_policy
        from src.tools.check_inventory import handler as check_inventory
        from src.tools.modify_order import handler as modify_order
        
        print("✅ All tools imported successfully")
        return True
    except Exception as e:
        print(f"❌ Failed to import tools: {e}")
        return False


def test_agent_graph_creation():
    """Test that agent graph can be created"""
    print("\n🔍 Testing agent graph creation...")
    
    try:
        from src.agent.graph import create_agent_graph
        
        graph = create_agent_graph()
        
        if graph is None:
            print("❌ Agent graph is None")
            return False
        
        print("✅ Agent graph created successfully")
        return True
    except Exception as e:
        print(f"❌ Failed to create agent graph: {e}")
        return False


def test_anthropic_api_key():
    """Test that Anthropic API key is set"""
    print("\n🔍 Testing Anthropic API key...")
    
    api_key = os.getenv("ANTHROPIC_API_KEY")
    
    if not api_key or api_key == "your_anthropic_api_key_here":
        print("❌ ANTHROPIC_API_KEY not set or using placeholder")
        print("   Please update your .env file with a valid API key")
        return False
    
    print("✅ Anthropic API key is set")
    return True


def main():
    """Run all smoke tests"""
    print("=" * 60)
    print("SMOKE TEST - Component Validation")
    print("=" * 60)
    
    tests = [
        test_database_connection,
        test_database_has_data,
        test_tools_import,
        test_agent_graph_creation,
        test_anthropic_api_key,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            results.append(False)
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {sum(results)}/{len(results)} tests passed")
    print("=" * 60)
    
    if all(results):
        print("\n🎉 All smoke tests passed! System is ready.")
        return 0
    else:
        print("\n⚠️  Some tests failed. Please fix issues before proceeding.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

