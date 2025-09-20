#!/usr/bin/env python3
"""
main.py - FastAPI server for Chatbot with Groq Llama 4

This module provides REST API endpoints for chatbot interactions using
LangChain, LangGraph, and Groq's Llama 4 model.
"""

import os
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import uvicorn
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import json

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Import custom modules
from workernode import get_worker, chat_with_llama, stream_chat_with_llama

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Groq Llama 4 Chatbot API",
    description="AI-powered chatbot using LangChain, LangGraph, and Groq's Llama 4 model",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for frontend (must be after routes to avoid conflicts)
# This will be moved after route definitions

# Initialize worker
try:
    worker = get_worker()
    logger.info("Chatbot worker initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize chatbot worker: {e}")
    worker = None

# Request/Response Models
class ChatRequest(BaseModel):
    """Request model for chat endpoints"""
    message: str = Field(..., description="User's message to the chatbot")
    session_id: Optional[str] = Field(default="default", description="Session identifier for conversation tracking")
    mode: Optional[str] = Field(default="general", description="Conversation mode: 'learning', 'interview', or 'general'")
    stream: Optional[bool] = Field(default=False, description="Whether to stream the response")

class ChatResponse(BaseModel):
    """Response model for chat endpoints"""
    response: str = Field(..., description="AI-generated response")
    session_id: str = Field(..., description="Session identifier")
    timestamp: str = Field(..., description="Response timestamp")
    mode: str = Field(..., description="Conversation mode used")
    conversation_length: Optional[int] = Field(None, description="Number of messages in conversation")

class StreamChunk(BaseModel):
    """Model for streaming response chunks"""
    chunk: str = Field(..., description="Response chunk")
    session_id: str = Field(..., description="Session identifier")
    timestamp: str = Field(..., description="Chunk timestamp")
    mode: str = Field(..., description="Conversation mode used")

class ConversationHistory(BaseModel):
    """Model for conversation history"""
    session_id: str = Field(..., description="Session identifier")
    messages: List[Dict[str, Any]] = Field(..., description="List of conversation messages")

class SessionInfo(BaseModel):
    """Model for session information"""
    session_id: str = Field(..., description="Session identifier")
    created_at: str = Field(..., description="Session creation timestamp")
    message_count: int = Field(..., description="Number of messages in session")

# API Endpoints

