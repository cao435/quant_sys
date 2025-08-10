"""
Search and retrieval API endpoints using ChromaDB.
"""
from fastapi import APIRouter, HTTPException, Query, Depends
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
import logging

from ...services.chroma_service import ChromaDBService
from ...core.database import get_async_db
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

router = APIRouter()

# Pydantic models for request/response
class SearchRequest(BaseModel):
    query: str = Field(..., description="Search query text")
    n_results: Optional[int] = Field(10, description="Number of results to return")
    filter_arxiv_id: Optional[str] = Field(None, description="Filter by arXiv ID")
    filter_paper_id: Optional[int] = Field(None, description="Filter by paper ID")
    filter_categories: Optional[List[str]] = Field(None, description="Filter by paper categories")

class AdvancedSearchRequest(BaseModel):
    query: str = Field(..., description="Search query text")
    categories: Optional[List[str]] = Field(None, description="Filter by paper categories")
    authors: Optional[List[str]] = Field(None, description="Filter by authors")
    date_from: Optional[str] = Field(None, description="Filter papers from this date (YYYY-MM-DD)")
    date_to: Optional[str] = Field(None, description="Filter papers to this date (YYYY-MM-DD)")
    n_results: Optional[int] = Field(10, description="Number of results to return")

class PaperSearchRequest(BaseModel):
    query: str = Field(..., description="Search query text")
    paper_ids: Optional[List[int]] = Field(None, description="Specific paper IDs to search within")
    n_results: Optional[int] = Field(10, description="Number of results to return")

class ContentSearchRequest(BaseModel):
    content: str = Field(..., description="Content to search for similar text")
    n_results: Optional[int] = Field(10, description="Number of results to return")

class SearchResult(BaseModel):
    id: str
    text: str
    metadata: Dict[str, Any]
    similarity_score: float
    distance: float

class SearchResponse(BaseModel):
    success: bool
    query: str
    results: List[SearchResult]
    total_results: int
    collection_size: int
    error: Optional[str] = None

class PaperChunksResponse(BaseModel):
    success: bool
    chunks: List[Dict[str, Any]]
    total_chunks: int
    arxiv_id: Optional[str] = None
    paper_id: Optional[int] = None
    error: Optional[str] = None

class CollectionStatsResponse(BaseModel):
    success: bool
    stats: Dict[str, Any]
    error: Optional[str] = None

# Dependency to get ChromaDB service
def get_chroma_service():
    return ChromaDBService()

