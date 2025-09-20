"""
Stateful Session Manager using LangGraph and LangChain
Provides isolated conversation states for each session with proper memory management.
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import uuid
from dataclasses import dataclass, field

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_core.memory import BaseMemory
from langchain_core.chat_history import BaseChatMessageHistory
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class SessionState:
    """
    Represents the state of a conversation session.
    """
    session_id: str
    messages: List[BaseMessage] = field(default_factory=list)
    mode: str = "general"
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_message(self, message: BaseMessage) -> None:
        """Add a message to the session state."""
        self.messages.append(message)
        self.last_activity = datetime.now()
    
    def get_message_count(self) -> int:
        """Get the total number of messages in this session."""
        return len(self.messages)
    
    def clear_messages(self) -> None:
        """Clear all messages from the session."""
        self.messages.clear()
        self.last_activity = datetime.now()

class SessionChatHistory(BaseChatMessageHistory):
    """
    Custom chat history implementation for session-based storage.
    """
    
    def __init__(self, session_id: str, session_manager: 'StatefulSessionManager'):
        self.session_id = session_id
        self.session_manager = session_manager
    
    @property
    def messages(self) -> List[BaseMessage]:
        """Get messages for this session."""
        session = self.session_manager.get_session(self.session_id)
        return session.messages if session else []
    
    def add_message(self, message: BaseMessage) -> None:
        """Add a message to the session."""
        self.session_manager.add_message_to_session(self.session_id, message)
    
    def clear(self) -> None:
        """Clear all messages from the session."""
        self.session_manager.clear_session_messages(self.session_id)

class ConversationState(BaseModel):
    """
    State model for the LangGraph conversation flow.
    """
    session_id: str
    messages: List[BaseMessage]
    mode: str
    current_message: str = ""
    response: str = ""
    
class StatefulSessionManager:
    """
    Manages stateful conversation sessions using LangGraph and LangChain.
    Provides isolated conversation states for each session.
    """
    
    def __init__(self):
        """Initialize the stateful session manager."""
        self.sessions: Dict[str, SessionState] = {}
        self.checkpointer = MemorySaver()
        self.graph = self._create_conversation_graph()
        logger.info("StatefulSessionManager initialized with LangGraph")
    
    def _create_conversation_graph(self) -> StateGraph:
        """
        Create the LangGraph conversation flow.
        
        Returns:
            StateGraph: The conversation graph for processing messages
        """
        # Define the conversation workflow
        workflow = StateGraph(ConversationState)
        
        # Add nodes
        workflow.add_node("process_input", self._process_input_node)
        workflow.add_node("generate_response", self._generate_response_node)
        workflow.add_node("save_state", self._save_state_node)
        
        # Define the flow
        workflow.set_entry_point("process_input")
        workflow.add_edge("process_input", "generate_response")
        workflow.add_edge("generate_response", "save_state")
        workflow.add_edge("save_state", END)
        
        # Compile the graph
        return workflow.compile(checkpointer=self.checkpointer)
    
    def _process_input_node(self, state: ConversationState) -> ConversationState:
        """
        Process the input message and prepare for response generation.
        
        Args:
            state: Current conversation state
            
        Returns:
            ConversationState: Updated state with processed input
        """
        logger.info(f"Processing input for session {state.session_id}")
        
        # Add the human message to the session
        if state.current_message:
            human_message = HumanMessage(content=state.current_message)
            self.add_message_to_session(state.session_id, human_message)
            
            # Update state with current messages
            session = self.get_session(state.session_id)
            if session:
                state.messages = session.messages.copy()
        
        return state
    
    def _generate_response_node(self, state: ConversationState) -> ConversationState:
        """
        Generate AI response based on conversation history.
        
        Args:
            state: Current conversation state
            
        Returns:
            ConversationState: Updated state with generated response
        """
        logger.info(f"Generating response for session {state.session_id}")
        
        # This is where you would integrate with your AI model (Groq, etc.)
        # For now, we'll create a placeholder response
        conversation_context = self._build_conversation_context(state.messages, state.mode)
        
        # Placeholder response - replace with actual AI integration
        response = self._generate_ai_response(conversation_context, state.mode)
        state.response = response
        
        return state
    
    def _save_state_node(self, state: ConversationState) -> ConversationState:
        """
        Save the AI response to the session state.
        
        Args:
            state: Current conversation state
            
        Returns:
            ConversationState: Final state with saved response
        """
        logger.info(f"Saving state for session {state.session_id}")
        
        # Add AI response to session
        if state.response:
            ai_message = AIMessage(content=state.response)
            self.add_message_to_session(state.session_id, ai_message)
        
        return state
    
    def _build_conversation_context(self, messages: List[BaseMessage], mode: str) -> str:
        """
        Build conversation context from message history.
        
        Args:
            messages: List of conversation messages
            mode: Conversation mode (learning, mock_interview, etc.)
            
        Returns:
            str: Formatted conversation context
        """
        context_parts = [f"Mode: {mode}\n"]
        
        for message in messages[-10:]:  # Last 10 messages for context
            role = "Human" if isinstance(message, HumanMessage) else "AI"
            context_parts.append(f"{role}: {message.content}")
        
        return "\n".join(context_parts)
    
    def _generate_ai_response(self, context: str, mode: str) -> str:
        """
        Generate AI response based on context and mode.
        This is a placeholder - integrate with your actual AI model.
        
        Args:
            context: Conversation context
            mode: Conversation mode
            
        Returns:
            str: Generated AI response
        """
        # Placeholder response based on mode
        if mode == "learning":
            return "I'm here to help you learn Excel! What specific topic would you like to explore?"
        elif mode == "mock_interview":
            return "Let's start your Excel interview practice. I'll ask you questions to test your knowledge."
        else:
            return "Hello! How can I assist you with Excel today?"
    
    def create_session(self, session_id: Optional[str] = None, mode: str = "general") -> str:
        """
        Create a new conversation session.
        
        Args:
            session_id: Optional custom session ID
            mode: Conversation mode
            
        Returns:
            str: The created session ID
        """
        if not session_id:
            session_id = f"session_{uuid.uuid4().hex[:8]}"
        
        if session_id in self.sessions:
            logger.warning(f"Session {session_id} already exists")
            return session_id
        
        self.sessions[session_id] = SessionState(
            session_id=session_id,
            mode=mode,
            metadata={"created_via": "stateful_manager"}
        )
        
        logger.info(f"Created new session: {session_id} with mode: {mode}")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[SessionState]:
        """
        Get a session by ID.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Optional[SessionState]: Session state if found
        """
        return self.sessions.get(session_id)
    
    def get_all_sessions(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all sessions with their metadata.
        
        Returns:
            Dict: All sessions with metadata
        """
        sessions_data = {}
        for session_id, session in self.sessions.items():
            sessions_data[session_id] = {
                "session_id": session_id,
                "mode": session.mode,
                "created_at": session.created_at.isoformat(),
                "last_activity": session.last_activity.isoformat(),
                "message_count": session.get_message_count(),
                "metadata": session.metadata
            }
        return sessions_data
    
    def add_message_to_session(self, session_id: str, message: BaseMessage) -> None:
        """
        Add a message to a specific session.
        
        Args:
            session_id: Session identifier
            message: Message to add
        """
        if session_id not in self.sessions:
            logger.warning(f"Session {session_id} not found, creating new session")
            self.create_session(session_id)
        
        self.sessions[session_id].add_message(message)
        logger.info(f"Added message to session {session_id}")
    
    def get_session_messages(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Get all messages for a session in a serializable format.
        
        Args:
            session_id: Session identifier
            
        Returns:
            List[Dict]: List of messages with role and content
        """
        session = self.get_session(session_id)
        if not session:
            return []
        
        messages = []
        for message in session.messages:
            role = "user" if isinstance(message, HumanMessage) else "assistant"
            messages.append({
                "role": role,
                "content": message.content,
                "timestamp": datetime.now().isoformat()  # You might want to store actual timestamps
            })
        
        return messages
    
    def clear_session_messages(self, session_id: str) -> bool:
        """
        Clear all messages from a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            bool: True if successful
        """
        session = self.get_session(session_id)
        if session:
            session.clear_messages()
            logger.info(f"Cleared messages for session {session_id}")
            return True
        return False
    
    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session completely.
        
        Args:
            session_id: Session identifier
            
        Returns:
            bool: True if successful
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
            logger.info(f"Deleted session {session_id}")
            return True
        return False
    
    async def process_message(self, session_id: str, message: str, mode: str = None) -> str:
        """
        Process a message through the LangGraph workflow.
        
        Args:
            session_id: Session identifier
            message: User message
            mode: Optional mode override
            
        Returns:
            str: AI response
        """
        # Ensure session exists
        if session_id not in self.sessions:
            self.create_session(session_id, mode or "general")
        
        session = self.sessions[session_id]
        if mode:
            session.mode = mode
        
        # Create initial state
        initial_state = ConversationState(
            session_id=session_id,
            messages=session.messages.copy(),
            mode=session.mode,
            current_message=message
        )
        
        # Process through the graph
        config = {"configurable": {"thread_id": session_id}}
        result = await self.graph.ainvoke(initial_state, config=config)
        
        return result.response
    
    def get_chat_history(self, session_id: str) -> SessionChatHistory:
        """
        Get a chat history instance for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            SessionChatHistory: Chat history instance
        """
        return SessionChatHistory(session_id, self)