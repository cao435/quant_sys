"""
API endpoints for paper management.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import desc, asc, func, select, or_
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import logging

from ...core.database import get_async_db
from ...models.paper import Paper, PaperChunk
from ...services.arxiv_crawler import ArxivCrawler
from ...core.config import settings

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/", response_model=Dict[str, Any])
async def list_papers(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    sort_by: str = Query("created_at", regex="^(created_at|published_date|updated_date|title|arxiv_id)$"),
    sort_order: str = Query("desc", regex="^(asc|desc)$"),
    is_processed: Optional[bool] = Query(None),
    is_embedded: Optional[bool] = Query(None),
    db: AsyncSession = Depends(get_async_db)
):
    """
    List papers with filtering and pagination.
    """
    try:
        # Build query
        query = select(Paper)
        
        # Apply filters
        if category:
            query = query.where(Paper.categories.contains([category]))
        
        if search:
            search_term = f"%{search}%"
            query = query.where(
                or_(
                    Paper.title.ilike(search_term),
                    Paper.abstract.ilike(search_term),
                    Paper.arxiv_id.ilike(search_term)
                )
            )
        
        if is_processed is not None:
            query = query.where(Paper.is_processed == is_processed)
        
        if is_embedded is not None:
            query = query.where(Paper.is_embedded == is_embedded)
        
        # Apply sorting
        sort_column = getattr(Paper, sort_by)
        if sort_order == "desc":
            query = query.order_by(desc(sort_column))
        else:
            query = query.order_by(asc(sort_column))
        
        # Get total count
        count_query = select(func.count()).select_from(Paper)
        if category:
            count_query = count_query.where(Paper.categories.contains([category]))
        if search:
            search_term = f"%{search}%"
            count_query = count_query.where(
                or_(
                    Paper.title.ilike(search_term),
                    Paper.abstract.ilike(search_term),
                    Paper.arxiv_id.ilike(search_term)
                )
            )
        if is_processed is not None:
            count_query = count_query.where(Paper.is_processed == is_processed)
        if is_embedded is not None:
            count_query = count_query.where(Paper.is_embedded == is_embedded)
        
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Apply pagination
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        papers = result.scalars().all()
        
        # Convert to dict
        papers_data = [paper.to_dict() for paper in papers]
        
        return {
            "papers": papers_data,
            "total": total,
            "skip": skip,
            "limit": limit,
            "has_next": skip + limit < total,
            "has_prev": skip > 0
        }
        
    except Exception as e:
        logger.error(f"Error listing papers: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/{arxiv_id}", response_model=Dict[str, Any])
async def get_paper(
    arxiv_id: str,
    include_chunks: bool = Query(False),
    db: AsyncSession = Depends(get_async_db)
):
    """
    Get a specific paper by arXiv ID.
    """
    try:
        # Get paper
        paper_query = select(Paper).where(Paper.arxiv_id == arxiv_id)
        result = await db.execute(paper_query)
        paper = result.scalar_one_or_none()
        
        if not paper:
            raise HTTPException(status_code=404, detail="Paper not found")
        
        paper_data = paper.to_dict()
        
        # Include chunks if requested
        if include_chunks:
            chunks_query = select(PaperChunk).where(
                PaperChunk.paper_id == paper.id
            ).order_by(PaperChunk.chunk_index)
            chunks_result = await db.execute(chunks_query)
            chunks = chunks_result.scalars().all()
            
            paper_data["chunks"] = [chunk.to_dict() for chunk in chunks]
        
        return paper_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting paper {arxiv_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.post("/sync", response_model=Dict[str, Any])
async def sync_papers(
    background_tasks: BackgroundTasks,
    days_back: int = Query(1, ge=1, le=30),
    download_pdfs: bool = Query(True),
    force: bool = Query(False)
):
    """
    Trigger manual sync of papers from arXiv.
    """
    try:
        # Check if sync is already running (in a real implementation, 
        # you'd want to use a proper task queue like Celery)
        
        crawler = ArxivCrawler()
        
        # Add background task
        background_tasks.add_task(
            crawler.crawl_latest_papers,
            download_pdfs=download_pdfs,
            days_back=days_back
        )
        
        return {
            "message": "Paper sync started",
            "days_back": days_back,
            "download_pdfs": download_pdfs,
            "status": "started"
        }
        
    except Exception as e:
        logger.error(f"Error starting paper sync: {e}")
        raise HTTPException(status_code=500, detail="Failed to start sync")

@router.get("/stats/summary", response_model=Dict[str, Any])
async def get_paper_stats(db: AsyncSession = Depends(get_async_db)):
    """
    Get paper statistics summary.
    """
    try:
        # Total papers
        total_papers_result = await db.execute(select(func.count(Paper.id)))
        total_papers = total_papers_result.scalar()
        
        # Papers by processing status
        processed_papers_result = await db.execute(
            select(func.count(Paper.id)).where(Paper.is_processed == True)
        )
        processed_papers = processed_papers_result.scalar()
        
        embedded_papers_result = await db.execute(
            select(func.count(Paper.id)).where(Paper.is_embedded == True)
        )
        embedded_papers = embedded_papers_result.scalar()
        
        downloaded_papers_result = await db.execute(
            select(func.count(Paper.id)).where(Paper.is_downloaded == True)
        )
        downloaded_papers = downloaded_papers_result.scalar()
        
        # Papers by category
        category_stats_result = await db.execute(
            select(Paper.primary_category, func.count(Paper.id).label('count'))
            .group_by(Paper.primary_category)
        )
        category_stats = category_stats_result.all()
        
        # Recent papers (last 7 days)
        recent_cutoff = datetime.now() - timedelta(days=7)
        recent_papers_result = await db.execute(
            select(func.count(Paper.id)).where(Paper.created_at >= recent_cutoff)
        )
        recent_papers = recent_papers_result.scalar()
        
        # Papers with errors
        error_papers_result = await db.execute(
            select(func.count(Paper.id)).where(Paper.processing_error.isnot(None))
        )
        error_papers = error_papers_result.scalar()
        
        return {
            "total_papers": total_papers,
            "processed_papers": processed_papers,
            "embedded_papers": embedded_papers,
            "downloaded_papers": downloaded_papers,
            "recent_papers": recent_papers,
            "error_papers": error_papers,
            "category_stats": [
                {"category": cat, "count": count} 
                for cat, count in category_stats
            ],
            "processing_rate": {
                "processed": round(processed_papers / max(total_papers, 1) * 100, 2),
                "embedded": round(embedded_papers / max(total_papers, 1) * 100, 2),
                "downloaded": round(downloaded_papers / max(total_papers, 1) * 100, 2)
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting paper stats: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/{arxiv_id}/chunks", response_model=List[Dict[str, Any]])
async def get_paper_chunks(
    arxiv_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    chunk_type: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_async_db)
):
    """
    Get chunks for a specific paper.
    """
    try:
        # Check if paper exists
        paper_query = select(Paper).where(Paper.arxiv_id == arxiv_id)
        paper_result = await db.execute(paper_query)
        paper = paper_result.scalar_one_or_none()
        if not paper:
            raise HTTPException(status_code=404, detail="Paper not found")
        
        # Build query for chunks
        query = select(PaperChunk).where(PaperChunk.paper_id == paper.id)
        
        if chunk_type:
            query = query.where(PaperChunk.chunk_type == chunk_type)
        
        # Order by chunk index
        query = query.order_by(PaperChunk.chunk_index)
        
        # Apply pagination
        query = query.offset(skip).limit(limit)
        chunks_result = await db.execute(query)
        chunks = chunks_result.scalars().all()
        
        return [chunk.to_dict() for chunk in chunks]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chunks for paper {arxiv_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.delete("/{arxiv_id}")
async def delete_paper(
    arxiv_id: str,
    delete_files: bool = Query(False),
    db: AsyncSession = Depends(get_async_db)
):
    """
    Delete a paper and optionally its files.
    """
    try:
        # Get paper
        paper_query = select(Paper).where(Paper.arxiv_id == arxiv_id)
        paper_result = await db.execute(paper_query)
        paper = paper_result.scalar_one_or_none()
        if not paper:
            raise HTTPException(status_code=404, detail="Paper not found")
        
        # Delete associated chunks
        chunks_query = select(PaperChunk).where(PaperChunk.paper_id == paper.id)
        chunks_result = await db.execute(chunks_query)
        chunks = chunks_result.scalars().all()
        for chunk in chunks:
            await db.delete(chunk)
        
        # Delete files if requested
        if delete_files and paper.pdf_path:
            try:
                import os
                if os.path.exists(paper.pdf_path):
                    os.remove(paper.pdf_path)
                    logger.info(f"Deleted PDF file: {paper.pdf_path}")
            except Exception as e:
                logger.warning(f"Could not delete PDF file: {e}")
        
        # Delete paper
        await db.delete(paper)
        await db.commit()
        
        return {
            "message": f"Paper {arxiv_id} deleted successfully",
            "deleted_files": delete_files
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting paper {arxiv_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

@router.get("/search/similar")
async def search_similar_papers(
    query: str = Query(..., min_length=1),
    limit: int = Query(5, ge=1, le=20),
    threshold: float = Query(0.7, ge=0.0, le=1.0),
    db: AsyncSession = Depends(get_async_db)
):
    """
    Search for similar papers using vector similarity.
    Note: This endpoint requires the vector database to be set up.
    """
    try:
        # This would integrate with the vector database (ChromaDB)
        # For now, return a placeholder response
        
        return {
            "query": query,
            "results": [],
            "message": "Vector search not yet implemented. Please implement the vector database integration."
        }
        
    except Exception as e:
        logger.error(f"Error searching similar papers: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
