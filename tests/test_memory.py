"""
Tests for Conversation Memory

Tests the memory manager's ability to:
- Load conversation history
- Save messages
- Handle multi-turn conversations
- Manage conversation lifecycle
"""

import pytest
import uuid
from datetime import datetime

from src.agent.memory import ConversationMemory
from src.agent.state import AgentState
from src.agent.graph import create_agent_graph
from src.db.connection import get_db_session
from src.db.models import Conversation, ConversationMessage


class TestConversationMemory:
    """Test suite for conversation memory functionality"""
    
    @pytest.fixture(autouse=True)
    def setup_teardown(self):
        """Setup and teardown for each test"""
        # Setup: Create a unique conversation ID for each test
        self.conversation_id = str(uuid.uuid4())
        self.company_id = 1
        
        yield
        
        # Teardown: Clean up test conversation data
        with get_db_session() as db:
            db.query(ConversationMessage).filter(
                ConversationMessage.conversation_id == self.conversation_id
            ).delete()
            db.query(Conversation).filter(
                Conversation.id == self.conversation_id
            ).delete()
            db.commit()
    
    def test_create_conversation(self):
        """Test that conversation is created automatically"""
        memory = ConversationMemory(self.conversation_id, self.company_id)
        
        # Verify conversation exists in database
        with get_db_session() as db:
            conversation = db.query(Conversation).filter(
                Conversation.id == self.conversation_id
            ).first()
            
            assert conversation is not None
            assert conversation.company_id == self.company_id
            assert conversation.is_active is True
    
    def test_save_and_load_messages(self):
        """Test saving and loading conversation messages"""
        memory = ConversationMemory(self.conversation_id, self.company_id)
        
        # Save some messages
        memory.save_message("user", "Hello, I need help with my order")
        memory.save_message("assistant", "I'd be happy to help! What's your order number?")
        memory.save_message("user", "It's order #1001")
        
        # Load messages
        history = memory.load_history()
        
        assert len(history) == 3
        assert history[0]["role"] == "user"
        assert history[0]["content"] == "Hello, I need help with my order"
        assert history[1]["role"] == "assistant"
        assert history[2]["role"] == "user"
        assert history[2]["content"] == "It's order #1001"
    
    def test_message_count(self):
        """Test getting message count"""
        memory = ConversationMemory(self.conversation_id, self.company_id)
        
        # Initially should be 0
        assert memory.get_message_count() == 0
        
        # Add messages
        memory.save_message("user", "Message 1")
        memory.save_message("assistant", "Response 1")
        memory.save_message("user", "Message 2")
        
        # Should now be 3
        assert memory.get_message_count() == 3
    
    def test_clear_history(self):
        """Test clearing conversation history"""
        memory = ConversationMemory(self.conversation_id, self.company_id)
        
        # Add messages
        memory.save_message("user", "Test message 1")
        memory.save_message("assistant", "Test response 1")
        
        assert memory.get_message_count() == 2
        
        # Clear history
        memory.clear_history()
        
        assert memory.get_message_count() == 0
    
    def test_deactivate_conversation(self):
        """Test deactivating a conversation"""
        memory = ConversationMemory(self.conversation_id, self.company_id)
        
        # Deactivate
        memory.deactivate()
        
        # Verify in database
        with get_db_session() as db:
            conversation = db.query(Conversation).filter(
                Conversation.id == self.conversation_id
            ).first()
            
            assert conversation.is_active is False
    
    def test_context_summary(self):
        """Test getting conversation context summary"""
        memory = ConversationMemory(self.conversation_id, self.company_id)
        
        # Add some messages
        memory.save_message("user", "Hello")
        memory.save_message("assistant", "Hi there!")
        
        # Get summary
        summary = memory.get_context_summary()
        
        assert summary["conversation_id"] == self.conversation_id
        assert summary["company_id"] == self.company_id
        assert summary["message_count"] == 2
        assert summary["is_active"] is True
        assert len(summary["recent_messages"]) == 2
    
    def test_max_messages_limit(self):
        """Test that load_history respects max_messages limit"""
        memory = ConversationMemory(self.conversation_id, self.company_id)
        
        # Add 10 messages
        for i in range(10):
            memory.save_message("user" if i % 2 == 0 else "assistant", f"Message {i}")
        
        # Load with limit of 5
        history = memory.load_history(max_messages=5)
        
        assert len(history) == 5
        # Should get the first 5 messages (oldest first)
        assert "Message 0" in history[0]["content"]
        assert "Message 4" in history[4]["content"]
    
    def test_tool_message_storage(self):
        """Test storing messages with tool information"""
        memory = ConversationMemory(self.conversation_id, self.company_id)
        
        # Save a tool message
        tool_result = {"order_id": 1001, "status": "CREATED"}
        memory.save_message(
            "tool",
            "Tool execution result",
            tool_name="get_order",
            tool_result=tool_result
        )
        
        # Load and verify
        history = memory.load_history()
        
        assert len(history) == 1
        assert history[0]["role"] == "tool"
        assert history[0]["tool_name"] == "get_order"
        assert history[0]["tool_result"] == tool_result


