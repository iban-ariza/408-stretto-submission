#!/usr/bin/env python3
"""
Comprehensive scenario testing for the Order Support Agent

Tests multiple user requests to validate agent behavior
"""

import os
import sys
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Load environment
load_dotenv()

from src.agent.graph import create_agent_graph
from src.agent.state import AgentState


def run_test(test_name: str, message: str, company_id: int = 1):
    """Run a single test scenario"""
    print("\n" + "=" * 80)
    print(f"TEST: {test_name}")
    print("=" * 80)
    
    # Create agent
    graph = create_agent_graph()
    
    # Create state
    state = AgentState(
        messages=[{"role": "user", "content": message}],
        company_id=company_id,
        tool_trace=[],
    )
    
    # Run agent
    print(f"\n👤 User (Company {company_id}): {message}")
    print("\n⚙️  Processing...")
    
    try:
        result = graph.invoke(state.model_dump())
        
        # Display results
        tool_trace = result.get('tool_trace', [])
        if tool_trace:
            print(f"\n🔧 Tools Used: {' → '.join(tool_trace)}")
        
        print(f"\n🤖 Agent Response:")
        print("-" * 80)
        print(result['messages'][-1]['content'])
        print("-" * 80)
        
        return True
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all test scenarios"""
    print("\n" + "🚀" * 40)
    print("COMPREHENSIVE AGENT TESTING")
    print("🚀" * 40)
    
    tests = [
        # Scenario 1: Simple order query
        ("Simple Order Query", "Show me order #1001", 1),
        
        # Scenario 2: Order modification request
        ("Order Size Change", "Change order #1001 to size large", 1),
        
        # Scenario 3: Different order
        ("Another Order Query", "What's the status of order 1002?", 2),
        
        # Scenario 4: Order with multiple items
        ("Complex Order Query", "Show me all items in order 1003", 3),
        
        # Scenario 5: Policy check
        ("Blocked Change Request", "Change order #1002 to size XL", 2),
        
        # Scenario 6: Inventory check
        ("Inventory Query", "Do you have large shirts in stock?", 1),
        
        # Scenario 7: Natural language query
        ("Natural Language", "I need to know about my order, it's number 1001", 1),
        
        # Scenario 8: Multiple questions
        ("Multiple Questions", "Show me order 1001 and tell me if I can change the size", 1),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, message, company_id in tests:
        if run_test(test_name, message, company_id):
            passed += 1
        else:
            failed += 1
    
    # Summary
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"✅ Passed: {passed}/{len(tests)}")
    print(f"❌ Failed: {failed}/{len(tests)}")
    print("=" * 80)
    
    if failed == 0:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print(f"\n⚠️  {failed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())

