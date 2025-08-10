"""
API endpoints for evaluation functionality using RAGAs.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from datetime import datetime
import uuid
import logging
import asyncio

from ...core.database import get_async_db, AsyncSessionLocal
from ...models.evaluation import EvaluationRun, EvaluationResult, UserFeedback, EvaluationType
from ...core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

# Pydantic models
from pydantic import BaseModel

class EvaluationRunCreate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    evaluation_type: str = "ragas"
    metrics: Optional[List[str]] = None
    dataset_size: Optional[int] = 100
    model_name: Optional[str] = None

class EvaluationRequest(BaseModel):
    question: str
    answer: str
    contexts: List[str]
    ground_truth: Optional[str] = None

class UserFeedbackCreate(BaseModel):
    message_id: Optional[str] = None
    session_id: Optional[str] = None
    rating: int
    feedback_text: Optional[str] = None
    feedback_type: Optional[str] = None
    accuracy_rating: Optional[int] = None
    relevance_rating: Optional[int] = None
    completeness_rating: Optional[int] = None
    clarity_rating: Optional[int] = None
    helpfulness_rating: Optional[int] = None
    is_helpful: Optional[bool] = None
    is_accurate: Optional[bool] = None
    is_relevant: Optional[bool] = None

@router.post("/runs", response_model=Dict[str, Any])
async def create_evaluation_run(
    run_data: EvaluationRunCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_async_db)
):
    """
    Create a new evaluation run.
    """
    try:
        # Generate run ID
        run_id = str(uuid.uuid4())
        
        # Create evaluation run
        evaluation_run = EvaluationRun(
            run_id=run_id,
            name=run_data.name or f"Evaluation Run {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            description=run_data.description,
            evaluation_type=run_data.evaluation_type,
            metrics=run_data.metrics or settings.RAGAS_METRICS,
            dataset_size=run_data.dataset_size or settings.EVALUATION_DATASET_SIZE,
            model_name=run_data.model_name or settings.SILICON_FLOW_CHAT_MODEL,
            status="created",
            started_at=datetime.now()
        )
        
        db.add(evaluation_run)
        db.commit()
        db.refresh(evaluation_run)
        
        # Add background task to run evaluation
        background_tasks.add_task(
            run_evaluation_task,
            run_id=run_id
        )
        
        return evaluation_run.to_dict()
        
    except Exception as e:
        logger.error(f"Error creating evaluation run: {e}")
        raise HTTPException(status_code=500, detail="Failed to create evaluation run")

@router.get("/runs", response_model=List[Dict[str, Any]])
async def list_evaluation_runs(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    evaluation_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    db: Session = Depends(get_async_db)
):
    """
    List evaluation runs.
    """
    try:
        query = db.query(EvaluationRun)
        
        if evaluation_type:
            query = query.filter(EvaluationRun.evaluation_type == evaluation_type)
        
        if status:
            query = query.filter(EvaluationRun.status == status)
        
        query = query.order_by(EvaluationRun.created_at.desc())
        
        runs = query.offset(skip).limit(limit).all()
        
        return [run.to_dict() for run in runs]
        
    except Exception as e:
        logger.error(f"Error listing evaluation runs: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/runs/{run_id}", response_model=Dict[str, Any])
async def get_evaluation_run(
    run_id: str,
    include_results: bool = Query(False),
    db: Session = Depends(get_async_db)
):
    """
    Get a specific evaluation run.
    """
    try:
        run = db.query(EvaluationRun).filter(
            EvaluationRun.run_id == run_id
        ).first()
        
        if not run:
            raise HTTPException(status_code=404, detail="Evaluation run not found")
        
        run_data = run.to_dict()
        
        if include_results:
            results = db.query(EvaluationResult).filter(
                EvaluationResult.run_id == run.id
            ).all()
            
            run_data["results"] = [result.to_dict() for result in results]
        
        return run_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting evaluation run {run_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/evaluate", response_model=Dict[str, Any])
async def evaluate_single(
    evaluation_data: EvaluationRequest,
    metrics: Optional[List[str]] = Query(None),
    db: Session = Depends(get_async_db)
):
    """
    Evaluate a single question-answer pair.
    """
    try:
        start_time = datetime.now()
        
        # TODO: Implement actual RAGAs evaluation
        # For now, return placeholder scores
        
        processing_time = (datetime.now() - start_time).total_seconds()
        
        # Placeholder evaluation results
        results = {
            "context_precision": 0.85,
            "context_recall": 0.78,
            "faithfulness": 0.92,
            "answer_relevancy": 0.88,
            "overall_score": 0.86,
            "processing_time": processing_time,
            "metrics_evaluated": metrics or settings.RAGAS_METRICS,
            "message": "RAGAs evaluation integration pending"
        }
        
        return results
        
    except Exception as e:
        logger.error(f"Error evaluating single request: {e}")
        raise HTTPException(status_code=500, detail="Evaluation failed")

@router.get("/runs/{run_id}/results", response_model=List[Dict[str, Any]])
async def get_evaluation_results(
    run_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_async_db)
):
    """
    Get results for an evaluation run.
    """
    try:
        # Check if run exists
        run = db.query(EvaluationRun).filter(
            EvaluationRun.run_id == run_id
        ).first()
        
        if not run:
            raise HTTPException(status_code=404, detail="Evaluation run not found")
        
        # Get results
        results = db.query(EvaluationResult).filter(
            EvaluationResult.run_id == run.id
        ).order_by(EvaluationResult.created_at).offset(skip).limit(limit).all()
        
        return [result.to_dict() for result in results]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting evaluation results: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/metrics/summary", response_model=Dict[str, Any])
async def get_metrics_summary(
    run_id: Optional[str] = Query(None),
    days_back: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_async_db)
):
    """
    Get evaluation metrics summary.
    """
    try:
        from sqlalchemy import func
        from datetime import timedelta
        
        # Base query
        query = db.query(EvaluationResult)
        
        if run_id:
            # Get specific run
            run = db.query(EvaluationRun).filter(
                EvaluationRun.run_id == run_id
            ).first()
            
            if not run:
                raise HTTPException(status_code=404, detail="Evaluation run not found")
            
            query = query.filter(EvaluationResult.run_id == run.id)
        else:
            # Filter by date range
            cutoff_date = datetime.now() - timedelta(days=days_back)
            query = query.filter(EvaluationResult.created_at >= cutoff_date)
        
        # Calculate averages
        results = query.all()
        
        if not results:
            return {
                "total_evaluations": 0,
                "averages": {},
                "message": "No evaluation results found"
            }
        
        # Calculate metrics
        metrics = {
            "context_precision": [r.context_precision for r in results if r.context_precision is not None],
            "context_recall": [r.context_recall for r in results if r.context_recall is not None],
            "faithfulness": [r.faithfulness for r in results if r.faithfulness is not None],
            "answer_relevancy": [r.answer_relevancy for r in results if r.answer_relevancy is not None],
            "overall_score": [r.overall_score for r in results if r.overall_score is not None],
            "processing_time": [r.processing_time for r in results if r.processing_time is not None]
        }
        
        # Calculate averages and statistics
        averages = {}
        for metric, values in metrics.items():
            if values:
                averages[metric] = {
                    "mean": sum(values) / len(values),
                    "min": min(values),
                    "max": max(values),
                    "count": len(values)
                }
        
        return {
            "total_evaluations": len(results),
            "averages": averages,
            "date_range": {
                "days_back": days_back,
                "from": (datetime.now() - timedelta(days=days_back)).isoformat() if not run_id else None
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting metrics summary: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/feedback", response_model=Dict[str, Any])
async def submit_user_feedback(
    feedback_data: UserFeedbackCreate,
    db: Session = Depends(get_async_db)
):
    """
    Submit user feedback.
    """
    try:
        # Generate feedback ID
        feedback_id = str(uuid.uuid4())
        
        # Create feedback
        feedback = UserFeedback(
            feedback_id=feedback_id,
            message_id=feedback_data.message_id,
            session_id=feedback_data.session_id,
            rating=feedback_data.rating,
            feedback_text=feedback_data.feedback_text,
            feedback_type=feedback_data.feedback_type,
            accuracy_rating=feedback_data.accuracy_rating,
            relevance_rating=feedback_data.relevance_rating,
            completeness_rating=feedback_data.completeness_rating,
            clarity_rating=feedback_data.clarity_rating,
            helpfulness_rating=feedback_data.helpfulness_rating,
            is_helpful=feedback_data.is_helpful,
            is_accurate=feedback_data.is_accurate,
            is_relevant=feedback_data.is_relevant
        )
        
        db.add(feedback)
        db.commit()
        db.refresh(feedback)
        
        return feedback.to_dict()
        
    except Exception as e:
        logger.error(f"Error submitting user feedback: {e}")
        raise HTTPException(status_code=500, detail="Failed to submit feedback")

@router.get("/feedback", response_model=List[Dict[str, Any]])
async def list_user_feedback(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    message_id: Optional[str] = Query(None),
    session_id: Optional[str] = Query(None),
    rating_min: Optional[int] = Query(None, ge=1, le=5),
    db: Session = Depends(get_async_db)
):
    """
    List user feedback.
    """
    try:
        query = db.query(UserFeedback)
        
        if message_id:
            query = query.filter(UserFeedback.message_id == message_id)
        
        if session_id:
            query = query.filter(UserFeedback.session_id == session_id)
        
        if rating_min is not None:
            query = query.filter(UserFeedback.rating >= rating_min)
        
        query = query.order_by(UserFeedback.created_at.desc())
        
        feedback_list = query.offset(skip).limit(limit).all()
        
        return [feedback.to_dict() for feedback in feedback_list]
        
    except Exception as e:
        logger.error(f"Error listing user feedback: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

async def run_evaluation_task(run_id: str):
    """
    Background task to run evaluation.
    This is a placeholder for the actual evaluation implementation.
    """
    try:
        async with AsyncSessionLocal() as db:
            # Get evaluation run
            run = await db.query(EvaluationRun).filter(
                EvaluationRun.run_id == run_id
            ).first()
            
            if not run:
                logger.error(f"Evaluation run {run_id} not found")
                return
            
            # Update status
            run.status = "running"
            await db.commit()
            
            # TODO: Implement actual evaluation logic here
            # This would involve:
            # 1. Loading test dataset
            # 2. Running questions through the RAG system
            # 3. Evaluating with RAGAs
            # 4. Storing results
            
            # For now, just mark as completed
            run.status = "completed"
            run.completed_at = datetime.now()
            run.overall_score = 0.85  # Placeholder
            
            await db.commit()
            
    except Exception as e:
        logger.error(f"Error in evaluation task for run {run_id}: {e}")
        # Update run status to failed
        try:
            async with AsyncSessionLocal() as db:
                run = await db.query(EvaluationRun).filter(
                    EvaluationRun.run_id == run_id
                ).first()
                
                if run:
                    run.status = "failed"
                    run.error_message = str(e)
                    await db.commit()
        except Exception as update_error:
            logger.error(f"Error updating failed run status: {update_error}")
