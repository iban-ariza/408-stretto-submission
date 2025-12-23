"""
LangGraph Agent Orchestration

Implements the agent state machine that coordinates:
1. Intent extraction (LLM)
2. Tool execution (deterministic)
3. Response generation (LLM)

Uses Claude 3.5 Sonnet for LLM capabilities
"""

import json
import logging
import os
from typing import Dict, Any

import anthropic

from src.agent.state import AgentState, Message
from src.agent.memory import ConversationMemory
from src.tools.get_order import get_order_tool
from src.tools.list_orders import list_orders_tool
from src.tools.check_policy import check_policy_tool
from src.tools.check_inventory import check_inventory_tool
from src.tools.modify_order import modify_order_tool

# Configure logging
# Note: In Lambda, only use StreamHandler (logs go to CloudWatch)
# FileHandler would fail as Lambda filesystem is read-only except /tmp
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Anthropic client
anthropic_client = None


def get_anthropic_client():
    """Get or create Anthropic client"""
    global anthropic_client
    
    if anthropic_client is None:
        # Try direct environment variable first (local development)
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        
        # If not found, try fetching from AWS Secrets Manager (production)
        if not api_key:
            secret_name = os.environ.get("ANTHROPIC_API_KEY_SECRET")
            if secret_name:
                import boto3
                import json
                try:
                    client = boto3.client("secretsmanager")
                    response = client.get_secret_value(SecretId=secret_name)
                    api_key = response["SecretString"]
                    logger.info("Successfully retrieved Anthropic API key from Secrets Manager")
                except Exception as e:
                    logger.error(f"Failed to retrieve API key from Secrets Manager: {e}")
                    raise ValueError(f"Failed to retrieve Anthropic API key: {e}")
        
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment or Secrets Manager")
        
        anthropic_client = anthropic.Anthropic(api_key=api_key)
    
    return anthropic_client


# =============================================================================
# Tool Definitions for Claude
# =============================================================================

TOOLS = [
    {
        "name": "get_order",
        "description": "Retrieve order details including status and items. Only returns orders owned by the current company. Use this FIRST before any other actions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "integer",
                    "description": "The order ID to retrieve"
                }
            },
            "required": ["order_id"]
        }
    },
    {
        "name": "list_orders",
        "description": "List all orders for the current company. Returns order IDs, statuses, and item summaries. Use this when the user asks to see all their orders or doesn't know their order number.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "check_policy",
        "description": "Check if a proposed action is allowed based on order status and business rules. Returns whether action is allowed, reason, and alternatives if blocked.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "integer",
                    "description": "The order ID to check"
                },
                "action": {
                    "type": "string",
                    "enum": ["change_size", "add_items", "cancel", "change_addr"],
                    "description": "The action to validate"
                }
            },
            "required": ["order_id", "action"]
        }
    },
    {
        "name": "check_inventory",
        "description": "Check if requested quantity is available in inventory. Returns availability status, current stock, and suggestions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "product": {
                    "type": "string",
                    "enum": ["shirt", "hoodie", "hat"],
                    "description": "Product type"
                },
                "size": {
                    "type": "string",
                    "enum": ["S", "M", "L", "XL"],
                    "description": "Size"
                },
                "quantity": {
                    "type": "integer",
                    "description": "Requested quantity"
                }
            },
            "required": ["product", "size", "quantity"]
        }
    },
    {
        "name": "modify_order",
        "description": "Execute an approved order change. ONLY call this after check_policy returns allowed=true AND check_inventory returns available=true (if adding items).",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "integer",
                    "description": "The order ID to modify"
                },
                "changes": {
                    "type": "object",
                    "description": "The changes to apply (structure varies by action type)",
                    "properties": {
                        "action": {
                            "type": "string",
                            "enum": ["change_size", "add_items", "cancel", "change_addr"]
                        }
                    },
                    "required": ["action"]
                }
            },
            "required": ["order_id", "changes"]
        }
    }
]


# =============================================================================
# Agent Logic
# =============================================================================

