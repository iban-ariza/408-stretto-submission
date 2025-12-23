"""
Agent State Schema

Defines the state that flows through the LangGraph state machine.
Uses Pydantic for type safety and validation.
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class Message(BaseModel):
    """Single message in conversation"""
    role: str  # "user", "assistant", "system", "tool"
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    tool_name: Optional[str] = None  # For tool messages
    tool_result: Optional[Dict[str, Any]] = None


class AgentState(BaseModel):
    """
    Complete agent state for a conversation turn
    
    This state is passed between all nodes in the LangGraph
    """
    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    # Conversation history (can be Message objects or dicts)
    messages: List[Any] = Field(default_factory=list)
    
    # Security context (injected by middleware)
    company_id: int
    user_id: Optional[int] = None
    
    # Current request tracking
    current_user_input: str = ""
    tool_trace: List[str] = Field(default_factory=list)  # Tools called this turn
    
    # Order context (extracted by LLM)
    current_order_id: Optional[int] = None
    extracted_action: Optional[str] = None  # change_size, add_items, cancel, etc.
    extracted_params: Dict[str, Any] = Field(default_factory=dict)
    
    # Tool results (stored for LLM context)
    order_details: Optional[Dict[str, Any]] = None
    policy_result: Optional[Dict[str, Any]] = None
    inventory_result: Optional[Dict[str, Any]] = None
    modification_result: Optional[Dict[str, Any]] = None
    
    # Control flow
    next_action: str = "extract_intent"  # State machine routing
    should_continue: bool = True
    final_response: str = ""
    
    # Metadata
    conversation_id: str = ""
    start_time: datetime = Field(default_factory=datetime.utcnow)
    
    # Memory management
    load_history: bool = True  # Load history on first turn
    max_history_messages: int = 50  # Token management


class ToolCallRequest(BaseModel):
    """Request to call a specific tool"""
    tool_name: str
    parameters: Dict[str, Any]


class ToolCallResponse(BaseModel):
    """Response from a tool call"""
    tool_name: str
    success: bool
    result: Dict[str, Any]
    error: Optional[str] = None


class IntentExtractionResult(BaseModel):
    """Result of LLM intent extraction"""
    order_id: Optional[int] = None
    action: Optional[str] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)
    confidence: str = "high"  # high, medium, low
    needs_clarification: bool = False
    clarification_question: Optional[str] = None

