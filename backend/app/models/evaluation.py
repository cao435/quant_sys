"""
Evaluation models for storing RAGAs and custom evaluation metrics.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, JSON, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum

from ..core.database import Base

class EvaluationType(str, Enum):
    """Evaluation type enumeration."""
    RAGAS = "ragas"
    CUSTOM = "custom"
    USER_FEEDBACK = "user_feedback"
    AUTOMATED = "automated"

class EvaluationRun(Base):
    """Model for evaluation runs."""
    
    __tablename__ = "evaluation_runs"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Run identification
    run_id = Column(String(100), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    
    # Evaluation configuration
    evaluation_type = Column(String(50), nullable=False)
    metrics = Column(JSON, nullable=True)  # List of metrics evaluated
    dataset_size = Column(Integer, default=0)
    
    # Model information
    model_name = Column(String(100), nullable=True)
    embedding_model = Column(String(100), nullable=True)
    retrieval_config = Column(JSON, nullable=True)
    
    # Results summary
    overall_score = Column(Float, nullable=True)
    status = Column(String(50), default="running")  # running, completed, failed
    
    # Performance metrics
    total_questions = Column(Integer, default=0)
    completed_questions = Column(Integer, default=0)
    failed_questions = Column(Integer, default=0)
    
    # Timing information
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    total_duration = Column(Float, nullable=True)  # Seconds
    
    # Error information
    error_message = Column(Text, nullable=True)
    error_count = Column(Integer, default=0)
    
    # Additional metadata
    run_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    evaluations = relationship("EvaluationResult", back_populates="run", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<EvaluationRun(run_id='{self.run_id}', type='{self.evaluation_type}')>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert evaluation run to dictionary."""
        return {
            "id": self.id,
            "run_id": self.run_id,
            "name": self.name,
            "description": self.description,
            "evaluation_type": self.evaluation_type,
            "metrics": self.metrics,
            "dataset_size": self.dataset_size,
            "model_name": self.model_name,
            "embedding_model": self.embedding_model,
            "retrieval_config": self.retrieval_config,
            "overall_score": self.overall_score,
            "status": self.status,
            "total_questions": self.total_questions,
            "completed_questions": self.completed_questions,
            "failed_questions": self.failed_questions,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "total_duration": self.total_duration,
            "error_message": self.error_message,
            "error_count": self.error_count,
            "run_metadata": self.run_metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

class EvaluationResult(Base):
    """Model for individual evaluation results."""
    
    __tablename__ = "evaluation_results"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Result identification
    result_id = Column(String(100), unique=True, index=True, nullable=False)
    run_id = Column(Integer, ForeignKey("evaluation_runs.id"), nullable=False, index=True)
    
    # Question and answer
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=True)
    ground_truth = Column(Text, nullable=True)
    
    # Context information
    contexts = Column(JSON, nullable=True)  # List of retrieved contexts
    context_papers = Column(JSON, nullable=True)  # List of paper IDs
    retrieved_chunks = Column(JSON, nullable=True)  # List of chunk IDs
    
    # RAGAs metrics
    context_precision = Column(Float, nullable=True)
    context_recall = Column(Float, nullable=True)
    faithfulness = Column(Float, nullable=True)
    answer_relevancy = Column(Float, nullable=True)
    
    # Custom metrics
    response_time = Column(Float, nullable=True)  # Seconds
    retrieval_accuracy = Column(Float, nullable=True)
    citation_accuracy = Column(Float, nullable=True)
    completeness_score = Column(Float, nullable=True)
    
    # Overall scores
    overall_score = Column(Float, nullable=True)
    quality_score = Column(Float, nullable=True)
    
    # Processing information
    tokens_used = Column(Integer, default=0)
    cost = Column(Float, default=0.0)
    processing_time = Column(Float, default=0.0)
    
    # Error information
    has_error = Column(Boolean, default=False)
    error_message = Column(Text, nullable=True)
    error_type = Column(String(50), nullable=True)
    
    # Additional scores and metadata
    similarity_scores = Column(JSON, nullable=True)
    confidence_intervals = Column(JSON, nullable=True)
    run_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    run = relationship("EvaluationRun", back_populates="evaluations")
    
    def __repr__(self):
        return f"<EvaluationResult(result_id='{self.result_id}', overall_score={self.overall_score})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert evaluation result to dictionary."""
        return {
            "id": self.id,
            "result_id": self.result_id,
            "run_id": self.run_id,
            "question": self.question,
            "answer": self.answer,
            "ground_truth": self.ground_truth,
            "contexts": self.contexts,
            "context_papers": self.context_papers,
            "retrieved_chunks": self.retrieved_chunks,
            "context_precision": self.context_precision,
            "context_recall": self.context_recall,
            "faithfulness": self.faithfulness,
            "answer_relevancy": self.answer_relevancy,
            "response_time": self.response_time,
            "retrieval_accuracy": self.retrieval_accuracy,
            "citation_accuracy": self.citation_accuracy,
            "completeness_score": self.completeness_score,
            "overall_score": self.overall_score,
            "quality_score": self.quality_score,
            "tokens_used": self.tokens_used,
            "cost": self.cost,
            "processing_time": self.processing_time,
            "has_error": self.has_error,
            "error_message": self.error_message,
            "error_type": self.error_type,
            "similarity_scores": self.similarity_scores,
            "confidence_intervals": self.confidence_intervals,
            "run_metadata": self.run_metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

class UserFeedback(Base):
    """Model for user feedback on responses."""
    
    __tablename__ = "user_feedback"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Feedback identification
    feedback_id = Column(String(100), unique=True, index=True, nullable=False)
    message_id = Column(String(100), nullable=True, index=True)  # Related chat message
    session_id = Column(String(100), nullable=True, index=True)
    
    # User information
    user_id = Column(String(100), nullable=True, index=True)
    user_name = Column(String(100), nullable=True)
    
    # Feedback content
    rating = Column(Integer, nullable=True)  # 1-5 scale
    feedback_text = Column(Text, nullable=True)
    feedback_type = Column(String(50), nullable=True)  # positive, negative, suggestion
    
    # Specific feedback categories
    accuracy_rating = Column(Integer, nullable=True)
    relevance_rating = Column(Integer, nullable=True)
    completeness_rating = Column(Integer, nullable=True)
    clarity_rating = Column(Integer, nullable=True)
    helpfulness_rating = Column(Integer, nullable=True)
    
    # Binary feedback
    is_helpful = Column(Boolean, nullable=True)
    is_accurate = Column(Boolean, nullable=True)
    is_relevant = Column(Boolean, nullable=True)
    
    # Issues reported
    reported_issues = Column(JSON, nullable=True)  # List of issue types
    suggested_improvements = Column(Text, nullable=True)
    
    # Context information
    question_context = Column(Text, nullable=True)
    answer_context = Column(Text, nullable=True)
    
    # Additional metadata
    run_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<UserFeedback(feedback_id='{self.feedback_id}', rating={self.rating})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert user feedback to dictionary."""
        return {
            "id": self.id,
            "feedback_id": self.feedback_id,
            "message_id": self.message_id,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "user_name": self.user_name,
            "rating": self.rating,
            "feedback_text": self.feedback_text,
            "feedback_type": self.feedback_type,
            "accuracy_rating": self.accuracy_rating,
            "relevance_rating": self.relevance_rating,
            "completeness_rating": self.completeness_rating,
            "clarity_rating": self.clarity_rating,
            "helpfulness_rating": self.helpfulness_rating,
            "is_helpful": self.is_helpful,
            "is_accurate": self.is_accurate,
            "is_relevant": self.is_relevant,
            "reported_issues": self.reported_issues,
            "suggested_improvements": self.suggested_improvements,
            "question_context": self.question_context,
            "answer_context": self.answer_context,
            "run_metadata": self.run_metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }
