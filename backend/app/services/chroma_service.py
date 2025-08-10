"""
ChromaDB vector database service for storing and retrieving document embeddings.
"""
import uuid
import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional, Tuple
import logging
from pathlib import Path
import json
from datetime import datetime

from ..core.config import settings
from ..models.paper import Paper, PaperChunk
from .embedding_service import EmbeddingService

logger = logging.getLogger(__name__)

class ChromaDBService:
    """Service for managing ChromaDB vector database operations."""
    
    def __init__(self):
        """Initialize ChromaDB client and collection."""
        self.client = None
        self.collection = None
        self.embedding_service = EmbeddingService()
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize ChromaDB client and collection."""
        try:
            # Ensure persist directory exists
            persist_dir = Path(settings.CHROMA_PERSIST_DIRECTORY)
            persist_dir.mkdir(parents=True, exist_ok=True)
            
            # Initialize ChromaDB client with persistence
            self.client = chromadb.PersistentClient(
                path=str(persist_dir),
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Get or create collection
            try:
                self.collection = self.client.get_collection(
                    name=settings.CHROMA_COLLECTION_NAME
                )
                logger.info(f"Connected to existing ChromaDB collection: {settings.CHROMA_COLLECTION_NAME}")
            except Exception as e:
                # Collection doesn't exist, create it
                logger.info(f"Collection not found, creating new one: {e}")
                self.collection = self.client.create_collection(
                    name=settings.CHROMA_COLLECTION_NAME,
                    metadata={
                        "description": "Portfolio management papers from arXiv",
                        "created_at": datetime.now().isoformat(),
                        "hnsw:space": "cosine"  # Use cosine similarity
                    }
                )
                logger.info(f"Created new ChromaDB collection: {settings.CHROMA_COLLECTION_NAME}")
                
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise
    
    async def add_chunk_embeddings(
        self, 
        chunks: List[Dict[str, Any]], 
        paper_id: int,
        arxiv_id: str
    ) -> Dict[str, Any]:
        """
        Add text chunks with their embeddings to ChromaDB.
        
        Args:
            chunks: List of text chunks with metadata
            paper_id: Database ID of the paper
            arxiv_id: arXiv ID of the paper
            
        Returns:
            Dict with addition results
        """
        try:
            # Prepare texts for embedding
            texts = [chunk['text'] for chunk in chunks]
            
            # Generate embeddings using our embedding service
            logger.info(f"Generating embeddings for {len(texts)} chunks...")
            embeddings = await self.embedding_service.generate_embeddings(texts)
            
            if not embeddings or len(embeddings) != len(texts):
                raise Exception(f"Failed to generate embeddings: expected {len(texts)} embeddings, got {len(embeddings) if embeddings else 0}")
            
            # Prepare data for ChromaDB
            chunk_ids = []
            chunk_metadatas = []
            chunk_texts = []
            chunk_embeddings = []
            
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                # Generate unique ID for this chunk
                chunk_id = f"{arxiv_id}_chunk_{i}"
                
                # Prepare metadata
                metadata = {
                    "paper_id": paper_id,
                    "arxiv_id": arxiv_id,
                    "chunk_index": i,
                    "chunk_type": chunk.get('type', 'unknown'),
                    "word_count": chunk.get('word_count', 0),
                    "char_count": len(chunk['text']),
                    "created_at": datetime.now().isoformat()
                }
                
                # Add paper metadata if available
                if 'paper_metadata' in chunk:
                    metadata.update({
                        "paper_title": chunk['paper_metadata'].get('title', ''),
                        "paper_authors": json.dumps(chunk['paper_metadata'].get('authors', [])),
                        "paper_categories": json.dumps(chunk['paper_metadata'].get('categories', [])),
                        "published_date": chunk['paper_metadata'].get('published_date', '')
                    })
                
                chunk_ids.append(chunk_id)
                chunk_metadatas.append(metadata)
                chunk_texts.append(chunk['text'])
                chunk_embeddings.append(embedding)
            
            # Add to ChromaDB collection
            self.collection.add(
                ids=chunk_ids,
                embeddings=chunk_embeddings,
                documents=chunk_texts,
                metadatas=chunk_metadatas
            )
            
            logger.info(f"Successfully added {len(chunk_ids)} chunks to ChromaDB")
            
            return {
                "success": True,
                "chunks_added": len(chunk_ids),
                "paper_id": paper_id,
                "arxiv_id": arxiv_id,
                "collection_size": self.collection.count()
            }
            
        except Exception as e:
            logger.error(f"Error adding chunks to ChromaDB: {e}")
            return {
                "success": False,
                "error": str(e),
                "chunks_added": 0
            }
    
    async def similarity_search(
        self, 
        query_text: str, 
        n_results: int = None,
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Perform similarity search in ChromaDB.
        
        Args:
            query_text: Text to search for
            n_results: Number of results to return (default from settings)
            filter_metadata: Optional metadata filters
            
        Returns:
            Dict with search results
        """
        try:
            if n_results is None:
                n_results = settings.TOP_K_RETRIEVAL
            
            # Generate embedding for query
            logger.info(f"Generating embedding for query: {query_text[:100]}...")
            query_embedding = await self.embedding_service.generate_single_embedding(query_text)
            
            if not query_embedding:
                raise Exception("Failed to generate query embedding")
            
            # Perform similarity search
            search_results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=filter_metadata,
                include=["documents", "metadatas", "distances"]
            )
            
            # Format results
            results = []
            if (search_results['ids'] and 
                len(search_results['ids']) > 0 and 
                search_results['ids'][0] is not None and
                len(search_results['ids'][0]) > 0):
                
                for i in range(len(search_results['ids'][0])):
                    result = {
                        "id": search_results['ids'][0][i],
                        "text": search_results['documents'][0][i],
                        "metadata": search_results['metadatas'][0][i],
                        "similarity_score": 1 - search_results['distances'][0][i],  # Convert distance to similarity
                        "distance": search_results['distances'][0][i]
                    }
                    results.append(result)
            
            return {
                "success": True,
                "query": query_text,
                "results": results,
                "total_results": len(results),
                "collection_size": self.collection.count()
            }
            
        except Exception as e:
            logger.error(f"Error performing similarity search: {e}")
            return {
                "success": False,
                "error": str(e),
                "results": []
            }
    
    async def search_by_paper(
        self, 
        arxiv_id: str = None, 
        paper_id: int = None
    ) -> Dict[str, Any]:
        """
        Retrieve all chunks for a specific paper.
        
        Args:
            arxiv_id: arXiv ID of the paper
            paper_id: Database ID of the paper
            
        Returns:
            Dict with paper chunks
        """
        try:
            # Build filter
            where_filter = {}
            if arxiv_id:
                where_filter["arxiv_id"] = arxiv_id
            if paper_id:
                where_filter["paper_id"] = paper_id
            
            if not where_filter:
                raise ValueError("Either arxiv_id or paper_id must be provided")
            
            # Get all chunks for this paper
            results = self.collection.get(
                where=where_filter,
                include=["documents", "metadatas"]
            )
            
            # Format results
            chunks = []
            if results['ids']:
                for i in range(len(results['ids'])):
                    chunk = {
                        "id": results['ids'][i],
                        "text": results['documents'][i],
                        "metadata": results['metadatas'][i]
                    }
                    chunks.append(chunk)
            
            # Sort by chunk_index
            chunks.sort(key=lambda x: x['metadata'].get('chunk_index', 0))
            
            return {
                "success": True,
                "chunks": chunks,
                "total_chunks": len(chunks),
                "arxiv_id": arxiv_id,
                "paper_id": paper_id
            }
            
        except Exception as e:
            logger.error(f"Error searching paper chunks: {e}")
            return {
                "success": False,
                "error": str(e),
                "chunks": []
            }
    
    async def delete_paper_chunks(
        self, 
        arxiv_id: str = None, 
        paper_id: int = None
    ) -> Dict[str, Any]:
        """
        Delete all chunks for a specific paper.
        
        Args:
            arxiv_id: arXiv ID of the paper
            paper_id: Database ID of the paper
            
        Returns:
            Dict with deletion results
        """
        try:
            # Build filter
            where_filter = {}
            if arxiv_id:
                where_filter["arxiv_id"] = arxiv_id
            if paper_id:
                where_filter["paper_id"] = paper_id
            
            if not where_filter:
                raise ValueError("Either arxiv_id or paper_id must be provided")
            
            # Get chunks to delete
            existing_chunks = self.collection.get(
                where=where_filter,
                include=["documents"]
            )
            
            chunks_to_delete = len(existing_chunks['ids']) if existing_chunks['ids'] else 0
            
            if chunks_to_delete > 0:
                # Delete chunks
                self.collection.delete(where=where_filter)
                logger.info(f"Deleted {chunks_to_delete} chunks for paper")
            
            return {
                "success": True,
                "chunks_deleted": chunks_to_delete,
                "arxiv_id": arxiv_id,
                "paper_id": paper_id
            }
            
        except Exception as e:
            logger.error(f"Error deleting paper chunks: {e}")
            return {
                "success": False,
                "error": str(e),
                "chunks_deleted": 0
            }
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get statistics about the ChromaDB collection."""
        try:
            collection_count = self.collection.count()
            
            # Get sample of documents to analyze
            sample_size = min(100, collection_count)
            if sample_size > 0:
                sample = self.collection.get(
                    limit=sample_size,
                    include=["metadatas"]
                )
                
                # Analyze metadata
                paper_ids = set()
                arxiv_ids = set()
                chunk_types = {}
                
                if sample['metadatas']:
                    for metadata in sample['metadatas']:
                        if 'paper_id' in metadata:
                            paper_ids.add(metadata['paper_id'])
                        if 'arxiv_id' in metadata:
                            arxiv_ids.add(metadata['arxiv_id'])
                        
                        chunk_type = metadata.get('chunk_type', 'unknown')
                        chunk_types[chunk_type] = chunk_types.get(chunk_type, 0) + 1
                
                stats = {
                    "total_chunks": collection_count,
                    "unique_papers": len(paper_ids),
                    "unique_arxiv_ids": len(arxiv_ids),
                    "chunk_types": chunk_types,
                    "collection_name": settings.CHROMA_COLLECTION_NAME,
                    "persist_directory": settings.CHROMA_PERSIST_DIRECTORY
                }
            else:
                stats = {
                    "total_chunks": 0,
                    "unique_papers": 0,
                    "unique_arxiv_ids": 0,
                    "chunk_types": {},
                    "collection_name": settings.CHROMA_COLLECTION_NAME,
                    "persist_directory": settings.CHROMA_PERSIST_DIRECTORY
                }
            
            return {
                "success": True,
                "stats": stats
            }
            
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {
                "success": False,
                "error": str(e),
                "stats": {}
            }
    
    def reset_collection(self) -> Dict[str, Any]:
        """Reset (delete all data from) the ChromaDB collection."""
        try:
            # Delete the collection
            self.client.delete_collection(name=settings.CHROMA_COLLECTION_NAME)
            
            # Recreate the collection
            self.collection = self.client.create_collection(
                name=settings.CHROMA_COLLECTION_NAME,
                metadata={
                    "description": "Portfolio management papers from arXiv",
                    "created_at": datetime.now().isoformat(),
                    "hnsw:space": "cosine"
                }
            )
            
            logger.info(f"Reset ChromaDB collection: {settings.CHROMA_COLLECTION_NAME}")
            
            return {
                "success": True,
                "message": "Collection reset successfully"
            }
            
        except Exception as e:
            logger.error(f"Error resetting collection: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def close(self):
        """Close all resources."""
        try:
            if hasattr(self, 'embedding_service'):
                await self.embedding_service.close_session()
        except Exception as e:
            logger.error(f"Error closing ChromaDB service: {e}")
