"""
SQLAlchemy Database Models for Order Support Agent

Defines the database schema for:
- Orders and OrderItems
- Inventory
- Order Change Audit Trail
"""

from datetime import datetime
from enum import Enum as PyEnum
from typing import List

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Enum,
    ForeignKey,
    Text,
    Date,
    Index,
    CheckConstraint,
    Boolean,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship, declarative_base
from pydantic import BaseModel, ConfigDict


Base = declarative_base()


class OrderStatus(str, PyEnum):
    """Order status enum - determines what changes are allowed"""
    CREATED = "CREATED"
    APPROVED = "APPROVED"
    IN_PRODUCTION = "IN_PRODUCTION"
    SHIPPED = "SHIPPED"
    CANCELLED = "CANCELLED"


# =============================================================================
# SQLAlchemy ORM Models
# =============================================================================

class Order(Base):
    """
    Order model with company-scoped access
    
    Security: All queries MUST include WHERE company_id = ?
    """
    __tablename__ = "orders"
    
    id = Column(Integer, primary_key=True)
    company_id = Column(Integer, nullable=False, index=True)
    status = Column(
        Enum(OrderStatus),
        nullable=False,
        default=OrderStatus.CREATED
    )
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_company_status', 'company_id', 'status'),
    )
    
    def __repr__(self):
        return f"<Order(id={self.id}, company_id={self.company_id}, status={self.status})>"


class OrderItem(Base):
    """Order line items - products, sizes, quantities"""
    __tablename__ = "order_items"
    
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    product = Column(String(50), nullable=False)  # shirt, hoodie, hat
    size = Column(String(5), nullable=False)  # S, M, L, XL
    quantity = Column(Integer, nullable=False)
    
    # Relationships
    order = relationship("Order", back_populates="items")
    
    # Constraints
    __table_args__ = (
        CheckConstraint('quantity > 0', name='check_positive_quantity'),
        Index('idx_order_product', 'order_id', 'product', 'size'),
    )
    
    def __repr__(self):
        return f"<OrderItem(id={self.id}, product={self.product}, size={self.size}, qty={self.quantity})>"


class Inventory(Base):
    """
    Product inventory tracking
    
    Used by check_inventory tool to verify stock availability
    """
    __tablename__ = "inventory"
    
    id = Column(Integer, primary_key=True)
    product = Column(String(50), nullable=False, index=True)
    size = Column(String(5), nullable=False, index=True)
    available_quantity = Column(Integer, nullable=False, default=0)
    next_restock = Column(Date, nullable=True)  # When stock will be replenished
    
    # Constraints
    __table_args__ = (
        CheckConstraint('available_quantity >= 0', name='check_non_negative_inventory'),
        Index('idx_product_size', 'product', 'size', unique=True),
    )
    
    def __repr__(self):
        return f"<Inventory(product={self.product}, size={self.size}, qty={self.available_quantity})>"


class OrderChangeAudit(Base):
    """
    Immutable audit log for all order changes
    
    Stores:
    - What was requested (user_input)
    - How it was processed (tool_trace)
    - Who made the change (company_id)
    - When it happened (timestamp)
    
    Critical for legal compliance and debugging
    """
    __tablename__ = "order_change_audit"
    
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, nullable=False)
    company_id = Column(Integer, nullable=False)
    action = Column(String(50), nullable=False)  # change_size, add_items, cancel, etc.
    user_input = Column(Text, nullable=False)  # Raw user message
    tool_trace = Column(JSONB)  # Array of tool names called: ["get_order", "check_policy", ...]
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Indexes
    __table_args__ = (
        Index('idx_audit_order', 'order_id'),
        Index('idx_audit_company', 'company_id'),
        Index('idx_audit_timestamp', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<OrderChangeAudit(id={self.id}, order_id={self.order_id}, action={self.action})>"


class Conversation(Base):
    """
    Conversation session tracking
    
    Stores conversation metadata and provides relationship to messages.
    Each conversation is scoped to a company for security.
    """
    __tablename__ = "conversations"
    
    id = Column(String(36), primary_key=True)  # UUID
    company_id = Column(Integer, nullable=False, index=True)
    user_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    summary = Column(Text, nullable=True)  # For long conversations
    
    # Relationships
    messages = relationship("ConversationMessage", back_populates="conversation", cascade="all, delete-orphan")
    
    # Indexes
    __table_args__ = (
        Index('idx_conversation_company', 'company_id'),
        Index('idx_conversation_active', 'is_active'),
    )
    
    def __repr__(self):
        return f"<Conversation(id={self.id}, company_id={self.company_id}, active={self.is_active})>"


class ConversationMessage(Base):
    """
    Individual messages in a conversation
    
    Stores the complete conversation history including:
    - User messages
    - Assistant responses
    - Tool calls and results
    """
    __tablename__ = "conversation_messages"
    
    id = Column(Integer, primary_key=True)
    conversation_id = Column(String(36), ForeignKey("conversations.id"), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant, system, tool
    content = Column(Text, nullable=False)
    tool_name = Column(String(50), nullable=True)
    tool_result = Column(JSONB, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")
    
    # Indexes
    __table_args__ = (
        Index('idx_message_conversation', 'conversation_id'),
        Index('idx_message_timestamp', 'timestamp'),
    )
    
    def __repr__(self):
        return f"<ConversationMessage(id={self.id}, conversation_id={self.conversation_id}, role={self.role})>"


# =============================================================================
# Pydantic Schemas for API Input/Output (Type Safety)
# =============================================================================

class OrderItemSchema(BaseModel):
    """Pydantic schema for order items"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    product: str
    size: str
    quantity: int


class OrderSchema(BaseModel):
    """Pydantic schema for orders"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    company_id: int
    status: OrderStatus
    items: List[OrderItemSchema]
    created_at: datetime


class InventorySchema(BaseModel):
    """Pydantic schema for inventory"""
    model_config = ConfigDict(from_attributes=True)
    
    product: str
    size: str
    available_quantity: int
    next_restock: str | None = None


class AuditLogSchema(BaseModel):
    """Pydantic schema for audit logs"""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    order_id: int
    company_id: int
    action: str
    user_input: str
    tool_trace: list
    timestamp: datetime

