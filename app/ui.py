"""
Streamlit UI for Order Support Agent

Simple chat interface for testing the agent locally
"""

import os
import sys
import json
import time
import logging
import uuid
from datetime import datetime
from typing import List, Dict, Any

import streamlit as st
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/streamlit_ui.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agent.graph import create_agent_graph
from src.agent.state import AgentState


# Load environment variables
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Order Support Agent",
    page_icon="📦",
    layout="wide",
)

# Custom CSS for better UI
st.markdown("""
<style>
    .stApp {
        max-width: 1200px;
        margin: 0 auto;
    }
    .tool-trace {
        background-color: #1e1e1e;
        color: #d4d4d4;
        padding: 12px;
        border-radius: 5px;
        margin: 5px 0;
        font-family: 'Courier New', monospace;
        font-size: 0.9em;
        border-left: 4px solid #4CAF50;
        line-height: 1.6;
    }
    .tool-trace code {
        color: #9cdcfe;
    }
    .response-time {
        color: #666;
        font-size: 0.85em;
        font-style: italic;
        margin-top: 8px;
        padding: 4px 8px;
        background-color: #f8f9fa;
        border-radius: 3px;
        display: inline-block;
    }
    .company-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 3px;
        font-size: 0.85em;
        font-weight: bold;
        margin-left: 5px;
    }
    .company-1 {
        background-color: #e3f2fd;
        color: #1976d2;
    }
    .company-2 {
        background-color: #f3e5f5;
        color: #7b1fa2;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize Streamlit session state"""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "company_id" not in st.session_state:
        st.session_state.company_id = 1
    if "agent_graph" not in st.session_state:
        st.session_state.agent_graph = None
    if "conversation_id" not in st.session_state:
        st.session_state.conversation_id = str(uuid.uuid4())
        logger.info(f"Created new conversation: {st.session_state.conversation_id}")


def get_agent_graph():
    """Get or create agent graph (cached)"""
    if st.session_state.agent_graph is None:
        st.session_state.agent_graph = create_agent_graph()
    return st.session_state.agent_graph


def format_tool_trace(tool_trace: List[str]) -> str:
    """Format tool trace for display"""
    if not tool_trace:
        return '<span style="color: #888;">No tools called</span>'
    
    # Format each tool with numbering and styling
    formatted_tools = []
    for i, tool in enumerate(tool_trace, 1):
        formatted_tools.append(
            f'<span style="color: #4CAF50;">#{i}</span> '
            f'<span style="color: #9cdcfe; font-weight: 500;">{tool}</span>'
        )
    
    return '<br/>'.join(formatted_tools)


def display_message(role: str, content: str, tool_trace: List[str] = None, response_time: float = None):
    """Display a chat message with optional tool trace"""
    with st.chat_message(role):
        st.markdown(content)
        
        if tool_trace and len(tool_trace) > 0:
            with st.expander(f"🔧 Tool Trace ({len(tool_trace)} tool{'s' if len(tool_trace) > 1 else ''} called)", expanded=False):
                st.markdown(f'<div class="tool-trace">{format_tool_trace(tool_trace)}</div>', 
                          unsafe_allow_html=True)
        
        if response_time:
            st.markdown(f'<div class="response-time">Response time: {response_time:.2f}s</div>', 
                       unsafe_allow_html=True)


def run_agent(user_message: str, company_id: int) -> Dict[str, Any]:
    """Run the agent with user message"""
    logger.info(f"Running agent for company_id={company_id}, message='{user_message}'")
    start_time = time.time()
    
    # Create initial state
    state = AgentState(
        messages=[{"role": "user", "content": user_message}],
        company_id=company_id,
        conversation_id=st.session_state.conversation_id,
        tool_trace=[],
        context={}
    )
    logger.info(f"Created initial state: {state}")
    
    # Get agent graph
    try:
        graph = get_agent_graph()
        logger.info("Agent graph retrieved successfully")
    except Exception as e:
        logger.error(f"Failed to get agent graph: {e}", exc_info=True)
        raise
    
    # Run the agent
    try:
        logger.info("Invoking agent graph...")
        result = graph.invoke(state.model_dump())
        logger.info(f"Agent invocation completed. Result keys: {result.keys()}")
        
        # Extract response
        messages = result.get("messages", [])
        assistant_message = messages[-1]["content"] if messages else "No response"
        tool_trace = result.get("tool_trace", [])
        
        response_time = time.time() - start_time
        
        logger.info(f"Agent completed successfully in {response_time:.2f}s. Tools used: {tool_trace}")
        
        return {
            "success": True,
            "message": assistant_message,
            "tool_trace": tool_trace,
            "response_time": response_time,
        }
    except Exception as e:
        response_time = time.time() - start_time
        logger.error(f"Agent execution failed after {response_time:.2f}s: {e}", exc_info=True)
        return {
            "success": False,
            "message": f"Error: {str(e)}",
            "tool_trace": [],
            "response_time": response_time,
        }


def main():
    """Main Streamlit app"""
    init_session_state()
    
    # Header
    st.title("📦 Order Support Agent")
    st.markdown("**BrightThread Apparel** - AI-Powered Order Management")
    
    # Sidebar for company selection
    with st.sidebar:
        st.header("Settings")
        
        # Company selector
        company_options = {
            1: "ACME Corp (Company 1)",
            2: "TechStart Inc (Company 2)",
        }
        
        selected_company = st.selectbox(
            "Select Company",
            options=list(company_options.keys()),
            format_func=lambda x: company_options[x],
            key="company_selector",
            index=0  # Default to first option
        )
        
        # Update company_id if changed
        if selected_company != st.session_state.company_id:
            st.session_state.company_id = selected_company
            st.rerun()
        
        # Display company badge
        company_class = f"company-{st.session_state.company_id}"
        st.markdown(
            f'<div class="company-badge {company_class}">Company ID: {st.session_state.company_id}</div>',
            unsafe_allow_html=True
        )
        
        st.divider()
        
        # Quick test scenarios
        st.header("Quick Test Scenarios")
        
        if st.button("🟢 Happy Path: Size Change"):
            test_message = "I need to change order #1001 from medium to large"
            st.session_state.messages.append({
                "role": "user",
                "content": test_message,
                "company_id": st.session_state.company_id,
            })
            st.rerun()
        
        if st.button("🔴 Policy Block: Cancel Shipped"):
            test_message = "Cancel order #1003"
            st.session_state.messages.append({
                "role": "user",
                "content": test_message,
                "company_id": st.session_state.company_id,
            })
            st.rerun()
        
        if st.button("🔒 Security: Cross-Company"):
            # Try to access order from different company
            other_company = 2 if st.session_state.company_id == 1 else 1
            test_message = f"Show me order #2001"
            st.markdown(f"_Will test access to Company {other_company}'s order_")
            st.session_state.messages.append({
                "role": "user",
                "content": test_message,
                "company_id": st.session_state.company_id,
            })
            st.rerun()
        
        st.divider()
        
        # Conversation controls
        st.header("💬 Conversation")
        
        # Display conversation ID
        if "conversation_id" in st.session_state:
            st.caption(f"ID: {st.session_state.conversation_id[:8]}...")
        
        # Clear chat button
        if st.button("🗑️ Clear Chat"):
            st.session_state.messages = []
            st.rerun()
        
        # New conversation button
        if st.button("🔄 New Conversation"):
            st.session_state.conversation_id = str(uuid.uuid4())
            st.session_state.messages = []
            logger.info(f"Started new conversation: {st.session_state.conversation_id}")
            st.rerun()
        
        # Environment info
        st.header("Environment")
        st.text(f"DB: {os.getenv('DB_HOST', 'localhost')}:{os.getenv('DB_PORT', '5432')}")
        st.text(f"Env: {os.getenv('ENVIRONMENT', 'development')}")
    
    # Main chat area
    st.divider()
    
    # Display chat history
    for msg in st.session_state.messages:
        role = msg["role"]
        content = msg["content"]
        tool_trace = msg.get("tool_trace", [])
        response_time = msg.get("response_time")
        
        display_message(role, content, tool_trace, response_time)
    
    # Check if there's a pending user message that needs agent response
    if len(st.session_state.messages) > 0:
        last_msg = st.session_state.messages[-1]
        if last_msg["role"] == "user" and "processed" not in last_msg:
            # Mark as processed to avoid re-running
            last_msg["processed"] = True
            
            # Run agent for this message
            with st.spinner("Agent is thinking..."):
                result = run_agent(last_msg["content"], st.session_state.company_id)
            
            # Add assistant response to history
            st.session_state.messages.append({
                "role": "assistant",
                "content": result["message"],
                "tool_trace": result["tool_trace"],
                "response_time": result["response_time"],
            })
            
            # Rerun to display the response
            st.rerun()
    
    # Chat input
    if prompt := st.chat_input("Type your message here..."):
        # Add user message to history (will be processed on next rerun)
        st.session_state.messages.append({
            "role": "user",
            "content": prompt,
            "company_id": st.session_state.company_id,
        })
        
        # Rerun to process the message
        st.rerun()
    
    # Instructions at the bottom
    if len(st.session_state.messages) == 0:
        st.info("""
        👋 **Welcome to the Order Support Agent!**
        
        Try asking:
        - "Show me order #1001"
        - "Change order #1001 to size large"
        - "What's the status of order #1002?"
        - "Cancel order #1003"
        
        Or use the **Quick Test Scenarios** in the sidebar to test specific cases.
        """)


if __name__ == "__main__":
    main()