def run_agent(user_message: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run the agent for a single conversation turn
    
    Args:
        user_message: User's message
        context: Security context with company_id
        
    Returns:
        {
            "response": str,  # Natural language response
            "tool_trace": List[str],  # Tools called
            "duration_ms": int
        }
    """
    from datetime import datetime
    start_time = datetime.utcnow()
    
    # Initialize state
    state = AgentState(
        company_id=context["company_id"],
        user_id=context.get("user_id", "unknown"),
        current_user_input=user_message
    )
    
    state.messages.append(Message(
        role="user",
        content=user_message
    ))
    
    logger.info(json.dumps({
        "event": "agent_start",
        "company_id": state.company_id,
        "user_input_length": len(user_message)
    }))
    
    try:
        # Run agent loop with Claude
        final_response = run_agent_loop(state, context)
        
        duration_ms = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        
        logger.info(json.dumps({
            "event": "agent_complete",
            "company_id": state.company_id,
            "tool_trace": state.tool_trace,
            "duration_ms": duration_ms
        }))
        
        return {
            "response": final_response,
            "tool_trace": state.tool_trace,
            "duration_ms": duration_ms
        }
        
    except Exception as e:
        logger.error(json.dumps({
            "event": "agent_error",
            "error": str(e)
        }))
        
        return {
            "response": "I apologize, but I encountered an error processing your request. Please try again or contact support.",
            "tool_trace": state.tool_trace,
            "error": str(e)
        }


def run_agent_loop(state: AgentState, context: Dict[str, Any]) -> str:
    """
    Main agent loop using Claude's tool use capability
    
    This implements a simple agentic loop:
    1. Load conversation history (if enabled)
    2. Send message + tools to Claude
    3. Claude decides which tool to call (or responds directly)
    4. Execute tool
    5. Send tool result back to Claude
    6. Repeat until Claude provides final answer
    7. Save messages to database
    """
    logger.info(f"Starting agent loop for message: '{state.current_user_input}'")
    logger.info(f"Context: {context}")
    
    # Initialize memory manager
    memory = None
    if state.conversation_id:
        memory = ConversationMemory(
            conversation_id=state.conversation_id,
            company_id=state.company_id,
            user_id=state.user_id
        )
        logger.info(f"Memory manager initialized for conversation {state.conversation_id}")
    
    try:
        client = get_anthropic_client()
        logger.info("Anthropic client initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Anthropic client: {e}", exc_info=True)
        raise
    
    # Build messages for Claude
    messages = []
    
    # Load conversation history if enabled
    if memory and state.load_history:
        history = memory.load_history(max_messages=state.max_history_messages)
        if history:
            # Filter to only user and assistant messages for Claude
            for msg in history:
                if msg["role"] in ["user", "assistant"]:
                    messages.append({
                        "role": msg["role"],
                        "content": msg["content"]
                    })
            logger.info(f"Loaded {len(messages)} messages from conversation history")
    
    # Add current user message
    messages.append({
        "role": "user",
        "content": state.current_user_input
    })
    
    # System prompt
    system_prompt = """You are a helpful order support agent for BrightThread Apparel, a B2B custom apparel company.

Your role is to help customers make changes to their existing orders. You have access to tools that check:
- Order details and status
- Whether changes are allowed (policy rules)
- Inventory availability
- Order modification

CRITICAL RULES:
1. ALWAYS call get_order FIRST to verify the order exists and check its status
2. ALWAYS call check_policy BEFORE attempting any changes
3. ONLY call modify_order if check_policy returned allowed=true AND check_inventory returned available=true (for add_items)
4. If a change is blocked, explain WHY and suggest alternatives
5. Be conversational and helpful

Remember: You can only help with existing orders. You cannot create new orders or access orders from other companies."""
    
    # Agent loop (max 10 iterations to prevent infinite loops)
    for iteration in range(10):
        logger.info(f"Agent loop iteration {iteration + 1}")
        
        # Call Claude with tools
        try:
            logger.info(f"Calling Claude API with {len(messages)} messages")
            response = client.messages.create(
                model="claude-sonnet-4-20250514",  # Claude Sonnet 4 (latest)
                max_tokens=1024,
                system=system_prompt,
                tools=TOOLS,
                messages=messages
            )
            logger.info(f"Claude API response received. Stop reason: {response.stop_reason}")
        except Exception as e:
            logger.error(f"Claude API call failed: {e}", exc_info=True)
            return f"I apologize, but I encountered an error communicating with the AI service: {str(e)}"
        
        # Check if Claude wants to use a tool
        if response.stop_reason == "tool_use":
            # Extract tool calls
            tool_uses = [block for block in response.content if block.type == "tool_use"]
            
            # Execute each tool
            tool_results = []
            for tool_use in tool_uses:
                tool_name = tool_use.name
                tool_input = tool_use.input
                tool_use_id = tool_use.id
                
                logger.info(f"Executing tool: {tool_name} with input: {json.dumps(tool_input)}")
                
                # Execute tool
                tool_result = execute_tool(tool_name, tool_input, state, context)
                
                # Track tool call
                state.tool_trace.append(tool_name)
                
                # Format result for Claude
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_use_id,
                    "content": json.dumps(tool_result)
                })
            
            # Add Claude's response and tool results to message history
            messages.append({
                "role": "assistant",
                "content": response.content
            })
            
            messages.append({
                "role": "user",
                "content": tool_results
            })
            
        elif response.stop_reason == "end_turn":
            # Claude provided final answer
            final_text = ""
            for block in response.content:
                if hasattr(block, "text"):
                    final_text += block.text
            
            # Save messages to database
            if memory:
                try:
                    # Save user message
                    memory.save_message("user", state.current_user_input)
                    
                    # Save assistant response
                    memory.save_message("assistant", final_text)
                    
                    logger.info(f"Saved conversation messages to database")
                except Exception as e:
                    logger.error(f"Failed to save messages to database: {e}", exc_info=True)
            
            return final_text
        
        else:
            # Unexpected stop reason
            logger.warning(f"Unexpected stop_reason: {response.stop_reason}")
            break
    
    # Failsafe if loop exhausted
    failsafe_response = "I apologize, but I need more information to complete this request. Could you please clarify what you'd like to do?"
    
    # Save messages even on failsafe
    if memory:
        try:
            memory.save_message("user", state.current_user_input)
            memory.save_message("assistant", failsafe_response)
        except Exception as e:
            logger.error(f"Failed to save failsafe messages: {e}", exc_info=True)
    
    return failsafe_response


def execute_tool(tool_name: str, tool_input: Dict[str, Any], state: AgentState, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute a tool and return the result
    
    Args:
        tool_name: Name of tool to execute
        tool_input: Tool parameters
        state: Current agent state
        context: Security context
        
    Returns:
        Tool result as dictionary
    """
    try:
        if tool_name == "get_order":
            order_id = tool_input["order_id"]
            result = get_order_tool(order_id, context)
            state.order_details = result
            return result
        
        elif tool_name == "list_orders":
            result = list_orders_tool(context)
            return result
        
        elif tool_name == "check_policy":
            order_id = tool_input["order_id"]
            action = tool_input["action"]
            result = check_policy_tool(order_id, action, context)
            state.policy_result = result
            return result
        
        elif tool_name == "check_inventory":
            product = tool_input["product"]
            size = tool_input["size"]
            quantity = tool_input["quantity"]
            result = check_inventory_tool(product, size, quantity, context)
            state.inventory_result = result
            return result
        
        elif tool_name == "modify_order":
            order_id = tool_input["order_id"]
            changes = tool_input["changes"]
            result = modify_order_tool(
                order_id=order_id,
                changes=changes,
                user_input=state.current_user_input,
                tool_trace=state.tool_trace,
                context=context
            )
            state.modification_result = result
            return result
        
        else:
            return {"error": f"Unknown tool: {tool_name}"}
    
    except Exception as e:
        logger.error(f"Tool execution error ({tool_name}): {e}")
        return {"error": str(e)}


def create_agent_graph():
    """
    Create and return the agent graph
    
    For the MVP, we use a simple function-based approach
    instead of a full LangGraph StateGraph
    
    Returns:
        A callable that processes agent state
    """
    class AgentGraph:
        """Simple agent graph wrapper"""
        
        def invoke(self, state_dict: Dict[str, Any]) -> Dict[str, Any]:
            """
            Process a user message through the agent
            
            Args:
                state_dict: Dictionary with agent state
                
            Returns:
                Updated state dictionary
            """
            # Convert dict to AgentState
            state = AgentState(**state_dict)
            
            # Get security context
            context = {
                "company_id": state.company_id,
                "user_id": state.user_id,
            }
            
            # Get user message
            user_message = state.messages[-1]["content"]
            state.current_user_input = user_message
            
            # Run agent loop
            response = run_agent_loop(state, context)
            
            # Add assistant response to messages
            state.messages.append({
                "role": "assistant",
                "content": response
            })
            
            # Return updated state as dict
            return state.model_dump()
    
    return AgentGraph()
