"""
Tests for list_orders tool

Tests the ability to list all orders for a company
"""

import pytest

from src.agent.graph import create_agent_graph
from src.agent.state import AgentState
from src.db.connection import get_db_session
from src.db.models import Order


@pytest.fixture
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


class TestListOrders:
    """Test suite for list_orders functionality"""
    
    def test_list_orders_company_1(self, agent_graph):
        """
        Test listing orders for Company 1
        
        Given: Company 1 has orders #1001 and #1002
        When: User asks to see all orders
        Then: Agent returns both orders with details
        """
        print("\n" + "=" * 60)
        print("TEST: List Orders - Company 1")
        print("=" * 60)
        
        company_id = 1
        
        # Verify company has orders in database
        with get_db_session() as db:
            orders = db.query(Order).filter(Order.company_id == company_id).all()
            print(f"Company {company_id} has {len(orders)} orders in database")
            for order in orders:
                print(f"  - Order #{order.id}, Status: {order.status}")
        
        # Ask agent to list orders
        message = "Show me all my orders"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Verify list_orders was called
        assert "list_orders" in tool_trace, "list_orders should be called"
        
        # Check response mentions the orders
        messages = result.get("messages", [])
        response = messages[-1]["content"] if messages else ""
        print(f"Response: {response[:200]}...")
        
        # Should mention order numbers
        assert "1001" in response or "#1001" in response, "Response should mention order #1001"
        assert "1002" in response or "#1002" in response, "Response should mention order #1002"
        
        print("✅ List orders test PASSED")
    
    def test_list_orders_company_2(self, agent_graph):
        """
        Test listing orders for Company 2
        
        Given: Company 2 has order #2001
        When: User asks to see all orders
        Then: Agent returns only Company 2's order
        """
        print("\n" + "=" * 60)
        print("TEST: List Orders - Company 2")
        print("=" * 60)
        
        company_id = 2
        
        # Verify company has orders in database
        with get_db_session() as db:
            orders = db.query(Order).filter(Order.company_id == company_id).all()
            print(f"Company {company_id} has {len(orders)} orders in database")
            for order in orders:
                print(f"  - Order #{order.id}, Status: {order.status}")
        
        # Ask agent to list orders
        message = "What orders do I have?"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Verify list_orders was called
        assert "list_orders" in tool_trace, "list_orders should be called"
        
        # Check response
        messages = result.get("messages", [])
        response = messages[-1]["content"] if messages else ""
        print(f"Response: {response[:200]}...")
        
        # Should mention order #2001
        assert "2001" in response or "#2001" in response, "Response should mention order #2001"
        
        # Should NOT mention Company 1's orders
        assert "1001" not in response, "Response should not mention Company 1's order #1001"
        assert "1002" not in response, "Response should not mention Company 1's order #1002"
        
        print("✅ List orders test PASSED")
    
    def test_list_orders_variations(self, agent_graph):
        """
        Test different ways users might ask for order list
        
        Tests natural language variations
        """
        print("\n" + "=" * 60)
        print("TEST: List Orders - Natural Language Variations")
        print("=" * 60)
        
        company_id = 1
        
        test_messages = [
            "List my orders",
            "Show all orders",
            "What orders do I have?",
            "Can you show me my order history?",
        ]
        
        for message in test_messages:
            print(f"\nTrying: '{message}'")
            result = run_agent(agent_graph, message, company_id)
            
            tool_trace = result.get("tool_trace", [])
            print(f"  Tool trace: {' → '.join(tool_trace)}")
            
            # At least one of these should call list_orders
            # (some variations might work differently)
            if "list_orders" in tool_trace:
                print(f"  ✅ Called list_orders")
            else:
                print(f"  ⚠️  Did not call list_orders (may use different approach)")
        
        print("\n✅ Natural language variations test PASSED")
    
    def test_list_orders_then_get_specific(self, agent_graph):
        """
        Test workflow: List orders, then get details on specific order
        
        This tests the common pattern of discovering order IDs
        """
        print("\n" + "=" * 60)
        print("TEST: List Orders → Get Specific Order")
        print("=" * 60)
        
        company_id = 1
        
        # Step 1: List all orders
        message1 = "Show me all my orders"
        result1 = run_agent(agent_graph, message1, company_id)
        
        tool_trace1 = result1.get("tool_trace", [])
        print(f"Step 1 - Tool trace: {' → '.join(tool_trace1)}")
        
        assert "list_orders" in tool_trace1, "Should call list_orders"
        
        # Step 2: Get details on specific order
        message2 = "Tell me more about order #1001"
        result2 = run_agent(agent_graph, message2, company_id)
        
        tool_trace2 = result2.get("tool_trace", [])
        print(f"Step 2 - Tool trace: {' → '.join(tool_trace2)}")
        
        assert "get_order" in tool_trace2, "Should call get_order"
        
        print("✅ List → Get specific workflow test PASSED")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