@router.post("/similarity", response_model=SearchResponse)
async def similarity_search(
    request: SearchRequest,
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Perform similarity search across all documents in ChromaDB.
    """
    try:
        # Build metadata filter
        filter_metadata = {}
        
        if request.filter_arxiv_id:
            filter_metadata["arxiv_id"] = request.filter_arxiv_id
        if request.filter_paper_id:
            filter_metadata["paper_id"] = request.filter_paper_id
        if request.filter_categories:
            # Note: ChromaDB doesn't support complex array filtering out of the box
            # This would need custom logic based on the stored format
            pass
        
        # Perform search
        result = await chroma_service.similarity_search(
            query_text=request.query,
            n_results=request.n_results,
            filter_metadata=filter_metadata if filter_metadata else None
        )
        
        if result['success']:
            return SearchResponse(
                success=True,
                query=request.query,
                results=[SearchResult(**item) for item in result['results']],
                total_results=result['total_results'],
                collection_size=result['collection_size']
            )
        else:
            raise HTTPException(status_code=500, detail=result['error'])
    
    except Exception as e:
        logger.error(f"Error in similarity search: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/simple", response_model=SearchResponse)
async def simple_search(
    q: str = Query(..., description="Search query"),
    limit: int = Query(10, description="Number of results", le=100),
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Simple search endpoint with query parameters.
    """
    try:
        result = await chroma_service.similarity_search(
            query_text=q,
            n_results=limit
        )
        
        if result['success']:
            return SearchResponse(
                success=True,
                query=q,
                results=[SearchResult(**item) for item in result['results']],
                total_results=result['total_results'],
                collection_size=result['collection_size']
            )
        else:
            raise HTTPException(status_code=500, detail=result['error'])
    
    except Exception as e:
        logger.error(f"Error in simple search: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/paper/{arxiv_id}", response_model=PaperChunksResponse)
async def get_paper_chunks(
    arxiv_id: str,
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Get all chunks for a specific paper by arXiv ID.
    """
    try:
        result = await chroma_service.search_by_paper(arxiv_id=arxiv_id)
        
        if result['success']:
            return PaperChunksResponse(
                success=True,
                chunks=result['chunks'],
                total_chunks=result['total_chunks'],
                arxiv_id=arxiv_id
            )
        else:
            raise HTTPException(status_code=404, detail=result['error'])
    
    except Exception as e:
        logger.error(f"Error getting paper chunks: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/paper/id/{paper_id}", response_model=PaperChunksResponse)
async def get_paper_chunks_by_id(
    paper_id: int,
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Get all chunks for a specific paper by database ID.
    """
    try:
        result = await chroma_service.search_by_paper(paper_id=paper_id)
        
        if result['success']:
            return PaperChunksResponse(
                success=True,
                chunks=result['chunks'],
                total_chunks=result['total_chunks'],
                paper_id=paper_id
            )
        else:
            raise HTTPException(status_code=404, detail=result['error'])
    
    except Exception as e:
        logger.error(f"Error getting paper chunks by ID: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats", response_model=CollectionStatsResponse)
async def get_collection_stats(
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Get statistics about the ChromaDB collection.
    """
    try:
        result = chroma_service.get_collection_stats()
        
        if result['success']:
            return CollectionStatsResponse(
                success=True,
                stats=result['stats']
            )
        else:
            raise HTTPException(status_code=500, detail=result['error'])
    
    except Exception as e:
        logger.error(f"Error getting collection stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/paper/{arxiv_id}")
async def delete_paper_from_collection(
    arxiv_id: str,
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Delete all chunks for a specific paper from ChromaDB.
    """
    try:
        result = await chroma_service.delete_paper_chunks(arxiv_id=arxiv_id)
        
        if result['success']:
            return {
                "success": True,
                "message": f"Deleted {result['chunks_deleted']} chunks for paper {arxiv_id}",
                "chunks_deleted": result['chunks_deleted']
            }
        else:
            raise HTTPException(status_code=500, detail=result['error'])
    
    except Exception as e:
        logger.error(f"Error deleting paper chunks: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/collection/reset")
async def reset_collection(
    confirm: bool = Query(False, description="Confirm collection reset"),
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Reset (delete all data from) the ChromaDB collection.
    WARNING: This will delete all stored embeddings!
    """
    if not confirm:
        raise HTTPException(
            status_code=400, 
            detail="Must set confirm=true to reset collection"
        )
    
    try:
        result = chroma_service.reset_collection()
        
        if result['success']:
            return {
                "success": True,
                "message": "Collection reset successfully",
                "warning": "All embeddings have been deleted"
            }
        else:
            raise HTTPException(status_code=500, detail=result['error'])
    
    except Exception as e:
        logger.error(f"Error resetting collection: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/papers", response_model=SearchResponse)
async def search_papers(
    request: PaperSearchRequest,
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Search within specific papers by their IDs.
    """
    try:
        # Build metadata filter for specific papers
        filter_metadata = {}
        if request.paper_ids:
            filter_metadata["paper_id"] = {"$in": request.paper_ids}
        
        # Perform search
        result = await chroma_service.similarity_search(
            query_text=request.query,
            n_results=request.n_results or 10,
            filter_metadata=filter_metadata if filter_metadata else None
        )
        
        if result['success']:
            return SearchResponse(
                success=True,
                query=request.query,
                results=[SearchResult(**item) for item in result['results']],
                total_results=result['total_results'],
                collection_size=result['collection_size']
            )
        else:
            raise HTTPException(status_code=500, detail=result['error'])
    
    except Exception as e:
        logger.error(f"Error in paper search: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/content", response_model=SearchResponse)
async def search_by_content(
    request: ContentSearchRequest,
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Search for content similar to the provided text.
    """
    try:
        # Perform search using the provided content
        result = await chroma_service.similarity_search(
            query_text=request.content,
            n_results=request.n_results or 10
        )
        
        if result['success']:
            return SearchResponse(
                success=True,
                query=request.content,
                results=[SearchResult(**item) for item in result['results']],
                total_results=result['total_results'],
                collection_size=result['collection_size']
            )
        else:
            raise HTTPException(status_code=500, detail=result['error'])
    
    except Exception as e:
        logger.error(f"Error in content search: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/advanced", response_model=SearchResponse)
async def advanced_search(
    request: AdvancedSearchRequest,
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Advanced search with multiple filters (categories, authors, date range).
    """
    try:
        # Build metadata filter for ChromaDB
        filter_metadata = {}
        
        # Add category filter if provided
        if request.categories:
            # ChromaDB filter for categories - this depends on how categories are stored
            # Assuming categories are stored as a list in metadata
            filter_metadata["categories"] = {"$in": request.categories}
        
        # Add author filter if provided
        if request.authors:
            # Similar to categories, assuming authors are stored as a list
            filter_metadata["authors"] = {"$in": request.authors}
        
        # Date filters would need to be handled based on how dates are stored
        # For now, we'll implement basic search and can extend later
        if request.date_from or request.date_to:
            # Note: This would need implementation based on date storage format
            logger.warning("Date filtering not yet implemented in ChromaDB search")
        
        # Perform the search
        result = await chroma_service.similarity_search(
            query_text=request.query,
            n_results=request.n_results or 10,
            filter_metadata=filter_metadata if filter_metadata else None
        )
        
        if result['success']:
            return SearchResponse(
                success=True,
                query=request.query,
                results=[SearchResult(**item) for item in result['results']],
                total_results=result['total_results'],
                collection_size=result['collection_size']
            )
        else:
            raise HTTPException(status_code=500, detail=result['error'])
    
    except Exception as e:
        logger.error(f"Error in advanced search: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/similar/{paper_id}")
async def find_similar_papers_by_id(
    paper_id: int,
    n_results: int = Query(5, description="Number of similar papers to find", le=20),
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Find papers similar to the given paper by paper ID.
    """
    try:
        # First, get a representative chunk from the target paper using paper_id
        paper_chunks = await chroma_service.search_by_paper(paper_id=paper_id)
        
        if not paper_chunks['success'] or not paper_chunks['chunks']:
            raise HTTPException(status_code=404, detail=f"Paper {paper_id} not found in collection")
        
        # Use the first chunk (or abstract if available) as the query
        query_chunk = None
        for chunk in paper_chunks['chunks']:
            if 'abstract' in chunk['metadata'].get('chunk_type', '').lower():
                query_chunk = chunk
                break
        
        if not query_chunk:
            query_chunk = paper_chunks['chunks'][0]  # Use first chunk as fallback
        
        # Search for similar content
        search_result = await chroma_service.similarity_search(
            query_text=query_chunk['text'],
            n_results=n_results * 3  # Get more results to filter out same paper
        )
        
        if not search_result['success']:
            raise HTTPException(status_code=500, detail=search_result['error'])
        
        # Filter out chunks from the same paper and group by paper
        similar_papers = {}
        for result in search_result['results']:
            result_paper_id = result['metadata'].get('paper_id')
            if result_paper_id != paper_id:  # Exclude the query paper itself
                if result_paper_id not in similar_papers:
                    similar_papers[result_paper_id] = {
                        'paper_id': result_paper_id,
                        'arxiv_id': result['metadata'].get('arxiv_id'),
                        'title': result['metadata'].get('paper_title', ''),
                        'similarity_score': result['similarity_score'],
                        'best_match_text': result['text'][:200] + "..."
                    }
                else:
                    # Keep the highest similarity score
                    if result['similarity_score'] > similar_papers[result_paper_id]['similarity_score']:
                        similar_papers[result_paper_id]['similarity_score'] = result['similarity_score']
                        similar_papers[result_paper_id]['best_match_text'] = result['text'][:200] + "..."
        
        # Sort by similarity and limit results
        similar_papers_list = list(similar_papers.values())
        similar_papers_list.sort(key=lambda x: x['similarity_score'], reverse=True)
        similar_papers_list = similar_papers_list[:n_results]
        
        return {
            "success": True,
            "query_paper_id": paper_id,
            "similar_papers": similar_papers_list,
            "total_similar": len(similar_papers_list)
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error finding similar papers by ID: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/similar-papers/{arxiv_id}")
async def find_similar_papers(
    arxiv_id: str,
    limit: int = Query(5, description="Number of similar papers to find", le=20),
    chroma_service: ChromaDBService = Depends(get_chroma_service)
):
    """
    Find papers similar to the given paper based on content similarity.
    """
    try:
        # First, get a representative chunk from the target paper
        paper_chunks = await chroma_service.search_by_paper(arxiv_id=arxiv_id)
        
        if not paper_chunks['success'] or not paper_chunks['chunks']:
            raise HTTPException(status_code=404, detail=f"Paper {arxiv_id} not found in collection")
        
        # Use the first chunk (or abstract if available) as the query
        query_chunk = None
        for chunk in paper_chunks['chunks']:
            if 'abstract' in chunk['metadata'].get('chunk_type', '').lower():
                query_chunk = chunk
                break
        
        if not query_chunk:
            query_chunk = paper_chunks['chunks'][0]  # Use first chunk as fallback
        
        # Search for similar content
        search_result = await chroma_service.similarity_search(
            query_text=query_chunk['text'],
            n_results=limit * 3  # Get more results to filter out same paper
        )
        
        if not search_result['success']:
            raise HTTPException(status_code=500, detail=search_result['error'])
        
        # Filter out chunks from the same paper and group by paper
        similar_papers = {}
        for result in search_result['results']:
            result_arxiv_id = result['metadata'].get('arxiv_id')
            if result_arxiv_id != arxiv_id:  # Exclude the query paper itself
                if result_arxiv_id not in similar_papers:
                    similar_papers[result_arxiv_id] = {
                        'arxiv_id': result_arxiv_id,
                        'title': result['metadata'].get('paper_title', ''),
                        'similarity_score': result['similarity_score'],
                        'best_match_text': result['text'][:200] + "..."
                    }
                else:
                    # Keep the highest similarity score
                    if result['similarity_score'] > similar_papers[result_arxiv_id]['similarity_score']:
                        similar_papers[result_arxiv_id]['similarity_score'] = result['similarity_score']
                        similar_papers[result_arxiv_id]['best_match_text'] = result['text'][:200] + "..."
        
        # Sort by similarity and limit results
        similar_papers_list = list(similar_papers.values())
        similar_papers_list.sort(key=lambda x: x['similarity_score'], reverse=True)
        similar_papers_list = similar_papers_list[:limit]
        
        return {
            "success": True,
            "query_paper": arxiv_id,
            "similar_papers": similar_papers_list,
            "total_similar": len(similar_papers_list)
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error finding similar papers: {e}")
        raise HTTPException(status_code=500, detail=str(e))