@app.get("/")
async def root():
    """Serve the HTML frontend"""
    return FileResponse("frontend/index.html")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    if worker is None:
        raise HTTPException(status_code=503, detail="Chatbot worker not available")
    
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "worker_status": "active",
        "groq_api_configured": bool(os.getenv("GROQ_API_KEY"))
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Process a chat message and return AI response
    
    Args:
        request: Chat request containing message, session info, and mode
        
    Returns:
        AI response with metadata
    """
    if worker is None:
        raise HTTPException(status_code=503, detail="Chatbot worker not available")
    
    try:
        # Validate input
        if not request.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # Validate mode
        valid_modes = ["learning", "interview", "general"]
        if request.mode not in valid_modes:
            raise HTTPException(status_code=400, detail=f"Invalid mode. Must be one of: {valid_modes}")
        
        # Get response from worker with mode
        response = chat_with_llama(request.message, request.session_id, request.mode)
        
        return ChatResponse(
            response=response["response"],
            session_id=response["session_id"],
            timestamp=response["timestamp"],
            mode=response["mode"],
            conversation_length=response.get("conversation_length", 0)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    Stream chat response from the AI assistant
    
    Args:
        request: Chat request containing message, session info, and mode
        
    Returns:
        Streaming response
    """
    if worker is None:
        raise HTTPException(status_code=503, detail="Chatbot worker not available")
    
    try:
        # Validate input
        if not request.message.strip():
            raise HTTPException(status_code=400, detail="Message cannot be empty")
        
        # Validate mode
        valid_modes = ["learning", "interview", "general"]
        if request.mode not in valid_modes:
            raise HTTPException(status_code=400, detail=f"Invalid mode. Must be one of: {valid_modes}")
        
        def generate_stream():
            """Generator function for streaming response"""
            try:
                for chunk_data in stream_chat_with_llama(request.message, request.session_id, request.mode):
                    # Format as Server-Sent Events
                    chunk_json = json.dumps(chunk_data)
                    yield f"data: {chunk_json}\n\n"
                
                # Send end signal
                yield "data: [DONE]\n\n"
                
            except Exception as e:
                error_data = {
                    "error": str(e),
                    "session_id": request.session_id,
                    "timestamp": datetime.now().isoformat(),
                    "mode": request.mode
                }
                yield f"data: {json.dumps(error_data)}\n\n"
        
        return StreamingResponse(
            generate_stream(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Content-Type": "text/event-stream"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in streaming chat endpoint: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/history/{session_id}", response_model=ConversationHistory)
async def get_conversation_history(session_id: str):
    """
    Get conversation history for a session
    
    Args:
        session_id: Session identifier
        
    Returns:
        Conversation history
    """
    if worker is None:
        raise HTTPException(status_code=503, detail="Chatbot worker not available")
    
    try:
        history = worker.get_conversation_history(session_id)
        
        return ConversationHistory(
            session_id=session_id,
            messages=history
        )
        
    except Exception as e:
        logger.error(f"Error retrieving conversation history: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.delete("/clear/{session_id}")
async def clear_conversation(session_id: str):
    """
    Clear conversation history for a session
    
    Args:
        session_id: Session identifier
        
    Returns:
        Success status
    """
    if worker is None:
        raise HTTPException(status_code=503, detail="Chatbot worker not available")
    
    try:
        success = worker.clear_conversation(session_id)
        
        if success:
            return {
                "message": f"Conversation cleared for session {session_id}",
                "session_id": session_id,
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to clear conversation")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error clearing conversation: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """
    Delete a session completely
    
    Args:
        session_id: Session identifier
        
    Returns:
        Success status
    """
    if worker is None:
        raise HTTPException(status_code=503, detail="Chatbot worker not available")
    
    if session_id == "default":
        raise HTTPException(status_code=400, detail="Cannot delete the default session")
    
    try:
        # Use the session manager to delete the session
        success = worker.session_manager.delete_session(session_id)
        
        if success:
            return {
                "message": f"Session {session_id} deleted successfully",
                "session_id": session_id,
                "timestamp": datetime.now().isoformat()
            }
        else:
            raise HTTPException(status_code=404, detail="Session not found or failed to delete")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting session: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/sessions")
async def list_sessions():
    """
    List all active sessions with their metadata
    
    Returns:
        List of session information including message counts and activity
    """
    if worker is None:
        raise HTTPException(status_code=503, detail="Chatbot worker not available")
    
    try:
        sessions_data = worker.get_all_sessions()
        return sessions_data
        
    except Exception as e:
        logger.error(f"Error listing sessions: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.post("/sessions/create")
async def create_session(request: dict = None):
    """
    Create a new session with optional custom session ID and mode
    
    Args:
        request: Optional dictionary containing session_id and mode
        
    Returns:
        New session information
    """
    if worker is None:
        raise HTTPException(status_code=503, detail="Chatbot worker not available")
    
    try:
        session_id = None
        mode = "general"
        
        if request:
            session_id = request.get("session_id")
            mode = request.get("mode", "general")
        
        result = worker.create_new_session(session_id, mode)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
            
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating session: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/sessions/{session_id}")
async def get_session_info(session_id: str):
    """
    Get information about a specific session
    
    Args:
        session_id: Session identifier
        
    Returns:
        Session information and conversation history
    """
    if worker is None:
        raise HTTPException(status_code=503, detail="Chatbot worker not available")
    
    try:
        # Get session metadata
        all_sessions = worker.get_all_sessions()
        session_info = None
        
        for session in all_sessions["sessions"]:
            if session["session_id"] == session_id:
                session_info = session
                break
        
        if not session_info:
            raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
        
        # Get conversation history
        history = worker.get_conversation_history(session_id)
        
        return {
            "session_info": session_info,
            "conversation_history": history,
            "timestamp": datetime.now().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving session info: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Handle 404 errors"""
    from fastapi.responses import JSONResponse
    return JSONResponse(
        status_code=404,
        content={
            "error": "Endpoint not found",
            "message": "The requested endpoint does not exist",
            "available_endpoints": [
                "/", "/health", "/chat", "/chat/stream", 
                "/history/{session_id}", "/clear/{session_id}", "/sessions", "/sessions/{session_id}",
                "/sessions/create"
            ]
        }
    )

@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """Handle 500 errors"""
    from fastapi.responses import JSONResponse
    logger.error(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "message": "An unexpected error occurred. Please try again later."
        }
    )

# Mount static files for frontend (after all routes to avoid conflicts)
app.mount("/static", StaticFiles(directory="frontend"), name="static")

# Server startup
if __name__ == "__main__":
    # Get configuration from environment
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", 8000))
    debug = os.getenv("DEBUG", "True").lower() == "true"
    
    logger.info(f"Starting Groq Llama 4 Chatbot API server on {host}:{port}")
    
    try:
        uvicorn.run(
            "main:app",
            host=host,
            port=port,
            reload=debug,
            log_level="info"
        )
    except Exception as e:
        logger.error(f"Failed to start server: {e}")
        exit(1)