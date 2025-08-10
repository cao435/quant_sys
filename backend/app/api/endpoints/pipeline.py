"""
API endpoints for data processing pipeline.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from ...core.database import get_async_db
from ...services.data_pipeline import DataPipeline
from ...services.embedding_service import EmbeddingService
from ...core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

# Pydantic models
from pydantic import BaseModel

class PipelineProcessRequest(BaseModel):
    paper_ids: List[int]
    force_reprocess: bool = False
    include_embeddings: bool = True

class SimilaritySearchRequest(BaseModel):
    query: str
    limit: int = 5
    similarity_threshold: Optional[float] = None

@router.post("/process/single/{paper_id}")
async def process_single_paper(
    paper_id: int,
    background_tasks: BackgroundTasks,
    force_reprocess: bool = Query(False),
    include_embeddings: bool = Query(True),
    db: Session = Depends(get_async_db)
):
    """
    Process a single paper through the complete pipeline.
    """
    try:
        pipeline = DataPipeline()
        
        # Add as background task for long-running processing
        background_tasks.add_task(
            pipeline.process_single_paper,
            paper_id=paper_id,
            force_reprocess=force_reprocess,
            include_embeddings=include_embeddings
        )
        
        return {
            "message": f"Started processing paper {paper_id}",
            "paper_id": paper_id,
            "force_reprocess": force_reprocess,
            "include_embeddings": include_embeddings,
            "status": "started"
        }
        
    except Exception as e:
        logger.error(f"Error starting pipeline for paper {paper_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/process/multiple")
async def process_multiple_papers(
    request: PipelineProcessRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_async_db)
):
    """
    Process multiple papers through the pipeline.
    """
    try:
        if len(request.paper_ids) > 100:
            raise HTTPException(status_code=400, detail="Too many papers (max 100)")
        
        pipeline = DataPipeline()
        
        # Add as background task
        background_tasks.add_task(
            pipeline.process_multiple_papers,
            paper_ids=request.paper_ids,
            force_reprocess=request.force_reprocess,
            include_embeddings=request.include_embeddings
        )
        
        return {
            "message": f"Started processing {len(request.paper_ids)} papers",
            "paper_ids": request.paper_ids,
            "force_reprocess": request.force_reprocess,
            "include_embeddings": request.include_embeddings,
            "status": "started"
        }
        
    except Exception as e:
        logger.error(f"Error starting pipeline for multiple papers: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/process/unprocessed")
async def process_unprocessed_papers(
    background_tasks: BackgroundTasks,
    limit: Optional[int] = Query(None, ge=1, le=1000),
    include_embeddings: bool = Query(True),
    db: Session = Depends(get_async_db)
):
    """
    Process all unprocessed papers in the database.
    """
    try:
        pipeline = DataPipeline()
        
        # Add as background task
        background_tasks.add_task(
            pipeline.process_unprocessed_papers,
            limit=limit,
            include_embeddings=include_embeddings
        )
        
        return {
            "message": "Started processing unprocessed papers",
            "limit": limit,
            "include_embeddings": include_embeddings,
            "status": "started"
        }
        
    except Exception as e:
        logger.error(f"Error starting unprocessed papers pipeline: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats")
async def get_pipeline_stats(db: Session = Depends(get_async_db)):
    """
    Get pipeline processing statistics.
    """
    try:
        pipeline = DataPipeline()
        stats = await pipeline.get_pipeline_stats()
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting pipeline stats: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/embeddings/search")
async def search_similar_chunks(
    request: SimilaritySearchRequest,
    db: Session = Depends(get_async_db)
):
    """
    Search for similar text chunks based on semantic similarity.
    """
    try:
        embedding_service = EmbeddingService()
        
        results = await embedding_service.search_similar_chunks(
            query_text=request.query,
            limit=request.limit,
            similarity_threshold=request.similarity_threshold
        )
        
        await embedding_service.close_session()
        
        return {
            "query": request.query,
            "results": results,
            "total_found": len(results),
            "similarity_threshold": request.similarity_threshold or settings.SIMILARITY_THRESHOLD
        }
        
    except Exception as e:
        logger.error(f"Error searching similar chunks: {e}")
        raise HTTPException(status_code=500, detail="Search failed")

@router.get("/embeddings/stats")
async def get_embedding_stats(db: Session = Depends(get_async_db)):
    """
    Get embedding statistics.
    """
    try:
        embedding_service = EmbeddingService()
        stats = await embedding_service.get_embedding_stats()
        await embedding_service.close_session()
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting embedding stats: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/embeddings/generate/{paper_id}")
async def generate_paper_embeddings(
    paper_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_async_db)
):
    """
    Generate embeddings for a specific paper's chunks.
    """
    try:
        embedding_service = EmbeddingService()
        
        # Add as background task
        background_tasks.add_task(
            embedding_service.embed_paper_chunks,
            paper_id=paper_id
        )
        
        return {
            "message": f"Started generating embeddings for paper {paper_id}",
            "paper_id": paper_id,
            "status": "started"
        }
        
    except Exception as e:
        logger.error(f"Error starting embedding generation for paper {paper_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/cleanup/failed")
async def cleanup_failed_processing(db: Session = Depends(get_async_db)):
    """
    Clean up papers that failed processing.
    """
    try:
        pipeline = DataPipeline()
        result = await pipeline.cleanup_failed_processing()
        
        return result
        
    except Exception as e:
        logger.error(f"Error cleaning up failed processing: {e}")
        raise HTTPException(status_code=500, detail="Cleanup failed")

@router.get("/health")
async def pipeline_health_check():
    """
    Check pipeline service health.
    """
    try:
        # Test embedding service connection
        embedding_service = EmbeddingService()
        
        # Try to generate a simple embedding
        test_embedding = await embedding_service.generate_single_embedding("test")
        
        await embedding_service.close_session()
        
        return {
            "status": "healthy",
            "embedding_service": "connected" if test_embedding else "error",
            "timestamp": datetime.now().isoformat(),
            "model": settings.SILICON_FLOW_EMBEDDING_MODEL
        }
        
    except Exception as e:
        logger.error(f"Pipeline health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

@router.post("/test/embedding")
async def test_embedding_generation(
    text: str = Query(..., min_length=1, max_length=1000),
    db: Session = Depends(get_async_db)
):
    """
    Test embedding generation with sample text.
    """
    try:
        embedding_service = EmbeddingService()
        
        # Generate embedding for test text
        embedding = await embedding_service.generate_single_embedding(text)
        
        await embedding_service.close_session()
        
        if embedding:
            return {
                "success": True,
                "text": text,
                "embedding_dimension": len(embedding),
                "embedding_preview": embedding[:5],  # First 5 values
                "model": settings.SILICON_FLOW_EMBEDDING_MODEL
            }
        else:
            return {
                "success": False,
                "text": text,
                "error": "Failed to generate embedding"
            }
        
    except Exception as e:
        logger.error(f"Error testing embedding generation: {e}")
        raise HTTPException(status_code=500, detail=str(e))
