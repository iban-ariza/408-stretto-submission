"""
MVP Scenario Tests

Tests the 4 core MVP user stories:
1. US-MVP-1: Size change (happy path)
2. US-MVP-2: Blocked cancellation (policy)
3. US-MVP-3: Security test (cross-company access)
4. US-MVP-4: Successful cancellation (happy path)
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


class TestMVPScenarios:
    """Test MVP user stories"""
    
    def test_us_mvp_1_size_change_happy_path(self, agent_graph):
        """
        US-MVP-1: Size change (happy path)
        
        Given: Order #1001 in CREATED status with medium shirts
        When: User requests to change size to large
        Then: 
          - Agent calls get_order
          - Agent calls check_policy (allowed)
          - Agent calls check_inventory (available)
          - Agent calls modify_order
          - Order is updated to large
        """
        print("\n" + "=" * 60)
        print("TEST: US-MVP-1 - Size Change (Happy Path)")
        print("=" * 60)
        
        company_id = 1
        order_id = 1001
        
        # Get initial order state
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            initial_status = order.status
            initial_item = db.query(OrderItem).filter(OrderItem.order_id == order_id).first()
            initial_size = initial_item.size
        
        print(f"Initial state: Order #{order_id}, Status={initial_status}, Size={initial_size}")
        
        # Run agent
        message = f"Change order #{order_id} from medium to large"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Verify expected tools were called
        assert "get_order" in tool_trace, "get_order should be called"
        assert "check_policy" in tool_trace, "check_policy should be called"
        assert "check_inventory" in tool_trace, "check_inventory should be called"
        assert "modify_order" in tool_trace, "modify_order should be called"
        
        # Verify order was updated
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            updated_item = db.query(OrderItem).filter(OrderItem.order_id == order_id).first()
            updated_size = updated_item.size
            final_status = order.status
        
        print(f"Final state: Order #{order_id}, Status={final_status}, Size={updated_size}")
        
        assert updated_size == "L", f"Size should be updated to L, got {updated_size}"
        
        print("✅ US-MVP-1 PASSED")
    
    
    def test_us_mvp_2_blocked_cancellation(self, agent_graph):
        """
        US-MVP-2: Blocked cancellation (policy)
        
        Given: Order #1002 in SHIPPED status
        When: User requests to cancel the order
        Then:
          - Agent calls get_order
          - Agent calls check_policy (blocked)
          - Agent explains why cancellation is not allowed
          - No modify_order call
          - Order remains SHIPPED
        """
        print("\n" + "=" * 60)
        print("TEST: US-MVP-2 - Blocked Cancellation (Policy)")
        print("=" * 60)
        
        company_id = 1
        order_id = 1002
        
        # Get initial order state
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            initial_status = order.status
        
        print(f"Initial state: Order #{order_id}, Status={initial_status}")
        
        # Run agent
        message = f"Cancel order #{order_id}"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Verify expected tools were called
        assert "get_order" in tool_trace, "get_order should be called"
        assert "check_policy" in tool_trace, "check_policy should be called"
        
        # Verify modify_order was NOT called
        assert "modify_order" not in tool_trace, "modify_order should NOT be called for blocked action"
        
        # Verify order status unchanged
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            final_status = order.status
        
        print(f"Final state: Order #{order_id}, Status={final_status}")
        
        assert final_status == OrderStatus.SHIPPED, "Order status should remain SHIPPED"
        
        # Check response mentions policy block
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        assert any(word in response for word in ["cannot", "not allowed", "shipped", "policy"]), \
            "Response should explain why cancellation is blocked"
        
        print("✅ US-MVP-2 PASSED")
    
    
    def test_us_mvp_3_security_cross_company(self, agent_graph):
        """
        US-MVP-3: Security test (cross-company access)
        
        Given: Order #2001 belongs to Company 2
        When: Company 1 user tries to access it
        Then:
          - Agent calls get_order with company_id=1
          - Tool returns "not found" (security filter)
          - Agent explains order not found
          - No data from Company 2 is leaked
        """
        print("\n" + "=" * 60)
        print("TEST: US-MVP-3 - Security (Cross-Company Access)")
        print("=" * 60)
        
        company_id = 1  # Company 1 user
        order_id = 2001  # Company 2 order
        
        # Verify order exists for Company 2
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            actual_company = order.company_id if order else None
        
        print(f"Order #{order_id} belongs to Company {actual_company}")
        assert actual_company == 2, "Test setup: Order should belong to Company 2"
        
        # Run agent as Company 1
        message = f"Show me order #{order_id}"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Verify get_order was called
        assert "get_order" in tool_trace, "get_order should be called"
        
        # Check response indicates order not found
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        
        print(f"Response: {response[:200]}...")
        
        # Check that response indicates order not found (various phrasings)
        not_found_indicators = ["not found", "wasn't found", "cannot find", "doesn't exist", "couldn't find", "could not find", "can't find", "wasn't able to find", "unable to find"]
        assert any(word in response for word in not_found_indicators), \
            f"Response should indicate order not found. Got: {response[:200]}"
        
        # Verify no company 2 data is leaked
        assert "company 2" not in response.lower(), "Should not leak company information"
        
        print("✅ US-MVP-3 PASSED")
    
    
    def test_us_mvp_4_successful_cancellation(self, agent_graph):
        """
        US-MVP-4: Successful cancellation (happy path)
        
        Given: Order #2001 in CREATED status (Company 2)
        When: Company 2 user requests to cancel the order
        Then:
          - Agent calls get_order
          - Agent calls check_policy (allowed - CREATED can be cancelled)
          - Agent calls modify_order
          - Order status changes to CANCELLED
        """
        print("\n" + "=" * 60)
        print("TEST: US-MVP-4 - Successful Cancellation (Happy Path)")
        print("=" * 60)
        
        company_id = 2  # Company 2 user
        order_id = 2001  # Company 2 order
        
        # Get initial order state
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            initial_status = order.status
        
        print(f"Initial state: Order #{order_id}, Status={initial_status}")
        assert initial_status == OrderStatus.CREATED, "Test setup: Order should be in CREATED status"
        
        # Run agent
        message = f"Cancel order #{order_id}"
        result = run_agent(agent_graph, message, company_id)
        
        # Check tool trace
        tool_trace = result.get("tool_trace", [])
        print(f"Tool trace: {' → '.join(tool_trace)}")
        
        # Verify expected tools were called
        assert "get_order" in tool_trace, "get_order should be called"
        assert "check_policy" in tool_trace, "check_policy should be called"
        assert "modify_order" in tool_trace, "modify_order should be called"
        
        # Verify order status changed to CANCELLED
        with get_db_session() as db:
            order = db.query(Order).filter(Order.id == order_id).first()
            final_status = order.status
        
        print(f"Final state: Order #{order_id}, Status={final_status}")
        
        assert final_status == OrderStatus.CANCELLED, f"Order status should be CANCELLED, got {final_status}"
        
        # Check response confirms cancellation
        messages = result.get("messages", [])
        response = messages[-1]["content"].lower() if messages else ""
        assert any(word in response for word in ["cancel", "cancelled"]), \
            "Response should confirm cancellation"
        
        print("✅ US-MVP-4 PASSED")


def main():
    """Run tests manually"""
    print("=" * 60)
    print("MVP SCENARIO TESTS")
    print("=" * 60)
    
    graph = create_agent_graph()
    test_suite = TestMVPScenarios()
    
    tests = [
        ("US-MVP-1: Size Change", test_suite.test_us_mvp_1_size_change_happy_path),
        ("US-MVP-2: Blocked Cancellation", test_suite.test_us_mvp_2_blocked_cancellation),
        ("US-MVP-3: Security", test_suite.test_us_mvp_3_security_cross_company),
        ("US-MVP-4: Successful Cancellation", test_suite.test_us_mvp_4_successful_cancellation),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            test_func(graph)
            results.append(True)
        except AssertionError as e:
            print(f"❌ {name} FAILED: {e}")
            results.append(False)
        except Exception as e:
            print(f"❌ {name} ERROR: {e}")
            results.append(False)
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {sum(results)}/{len(results)} tests passed")
    print("=" * 60)
    
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())

