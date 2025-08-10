"""
Chat models for storing conversation history and messages.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, JSON, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

from ..core.database import Base

class MessageRole(str, Enum):
    """Message role enumeration."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

class ChatSession(Base):
    """Model for chat sessions."""
    
    __tablename__ = "chat_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Session information
    session_id = Column(String(100), unique=True, index=True, nullable=False)
    title = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    
    # User information (if authentication is implemented)
    user_id = Column(String(100), nullable=True, index=True)
    user_name = Column(String(100), nullable=True)
    
    # Session metadata
    message_count = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    total_cost = Column(Float, default=0.0)
    
    # Session status
    is_active = Column(Boolean, default=True)
    is_archived = Column(Boolean, default=False)
    
    # Configuration
    model_name = Column(String(100), nullable=True)
    temperature = Column(Float, default=0.7)
    max_tokens = Column(Integer, default=1000)
    
    # Additional settings
    system_prompt = Column(Text, nullable=True)
    context_window = Column(Integer, default=4000)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    last_message_at = Column(DateTime, nullable=True)
    
    # Relationships
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<ChatSession(session_id='{self.session_id}', title='{self.title}')>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert session to dictionary."""
        return {
            "id": self.id,
            "session_id": self.session_id,
            "title": self.title,
            "description": self.description,
            "user_id": self.user_id,
            "user_name": self.user_name,
            "message_count": self.message_count,
            "total_tokens": self.total_tokens,
            "total_cost": self.total_cost,
            "is_active": self.is_active,
            "is_archived": self.is_archived,
            "model_name": self.model_name,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "system_prompt": self.system_prompt,
            "context_window": self.context_window,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "last_message_at": self.last_message_at.isoformat() if self.last_message_at else None
        }

class ChatMessage(Base):
    """Model for chat messages."""
    
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Message identification
    message_id = Column(String(100), unique=True, index=True, nullable=False)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False, index=True)
    
    # Message content
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    
    # Message metadata
    message_index = Column(Integer, nullable=False)  # Order in conversation
    parent_message_id = Column(String(100), nullable=True)  # For threading
    
    # Processing information
    tokens_used = Column(Integer, default=0)
    processing_time = Column(Float, default=0.0)  # Seconds
    cost = Column(Float, default=0.0)
    
    # Context information
    context_papers = Column(JSON, nullable=True)  # List of paper IDs used as context
    retrieved_chunks = Column(JSON, nullable=True)  # List of chunk IDs retrieved
    similarity_scores = Column(JSON, nullable=True)  # Similarity scores for retrieved chunks
    
    # Quality metrics
    confidence_score = Column(Float, nullable=True)
    relevance_score = Column(Float, nullable=True)
    helpfulness_score = Column(Float, nullable=True)
    
    # User feedback
    user_rating = Column(Integer, nullable=True)  # 1-5 rating
    user_feedback = Column(Text, nullable=True)
    is_helpful = Column(Boolean, nullable=True)
    
    # Error handling
    has_error = Column(Boolean, default=False)
    error_message = Column(Text, nullable=True)
    error_type = Column(String(50), nullable=True)
    
    # Additional metadata
    message_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    session = relationship("ChatSession", back_populates="messages")
    
    def __repr__(self):
        return f"<ChatMessage(message_id='{self.message_id}', role='{self.role}')>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return {
            "id": self.id,
            "message_id": self.message_id,
            "session_id": self.session_id,
            "role": self.role,
            "content": self.content,
            "message_index": self.message_index,
            "parent_message_id": self.parent_message_id,
            "tokens_used": self.tokens_used,
            "processing_time": self.processing_time,
            "cost": self.cost,
            "context_papers": self.context_papers,
            "retrieved_chunks": self.retrieved_chunks,
            "similarity_scores": self.similarity_scores,
            "confidence_score": self.confidence_score,
            "relevance_score": self.relevance_score,
            "helpfulness_score": self.helpfulness_score,
            "user_rating": self.user_rating,
            "user_feedback": self.user_feedback,
            "is_helpful": self.is_helpful,
            "has_error": self.has_error,
            "error_message": self.error_message,
            "error_type": self.error_type,
            "message_metadata": self.message_metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }
