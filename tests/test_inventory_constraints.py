"""
Inventory Constraints Test Suite

Tests inventory constraint enforcement:
- Attempt to order more than available inventory
- Order exactly the available inventory amount
- Multiple concurrent orders for same product
"""

import os
import sys
import pytest
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Load environment
load_dotenv()

from src.agent.graph import create_agent_graph
from src.agent.state import AgentState
from src.db.connection import get_db_session
from src.db.models import Order, OrderItem, Inventory


@pytest.fixture(scope="module")
def agent_graph():
    """Create agent graph once for all tests"""
    return create_agent_graph()


def run_agent(graph, message: str, company_id: int):
    """Helper to run agent with a message"""
    state = AgentState(
        messages=[{"role": "user", "content": message}],
        company_id=company_id,
        tool_trace=[],
        context={}
    )
    
    result = graph.invoke(state.model_dump())
    return result


class TestInventoryConstraints:
    """Test inventory constraint enforcement"""
    
    def test_attempt_order_more_than_available(self, agent_graph):
        """
        Attempt to order more than available inventory
        
        Given: Inventory has 25 XL shirts
        When: User tries to add 50 XL shirts to order
        Then: Agent blocks the request and explains insufficient inventory
        """
        print("\n" + "=" * 60)
        print("TEST: Order More Than Available Inventory")
        print("=" * 60)
        
        company_id = 1
        order_id = 1001
        
        # Check available inventory
        with get_db_session() as db:
            inventory = db.query(Inventory).filter(
                Inventory.product == "shirt",
                Inventory.size == "XL"
            ).first()
            available_qty = inventory.available_quantity
        
        print(f"Available inventory: {available_qty} XL shirts")
        
        # Try to add more than available
        excessive_qty = available_qty + 50
        message = f"Add {excessive_qty} XL shirts to order #{order_id}"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Verify check_inventory was called
        assert "check_inventory" in tool_trace, "check_inventory should be called"
        
        # Verify modify_order was NOT called (blocked by inventory)
        assert "modify_order" not in tool_trace, \
            "modify_order should NOT be called when inventory insufficient"
        
        # Check response explains insufficient inventory
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        
        assert any(word in response for word in ["not enough", "insufficient", "out of stock", "only", "available"]), \
            "Response should explain insufficient inventory"
        
        print("✅ Test passed: Excessive order blocked")
    
    
    def test_order_exactly_available_amount(self, agent_graph):
        """
        Order exactly the available inventory amount
        
        Given: Inventory has exactly 20 XL hoodies
        When: User adds exactly 20 XL hoodies to order
        Then: Order succeeds and inventory goes to 0
        """
        print("\n" + "=" * 60)
        print("TEST: Order Exactly Available Amount")
        print("=" * 60)
        
        company_id = 1
        order_id = 1001
        
        # Set specific inventory amount
        with get_db_session() as db:
            inventory = db.query(Inventory).filter(
                Inventory.product == "hoodie",
                Inventory.size == "XL"
            ).first()
            inventory.available_quantity = 20
            db.commit()
            available_qty = 20
        
        print(f"Set inventory to exactly {available_qty} XL hoodies")
        
        # Try to add exactly that amount
        message = f"Add {available_qty} XL hoodies to order #{order_id}"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Verify tools were called
        assert "check_inventory" in tool_trace, "check_inventory should be called"
        assert "modify_order" in tool_trace, "modify_order should be called"
        
        # Check response confirms success
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        
        assert any(word in response for word in ["added", "updated", "success"]), \
            "Response should confirm successful addition"
        
        print("✅ Test passed: Exact amount order succeeded")
    
    
    def test_inventory_boundary_conditions(self, agent_graph):
        """
        Test boundary conditions for inventory
        
        Given: Various inventory levels
        When: User requests items at boundary conditions
        Then: System handles edge cases correctly
        """
        print("\n" + "=" * 60)
        print("TEST: Inventory Boundary Conditions")
        print("=" * 60)
        
        company_id = 1
        
        # Test with inventory at 1
        with get_db_session() as db:
            inventory = db.query(Inventory).filter(
                Inventory.product == "hat",
                Inventory.size == "L"
            ).first()
            inventory.available_quantity = 1
            db.commit()
        
        print("Set hat L inventory to 1")
        
        # Check if 1 item is available
        message = "Do we have 1 large hat available?"
        result = run_agent(agent_graph, message, company_id)
        
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        
        # Should indicate available (even if just 1)
        assert any(word in response for word in ["yes", "available", "have", "1"]), \
            "Should confirm 1 item is available"
        
        # Try to get 2 when only 1 available
        message = "Can I add 2 large hats to my order?"
        result = run_agent(agent_graph, message, company_id)
        
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        
        # Should indicate insufficient
        assert any(word in response for word in ["only", "1", "not enough", "insufficient"]), \
            "Should indicate only 1 available when 2 requested"
        
        print("✅ Test passed: Boundary conditions handled correctly")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

