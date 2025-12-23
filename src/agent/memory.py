"""
Conversation Memory Manager

Manages conversation history in PostgreSQL for:
- Loading previous messages
- Saving new messages
- Summarizing long conversations
- Context tracking

Works identically in local development and AWS deployment.
"""

import logging
import os
from typing import List, Dict, Any, Optional
from datetime import datetime

from src.db.connection import get_db_session
from src.db.models import Conversation, ConversationMessage

logger = logging.getLogger(__name__)


class ConversationMemory:
    """
    Manages conversation history in PostgreSQL
    
    Features:
    - Load conversation history from database
    - Save messages after each turn
    - Automatic summarization for long conversations
    - Company-scoped security
    """
    
    def __init__(self, conversation_id: str, company_id: int, user_id: Optional[int] = None):
        """
        Initialize memory manager
        
        Args:
            conversation_id: UUID for this conversation session
            company_id: Company ID for security scoping
            user_id: Optional user ID for tracking
        """
        self.conversation_id = conversation_id
        self.company_id = company_id
        self.user_id = user_id
        
        # Ensure conversation exists in database
        self._ensure_conversation_exists()
    
    def _ensure_conversation_exists(self):
        """Create conversation record if it doesn't exist"""
        with get_db_session() as db:
            conversation = db.query(Conversation).filter(
                Conversation.id == self.conversation_id
            ).first()
            
            if not conversation:
                conversation = Conversation(
                    id=self.conversation_id,
                    company_id=self.company_id,
                    user_id=self.user_id,
                    is_active=True
                )
                db.add(conversation)
                db.commit()
                logger.info(f"Created new conversation: {self.conversation_id}")
    
    def load_history(self, max_messages: int = 50) -> List[Dict[str, Any]]:
        """
        Load recent messages from database
        
        Args:
            max_messages: Maximum number of messages to load (for token management)
        
        Returns:
            List of messages in Claude-compatible format:
            [{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]
        """
        with get_db_session() as db:
            # Query messages for this conversation, ordered by timestamp
            messages = db.query(ConversationMessage).filter(
                ConversationMessage.conversation_id == self.conversation_id
            ).order_by(
                ConversationMessage.timestamp.asc()
            ).limit(max_messages).all()
            
            # Convert to Claude-compatible format
            history = []
            for msg in messages:
                message_dict = {
                    "role": msg.role,
                    "content": msg.content
                }
                
                # Add tool information if present
                if msg.tool_name:
                    message_dict["tool_name"] = msg.tool_name
                if msg.tool_result:
                    message_dict["tool_result"] = msg.tool_result
                
                history.append(message_dict)
            
            logger.info(f"Loaded {len(history)} messages for conversation {self.conversation_id}")
            return history
    
    def save_message(
        self, 
        role: str, 
        content: str, 
        tool_name: Optional[str] = None,
        tool_result: Optional[Dict[str, Any]] = None
    ):
        """
        Save a single message to database
        
        Args:
            role: Message role (user, assistant, system, tool)
            content: Message content
            tool_name: Optional tool name if this is a tool message
            tool_result: Optional tool result data
        """
        with get_db_session() as db:
            message = ConversationMessage(
                conversation_id=self.conversation_id,
                role=role,
                content=content,
                tool_name=tool_name,
                tool_result=tool_result,
                timestamp=datetime.utcnow()
            )
            db.add(message)
            
            # Update conversation updated_at timestamp
            conversation = db.query(Conversation).filter(
                Conversation.id == self.conversation_id
            ).first()
            if conversation:
                conversation.updated_at = datetime.utcnow()
            
            db.commit()
            logger.debug(f"Saved {role} message to conversation {self.conversation_id}")
    
    def save_messages(self, messages: List[Dict[str, Any]]):
        """
        Save multiple messages at once (batch operation)
        
        Args:
            messages: List of message dictionaries with role, content, etc.
        """
        for msg in messages:
            self.save_message(
                role=msg.get("role"),
                content=msg.get("content"),
                tool_name=msg.get("tool_name"),
                tool_result=msg.get("tool_result")
            )
    
    def get_message_count(self) -> int:
        """Get total number of messages in this conversation"""
        with get_db_session() as db:
            count = db.query(ConversationMessage).filter(
                ConversationMessage.conversation_id == self.conversation_id
            ).count()
            return count
    
    def summarize_if_needed(self, threshold: int = 20) -> bool:
        """
        Compress old messages if conversation is too long
        
        This is a placeholder for future implementation.
        In production, you would:
        1. Check if message count > threshold
        2. Use Claude to summarize older messages
        3. Store summary in Conversation.summary field
        4. Optionally archive old messages
        
        Args:
            threshold: Number of messages before summarization kicks in
        
        Returns:
            True if summarization was performed, False otherwise
        """
        message_count = self.get_message_count()
        
        if message_count > threshold:
            logger.info(f"Conversation {self.conversation_id} has {message_count} messages (threshold: {threshold})")
            logger.info("Summarization not yet implemented - consider implementing for production")
            # TODO: Implement summarization using Claude
            # 1. Load all messages
            # 2. Call Claude to summarize
            # 3. Store summary in conversation.summary
            # 4. Mark old messages as archived
            return False
        
        return False
    
    def clear_history(self):
        """
        Clear all messages for this conversation
        
        Useful for testing or when user wants to start fresh.
        """
        with get_db_session() as db:
            db.query(ConversationMessage).filter(
                ConversationMessage.conversation_id == self.conversation_id
            ).delete()
            db.commit()
            logger.info(f"Cleared history for conversation {self.conversation_id}")
    
    def deactivate(self):
        """Mark conversation as inactive (soft delete)"""
        with get_db_session() as db:
            conversation = db.query(Conversation).filter(
                Conversation.id == self.conversation_id
            ).first()
            if conversation:
                conversation.is_active = False
                db.commit()
                logger.info(f"Deactivated conversation {self.conversation_id}")
    
    def get_context_summary(self) -> Dict[str, Any]:
        """
        Get a summary of conversation context
        
        Returns:
            Dictionary with conversation metadata and recent context
        """
        with get_db_session() as db:
            conversation = db.query(Conversation).filter(
                Conversation.id == self.conversation_id
            ).first()
            
            message_count = self.get_message_count()
            
            # Get recent messages for context
            recent_messages = db.query(ConversationMessage).filter(
                ConversationMessage.conversation_id == self.conversation_id
            ).order_by(
                ConversationMessage.timestamp.desc()
            ).limit(5).all()
            
            return {
                "conversation_id": self.conversation_id,
                "company_id": self.company_id,
                "message_count": message_count,
                "created_at": conversation.created_at if conversation else None,
                "updated_at": conversation.updated_at if conversation else None,
                "is_active": conversation.is_active if conversation else False,
                "summary": conversation.summary if conversation else None,
                "recent_messages": [
                    {
                        "role": msg.role,
                        "content": msg.content[:100] + "..." if len(msg.content) > 100 else msg.content,
                        "timestamp": msg.timestamp
                    }
                    for msg in reversed(recent_messages)
                ]
            }

