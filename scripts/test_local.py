#!/usr/bin/env python3
"""
Simple local test script

Quick validation that the agent works end-to-end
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


def test_simple_query():
    """Test a simple order query"""
    print("=" * 60)
    print("Testing: Simple Order Query")
    print("=" * 60)
    
    # Create agent
    graph = create_agent_graph()
    
    # Create state
    state = AgentState(
        messages=[{"role": "user", "content": "Show me order #1001"}],
        company_id=1,
        tool_trace=[],
    )
    
    # Run agent
    print(f"\nUser: {state.messages[0]['content']}")
    print(f"Company ID: {state.company_id}")
    print("\nProcessing...")
    
    result = graph.invoke(state.model_dump())
    
    # Display results
    print(f"\nTool Trace: {' → '.join(result.get('tool_trace', []))}")
    print(f"\nAgent Response:")
    print(result['messages'][-1]['content'])
    print("\n" + "=" * 60)


if __name__ == "__main__":
    try:
        test_simple_query()
        print("\n✅ Local test completed successfully!")
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