class TestMultiTurnConversation:
    """Test multi-turn conversations with the agent"""
    
    @pytest.fixture(autouse=True)
    def setup_teardown(self):
        """Setup and teardown for each test"""
        self.conversation_id = str(uuid.uuid4())
        self.company_id = 1
        
        yield
        
        # Cleanup
        with get_db_session() as db:
            db.query(ConversationMessage).filter(
                ConversationMessage.conversation_id == self.conversation_id
            ).delete()
            db.query(Conversation).filter(
                Conversation.id == self.conversation_id
            ).delete()
            db.commit()
    
    @pytest.fixture
    def agent_graph(self):
        """Create agent graph for testing"""
        return create_agent_graph()
    
    def run_agent_with_memory(self, agent_graph, message: str) -> dict:
        """Helper to run agent with conversation memory"""
        state = AgentState(
            messages=[{"role": "user", "content": message}],
            company_id=self.company_id,
            conversation_id=self.conversation_id,
            tool_trace=[],
            context={}
        )
        
        result = agent_graph.invoke(state.model_dump())
        return result
    
    def test_multi_turn_order_inquiry(self, agent_graph):
        """
        Test a multi-turn conversation about an order
        
        Turn 1: Ask about order status
        Turn 2: Reference the same order without repeating order number
        """
        print("\n" + "=" * 60)
        print("TEST: Multi-Turn Order Inquiry")
        print("=" * 60)
        
        # Turn 1: Initial inquiry
        result1 = self.run_agent_with_memory(agent_graph, "What's the status of order #1001?")
        print(f"Turn 1 response: {result1.get('response', '')[:100]}...")
        
        # Verify conversation was saved
        memory = ConversationMemory(self.conversation_id, self.company_id)
        assert memory.get_message_count() >= 2  # At least user + assistant
        
        # Turn 2: Follow-up question (should remember order #1001)
        result2 = self.run_agent_with_memory(agent_graph, "Can I change the size to large?")
        print(f"Turn 2 response: {result2.get('response', '')[:100]}...")
        
        # Verify more messages were saved
        assert memory.get_message_count() >= 4  # Previous 2 + new 2
        
        # Load history and verify context
        history = memory.load_history()
        assert any("1001" in msg["content"] for msg in history)
        
        print("✅ Multi-turn conversation test PASSED")
    
    def test_conversation_context_maintained(self, agent_graph):
        """
        Test that conversation context is maintained across turns
        
        The agent should remember what was discussed previously
        """
        print("\n" + "=" * 60)
        print("TEST: Conversation Context Maintained")
        print("=" * 60)
        
        # Turn 1: Ask about an order
        result1 = self.run_agent_with_memory(agent_graph, "Tell me about order #1001")
        print(f"Turn 1: Asked about order #1001")
        
        # Turn 2: Ask a follow-up that requires context
        result2 = self.run_agent_with_memory(agent_graph, "What items are in that order?")
        print(f"Turn 2: Asked about items (should know we mean order #1001)")
        
        # Verify conversation history
        memory = ConversationMemory(self.conversation_id, self.company_id)
        history = memory.load_history()
        
        # Should have messages from both turns
        assert len(history) >= 4
        
        # First turn should mention order #1001
        assert any("1001" in msg["content"] for msg in history[:2])
        
        print("✅ Context maintained test PASSED")
    
    def test_new_conversation_isolation(self, agent_graph):
        """
        Test that new conversations don't see old conversation history
        """
        print("\n" + "=" * 60)
        print("TEST: New Conversation Isolation")
        print("=" * 60)
        
        # Conversation 1
        conv1_id = str(uuid.uuid4())
        state1 = AgentState(
            messages=[{"role": "user", "content": "Show me order #1001"}],
            company_id=self.company_id,
            conversation_id=conv1_id,
            tool_trace=[],
            context={}
        )
        
        result1 = agent_graph.invoke(state1.model_dump())
        print(f"Conversation 1: Asked about order #1001")
        
        # Conversation 2 (new conversation)
        conv2_id = str(uuid.uuid4())
        memory2 = ConversationMemory(conv2_id, self.company_id)
        
        # Should have no history
        history2 = memory2.load_history()
        assert len(history2) == 0
        
        print("✅ Conversation isolation test PASSED")
        
        # Cleanup
        with get_db_session() as db:
            for conv_id in [conv1_id, conv2_id]:
                db.query(ConversationMessage).filter(
                    ConversationMessage.conversation_id == conv_id
                ).delete()
                db.query(Conversation).filter(
                    Conversation.id == conv_id
                ).delete()
            db.commit()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

