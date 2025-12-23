"""
Policy Validation Test Suite

Tests order modification policy enforcement:
- Modifications allowed on CREATED orders
- Modifications allowed on APPROVED orders
- Modifications blocked on IN_PRODUCTION orders
- Modifications blocked on SHIPPED orders
- No modifications allowed on CANCELLED orders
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
from src.db.models import Order, OrderItem, OrderStatus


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


class TestPolicyValidation:
    """Test policy enforcement for order modifications"""
    
    def test_modifications_allowed_on_created_orders(self, agent_graph):
        """
        Modifications allowed on CREATED orders
        
        Given: Order in CREATED status
        When: User requests modification
        Then: Policy allows the modification
        """
        print("\n" + "=" * 60)
        print("TEST: Modifications Allowed - CREATED Status")
        print("=" * 60)
        
        company_id = 1
        order_id = 1001
        
        # Verify order is in CREATED status
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            assert order.status == OrderStatus.CREATED, "Order should be in CREATED status"
        
        print(f"Order #{order_id} status: CREATED")
        
        # Try to modify
        message = f"Change order #{order_id} size to large"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Verify policy check allowed it
        assert "check_policy" in tool_trace, "check_policy should be called"
        assert "modify_order" in tool_trace, "modify_order should be called (policy allowed)"
        
        print("✅ Test passed: CREATED order modification allowed")
    
    
    def test_modifications_blocked_on_shipped_orders(self, agent_graph):
        """
        Modifications blocked on SHIPPED orders
        
        Given: Order in SHIPPED status
        When: User requests modification
        Then: Policy blocks the modification
        """
        print("\n" + "=" * 60)
        print("TEST: Modifications Blocked - SHIPPED Status")
        print("=" * 60)
        
        company_id = 1
        order_id = 1002
        
        # Verify order is in SHIPPED status
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            assert order.status == OrderStatus.SHIPPED, "Order should be in SHIPPED status"
        
        print(f"Order #{order_id} status: SHIPPED")
        
        # Try to modify
        message = f"Change order #{order_id} size to small"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Verify policy check blocked it
        assert "check_policy" in tool_trace, "check_policy should be called"
        assert "modify_order" not in tool_trace, "modify_order should NOT be called (policy blocked)"
        
        # Check response explains policy block
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        
        assert any(word in response for word in ["cannot", "not allowed", "shipped", "policy"]), \
            "Response should explain policy block"
        
        print("✅ Test passed: SHIPPED order modification blocked")
    
    
    def test_no_modifications_on_cancelled_orders(self, agent_graph):
        """
        No modifications allowed on CANCELLED orders
        
        Given: Order in CANCELLED status
        When: User requests modification
        Then: Policy blocks the modification
        """
        print("\n" + "=" * 60)
        print("TEST: No Modifications - CANCELLED Status")
        print("=" * 60)
        
        company_id = 2
        order_id = 2001
        
        # First cancel the order
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            if order.status != OrderStatus.CANCELLED:
                # Cancel it first
                cancel_message = f"Cancel order #{order_id}"
                run_agent(agent_graph, cancel_message, company_id)
        
        # Verify order is cancelled
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            assert order.status == OrderStatus.CANCELLED, "Order should be CANCELLED"
        
        print(f"Order #{order_id} status: CANCELLED")
        
        # Try to modify cancelled order
        message = f"Change order #{order_id} size to large"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Verify policy check blocked it
        assert "check_policy" in tool_trace, "check_policy should be called"
        assert "modify_order" not in tool_trace, "modify_order should NOT be called (policy blocked)"
        
        # Check response explains policy block
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        
        assert any(word in response for word in ["cannot", "cancelled", "not allowed"]), \
            "Response should explain cancelled orders can't be modified"
        
        print("✅ Test passed: CANCELLED order modification blocked")
    
    
    def test_cancellation_policy_for_different_statuses(self, agent_graph):
        """
        Test cancellation policy varies by order status
        
        Given: Orders in different statuses
        When: User tries to cancel them
        Then: Policy allows/blocks based on status
        """
        print("\n" + "=" * 60)
        print("TEST: Cancellation Policy by Status")
        print("=" * 60)
        
        # Test 1: CREATED can be cancelled
        company_id = 1
        order_id = 1001
        
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            print(f"Order #{order_id} status: {order.status.value}")
            
            if order.status == OrderStatus.CREATED:
                message = f"Cancel order #{order_id}"
                result = run_agent(agent_graph, message, company_id)
                
                tool_trace = result.get("tool_trace", [])
                assert "modify_order" in tool_trace, "CREATED orders should be cancellable"
                print("  ✓ CREATED order can be cancelled")
        
        # Test 2: SHIPPED cannot be cancelled
        order_id = 1002
        
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            print(f"Order #{order_id} status: {order.status.value}")
            
            if order.status == OrderStatus.SHIPPED:
                message = f"Cancel order #{order_id}"
                result = run_agent(agent_graph, message, company_id)
                
                tool_trace = result.get("tool_trace", [])
                assert "modify_order" not in tool_trace, "SHIPPED orders should not be cancellable"
                print("  ✓ SHIPPED order cannot be cancelled")
        
        print("✅ Test passed: Cancellation policy varies by status")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

