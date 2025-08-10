"""
API endpoints for chat functionality.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import logging
import json

from ...core.database import get_async_db
from ...models.chat import ChatSession, ChatMessage, MessageRole
from ...core.config import settings
from ...services.rag_chat_service import RAGChatService

router = APIRouter()
logger = logging.getLogger(__name__)

# Pydantic models for request/response
from pydantic import BaseModel

class ChatMessageRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    context_papers: Optional[List[str]] = None  # List of arXiv IDs for context
    model_name: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None

class ChatMessageResponse(BaseModel):
    message_id: str
    session_id: str
    response: str
    context_papers: Optional[List[str]] = None
    retrieved_chunks: Optional[List[str]] = None
    processing_time: float
    tokens_used: int

class ChatSessionCreate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    system_prompt: Optional[str] = None
    model_name: Optional[str] = None
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 1000

@router.post("/sessions", response_model=Dict[str, Any])
async def create_chat_session(
    session_data: ChatSessionCreate,
    db: Session = Depends(get_async_db)
):
    """
    Create a new chat session.
    """
    try:
        # Generate session ID
        session_id = str(uuid.uuid4())
        
        # Create session
        session = ChatSession(
            session_id=session_id,
            title=session_data.title or f"Chat Session {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            description=session_data.description,
            system_prompt=session_data.system_prompt,
            model_name=session_data.model_name or settings.SILICON_FLOW_CHAT_MODEL,
            temperature=session_data.temperature or 0.7,
            max_tokens=session_data.max_tokens or 1000
        )
        
        db.add(session)
        db.commit()
        db.refresh(session)
        
        return session.to_dict()
        
    except Exception as e:
        logger.error(f"Error creating chat session: {e}")
        raise HTTPException(status_code=500, detail="Failed to create chat session")

@router.get("/sessions", response_model=List[Dict[str, Any]])
async def list_chat_sessions(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    user_id: Optional[str] = Query(None),
    is_active: bool = Query(True),
    db: Session = Depends(get_async_db)
):
    """
    List chat sessions.
    """
    try:
        query = db.query(ChatSession)
        
        if user_id:
            query = query.filter(ChatSession.user_id == user_id)
        
        query = query.filter(ChatSession.is_active == is_active)
        query = query.order_by(ChatSession.updated_at.desc())
        
        sessions = query.offset(skip).limit(limit).all()
        
        return [session.to_dict() for session in sessions]
        
    except Exception as e:
        logger.error(f"Error listing chat sessions: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/sessions/{session_id}", response_model=Dict[str, Any])
async def get_chat_session(
    session_id: str,
    include_messages: bool = Query(False),
    db: Session = Depends(get_async_db)
):
    """
    Get a specific chat session.
    """
    try:
        session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        session_data = session.to_dict()
        
        if include_messages:
            messages = db.query(ChatMessage).filter(
                ChatMessage.session_id == session.id
            ).order_by(ChatMessage.message_index).all()
            
            session_data["messages"] = [msg.to_dict() for msg in messages]
        
        return session_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chat session {session_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/sessions/{session_id}/messages", response_model=Dict[str, Any])
async def send_chat_message(
    session_id: str,
    message_data: ChatMessageRequest,
    db: Session = Depends(get_async_db)
):
    """
    Send a message in a chat session using RAG service.
    """
    try:
        # Get session
        session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        # Initialize RAG service
        rag_service = RAGChatService()
        
        try:
            # Process message through RAG pipeline
            rag_result = await rag_service.process_chat_message(
                message=message_data.message,
                session_id=session_id,
                context_papers=message_data.context_papers,
                model_name=message_data.model_name or session.model_name,
                temperature=message_data.temperature or session.temperature,
                max_tokens=message_data.max_tokens or session.max_tokens
            )
            
            if not rag_result['success']:
                raise Exception(f"RAG processing failed: {rag_result.get('error')}")
            
            return {
                "message_id": str(uuid.uuid4()),
                "session_id": session_id,
                "response": rag_result['response'],
                "context_papers": rag_result['context_papers'],
                "retrieved_chunks": rag_result['retrieved_chunks'],
                "similarity_scores": rag_result['similarity_scores'],
                "processing_time": rag_result['processing_time'],
                "tokens_used": rag_result['tokens_used'],
                "context_summary": rag_result['context_summary']
            }
            
        finally:
            await rag_service.close()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sending chat message: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """
    WebSocket endpoint for real-time chat communication.
    """
    await websocket.accept()
    
    try:
        # Initialize RAG service
        rag_service = RAGChatService()
        
        try:
            while True:
                # Receive message from client
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                if message_data.get('type') == 'message':
                    # Process message through RAG pipeline
                    rag_result = await rag_service.process_chat_message(
                        message=message_data['content'],
                        session_id=session_id,
                        context_papers=message_data.get('context_papers'),
                        model_name=message_data.get('model_name'),
                        temperature=message_data.get('temperature', 0.7),
                        max_tokens=message_data.get('max_tokens', 1000)
                    )
                    
                    # Send response back to client
                    await websocket.send_text(json.dumps({
                        'type': 'response',
                        'success': rag_result['success'],
                        'response': rag_result.get('response', ''),
                        'context_papers': rag_result.get('context_papers', []),
                        'retrieved_chunks': rag_result.get('retrieved_chunks', []),
                        'similarity_scores': rag_result.get('similarity_scores', []),
                        'processing_time': rag_result.get('processing_time', 0),
                        'tokens_used': rag_result.get('tokens_used', 0),
                        'context_summary': rag_result.get('context_summary', {}),
                        'error': rag_result.get('error')
                    }))
                
                elif message_data.get('type') == 'ping':
                    await websocket.send_text(json.dumps({'type': 'pong'}))
                    
        finally:
            await rag_service.close()
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for session {session_id}")
    except Exception as e:
        logger.error(f"WebSocket error for session {session_id}: {e}")
        try:
            await websocket.send_text(json.dumps({
                'type': 'error',
                'error': str(e)
            }))
        except:
            pass

@router.get("/sessions/{session_id}/messages", response_model=List[Dict[str, Any]])
async def get_chat_messages(
    session_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_async_db)
):
    """
    Get messages for a chat session.
    """
    try:
        # Check if session exists
        session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        # Get messages
        messages = db.query(ChatMessage).filter(
            ChatMessage.session_id == session.id
        ).order_by(ChatMessage.message_index).offset(skip).limit(limit).all()
        
        return [message.to_dict() for message in messages]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chat messages: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.delete("/sessions/{session_id}")
async def delete_chat_session(
    session_id: str,
    db: Session = Depends(get_async_db)
):
    """
    Delete a chat session and all its messages.
    """
    try:
        # Get session
        session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        # Delete messages first (due to foreign key constraint)
        db.query(ChatMessage).filter(ChatMessage.session_id == session.id).delete()
        
        # Delete session
        db.delete(session)
        db.commit()
        
        return {"message": f"Chat session {session_id} deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting chat session {session_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/sessions/{session_id}/feedback")
async def submit_message_feedback(
    session_id: str,
    message_id: str,
    rating: int = Query(..., ge=1, le=5),
    feedback: Optional[str] = Query(None),
    is_helpful: Optional[bool] = Query(None),
    db: Session = Depends(get_async_db)
):
    """
    Submit feedback for a chat message.
    """
    try:
        # Get message
        message = db.query(ChatMessage).filter(
            ChatMessage.message_id == message_id
        ).first()
        
        if not message:
            raise HTTPException(status_code=404, detail="Message not found")
        
        # Update message with feedback
        message.user_rating = rating
        message.user_feedback = feedback
        message.is_helpful = is_helpful
        message.updated_at = datetime.now()
        
        db.commit()
        
        return {
            "message": "Feedback submitted successfully",
            "message_id": message_id,
            "rating": rating
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting feedback: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/sessions/{session_id}/suggestions")
async def get_chat_suggestions(
    session_id: str,
    limit: int = Query(5, ge=1, le=10),
    db: Session = Depends(get_async_db)
):
    """
    Get suggested follow-up questions for a chat session.
    """
    try:
        # Check if session exists
        session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        # Initialize RAG service for suggestions
        rag_service = RAGChatService()
        
        try:
            suggestions = await rag_service.get_chat_suggestions(session_id, limit)
            return {"suggestions": suggestions}
        finally:
            await rag_service.close()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chat suggestions: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/sessions/{session_id}/export")
async def export_chat_session(
    session_id: str,
    format: str = Query("json", regex="^(json|txt|md)$"),
    db: Session = Depends(get_async_db)
):
    """
    Export chat session in various formats.
    """
    try:
        # Get session with messages
        session = db.query(ChatSession).filter(
            ChatSession.session_id == session_id
        ).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
        
        # Get messages
        messages = db.query(ChatMessage).filter(
            ChatMessage.session_id == session.id
        ).order_by(ChatMessage.message_index).all()
        
        if format == "json":
            return {
                "session": session.to_dict(),
                "messages": [msg.to_dict() for msg in messages]
            }
        elif format == "txt":
            content = f"Chat Session: {session.title}\n"
            content += f"Created: {session.created_at}\n"
            content += f"Messages: {session.message_count}\n\n"
            
            for msg in messages:
                content += f"[{msg.role.upper()}] {msg.content}\n\n"
            
            return {"content": content, "filename": f"chat_{session_id}.txt"}
        elif format == "md":
            content = f"# Chat Session: {session.title}\n\n"
            content += f"**Created:** {session.created_at}\n"
            content += f"**Messages:** {session.message_count}\n\n"
            
            for msg in messages:
                content += f"## {msg.role.title()}\n\n{msg.content}\n\n"
            
            return {"content": content, "filename": f"chat_{session_id}.md"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting chat session: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/search/history")
async def search_chat_history(
    query: str = Query(..., min_length=1),
    session_id: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_async_db)
):
    """
    Search through chat history.
    """
    try:
        # Build search query
        search_query = db.query(ChatMessage).filter(
            ChatMessage.content.ilike(f"%{query}%")
        )
        
        if session_id:
            session = db.query(ChatSession).filter(
                ChatSession.session_id == session_id
            ).first()
            if session:
                search_query = search_query.filter(ChatMessage.session_id == session.id)
        
        # Execute search
        results = search_query.order_by(ChatMessage.created_at.desc()).limit(limit).all()
        
        # Format results
        formatted_results = []
        for msg in results:
            session_info = db.query(ChatSession).filter(
                ChatSession.id == msg.session_id
            ).first()
            
            formatted_results.append({
                "message_id": msg.message_id,
                "content": msg.content,
                "role": msg.role,
                "session_id": session_info.session_id if session_info else None,
                "session_title": session_info.title if session_info else None,
                "created_at": msg.created_at.isoformat(),
                "relevance_score": self._calculate_relevance_score(msg.content, query)
            })
        
        # Sort by relevance
        formatted_results.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        return {
            "query": query,
            "results": formatted_results,
            "total_found": len(formatted_results)
        }
        
    except Exception as e:
        logger.error(f"Error searching chat history: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

def _calculate_relevance_score(self, content: str, query: str) -> float:
    """
    Calculate relevance score for search results.
    """
    content_lower = content.lower()
    query_lower = query.lower()
    
    # Simple relevance scoring
    exact_matches = content_lower.count(query_lower)
    word_matches = sum(1 for word in query_lower.split() if word in content_lower)
    
    return exact_matches * 2 + word_matches
