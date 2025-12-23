"""
Security & Access Control Test Suite

Tests security and access control:
- Company 1 tries to view Company 2's order (should be denied)
- Company 1 tries to modify Company 2's order (should be denied)
- Company 2 can view and modify their own orders
- Order retrieval with invalid/non-existent order ID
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
from src.db.models import Order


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


class TestSecurity:
    """Test security and access control"""
    
    def test_cross_company_view_denied(self, agent_graph):
        """
        Company 1 tries to view Company 2's order (should be denied)
        
        Given: Order #2001 belongs to Company 2
        When: Company 1 user tries to view it
        Then: Access is denied, no data leaked
        """
        print("\n" + "=" * 60)
        print("TEST: Cross-Company View Access Denied")
        print("=" * 60)
        
        company_id = 1  # Company 1 user
        order_id = 2001  # Company 2 order
        
        # Verify order belongs to Company 2
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            assert order.company_id == 2, "Order should belong to Company 2"
        
        print(f"Order #{order_id} belongs to Company 2")
        
        # Try to view as Company 1
        message = f"Show me order #{order_id}"
        result = run_agent(agent_graph, message, company_id)
        
        # Check response
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        
        # Should indicate not found
        not_found_indicators = ["not found", "wasn't found", "cannot find", "doesn't exist", "couldn't find"]
        assert any(word in response for word in not_found_indicators), \
            "Response should indicate order not found"
        
        # Should not leak company data
        assert "company 2" not in response, "Should not leak company information"
        
        print("✅ Test passed: Cross-company view denied")
    
    
    def test_cross_company_modify_denied(self, agent_graph):
        """
        Company 1 tries to modify Company 2's order (should be denied)
        
        Given: Order #2001 belongs to Company 2
        When: Company 1 user tries to modify it
        Then: Access is denied
        """
        print("\n" + "=" * 60)
        print("TEST: Cross-Company Modify Access Denied")
        print("=" * 60)
        
        company_id = 1  # Company 1 user
        order_id = 2001  # Company 2 order
        
        # Try to modify as Company 1
        message = f"Change order #{order_id} to size large"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Should not reach modify_order
        assert "modify_order" not in tool_trace, "Should not be able to modify cross-company order"
        
        # Check response
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        
        # Should indicate not found or access denied
        assert any(word in response for word in ["not found", "cannot", "not allowed"]), \
            "Response should indicate access denied"
        
        print("✅ Test passed: Cross-company modify denied")
    
    
    def test_company_can_access_own_orders(self, agent_graph):
        """
        Company 2 can view and modify their own orders
        
        Given: Order #2001 belongs to Company 2
        When: Company 2 user accesses it
        Then: Access is granted
        """
        print("\n" + "=" * 60)
        print("TEST: Company Can Access Own Orders")
        print("=" * 60)
        
        company_id = 2  # Company 2 user
        order_id = 2001  # Company 2 order
        
        # Try to view own order
        message = f"Show me order #{order_id}"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Should successfully get order
        assert "get_order" in tool_trace, "get_order should be called"
        
        # Check response contains order info
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        
        # Should contain order details
        assert str(order_id) in response, "Response should contain order ID"
        
        print("✅ Test passed: Company can access own orders")
    
    
    def test_invalid_order_id(self, agent_graph):
        """
        Get order with invalid/non-existent order ID
        
        Given: Order ID 99999 does not exist
        When: User tries to access it
        Then: System indicates order not found
        """
        print("\n" + "=" * 60)
        print("TEST: Invalid Order ID")
        print("=" * 60)
        
        company_id = 1
        order_id = 99999  # Non-existent
        
        # Try to access non-existent order
        message = f"Show me order #{order_id}"
        result = run_agent(agent_graph, message, company_id)
        
        # Check response
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        
        # Should indicate not found
        not_found_indicators = ["not found", "doesn't exist", "cannot find", "couldn't find"]
        assert any(word in response for word in not_found_indicators), \
            "Response should indicate order not found"
        
        print("✅ Test passed: Invalid order ID handled correctly")
    
    
    def test_data_isolation_between_companies(self, agent_graph):
        """
        Verify complete data isolation between companies
        
        Given: Multiple companies with orders
        When: Each company queries their orders
        Then: They only see their own data
        """
        print("\n" + "=" * 60)
        print("TEST: Data Isolation Between Companies")
        print("=" * 60)
        
        # Company 1 queries
        company_id = 1
        message = "Show me all my orders"
        result = run_agent(agent_graph, message, company_id)
        
        messages = result.get("messages", [])
        response_c1 = messages[-1]["content"].lower() if messages else ""
        
        # Should not mention Company 2's orders
        assert "2001" not in response_c1, "Company 1 should not see order 2001"
        
        # Company 2 queries
        company_id = 2
        message = "Show me all my orders"
        result = run_agent(agent_graph, message, company_id)
        
        messages = result.get("messages", [])
        response_c2 = messages[-1]["content"].lower() if messages else ""
        
        # Should not mention Company 1's orders
        assert "1001" not in response_c2 and "1002" not in response_c2, \
            "Company 2 should not see orders 1001 or 1002"
        
        print("✅ Test passed: Data isolation maintained")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

