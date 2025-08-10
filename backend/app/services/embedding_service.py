"""
Embedding service using Silicon Flow API for vector embeddings.
"""
import asyncio
import aiohttp
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import logging
import json
import time

from ..core.config import settings
from ..models.paper import Paper, PaperChunk
from ..core.database import AsyncSessionLocal

logger = logging.getLogger(__name__)

class EmbeddingService:
    """Service for generating embeddings using Silicon Flow API."""
    
    def __init__(self):
        self.api_key = settings.SILICON_FLOW_API_KEY
        self.base_url = settings.SILICON_FLOW_BASE_URL
        self.model = settings.SILICON_FLOW_EMBEDDING_MODEL
        self.max_retries = 3
        self.retry_delay = 1.0
        self.batch_size = 100  # Process embeddings in batches
        self.rate_limit_delay = 0.1  # Delay between requests to avoid rate limits
        
        # Request session for connection pooling
        self.session = None
    
    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create HTTP session."""
        if self.session is None or self.session.closed:
            timeout = aiohttp.ClientTimeout(total=60)
            self.session = aiohttp.ClientSession(timeout=timeout)
        return self.session
    
    async def close_session(self):
        """Close HTTP session."""
        if self.session and not self.session.closed:
            await self.session.close()
    
    async def _make_embedding_request(self, texts: List[str]) -> Dict[str, Any]:
        """Make a request to Silicon Flow embedding API."""
        if not texts:
            return {"data": [], "usage": {"total_tokens": 0}}
        
        # Prepare request
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "input": texts,
            "encoding_format": "float"
        }
        
        session = await self._get_session()
        
        for attempt in range(self.max_retries):
            try:
                url = f"{self.base_url}/embeddings"
                
                async with session.post(url, headers=headers, json=payload) as response:
                    if response.status == 200:
                        result = await response.json()
                        return result
                    elif response.status == 429:
                        # Rate limit - wait longer
                        wait_time = self.retry_delay * (2 ** attempt)
                        logger.warning(f"Rate limited, waiting {wait_time}s before retry {attempt + 1}")
                        await asyncio.sleep(wait_time)
                        continue
                    elif response.status in [400, 401, 403]:
                        # Client error - don't retry
                        error_text = await response.text()
                        raise Exception(f"API error {response.status}: {error_text}")
                    else:
                        # Server error - retry
                        error_text = await response.text()
                        logger.warning(f"Server error {response.status}, attempt {attempt + 1}: {error_text}")
                        if attempt < self.max_retries - 1:
                            await asyncio.sleep(self.retry_delay * (2 ** attempt))
                            continue
                        else:
                            raise Exception(f"Server error {response.status}: {error_text}")
            
            except asyncio.TimeoutError:
                logger.warning(f"Request timeout, attempt {attempt + 1}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                    continue
                else:
                    raise Exception("Request timeout after retries")
            
            except Exception as e:
                if attempt < self.max_retries - 1:
                    logger.warning(f"Request failed, attempt {attempt + 1}: {e}")
                    await asyncio.sleep(self.retry_delay)
                    continue
                else:
                    raise
        
        raise Exception("Max retries exceeded")
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of texts with fallback to local model.
        """
        if not texts:
            return []
        
        # Try Silicon Flow API first
        try:
            return await self._generate_embeddings_api(texts)
        except Exception as e:
            logger.warning(f"Silicon Flow API failed: {e}, falling back to local model")
            return await self._generate_embeddings_local(texts)
    
    async def _generate_embeddings_api(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using Silicon Flow API."""
        all_embeddings = []
        total_texts = len(texts)
        
        # Process in batches to avoid hitting API limits
        for i in range(0, total_texts, self.batch_size):
            batch_texts = texts[i:i + self.batch_size]
            batch_num = i // self.batch_size + 1
            total_batches = (total_texts + self.batch_size - 1) // self.batch_size
            
            logger.info(f"Processing embedding batch {batch_num}/{total_batches} ({len(batch_texts)} texts)")
            
            try:
                # Add rate limiting delay
                if i > 0:
                    await asyncio.sleep(self.rate_limit_delay)
                
                result = await self._make_embedding_request(batch_texts)
                
                # Extract embeddings from response
                embeddings_data = result.get("data", [])
                batch_embeddings = []
                
                for item in embeddings_data:
                    embedding = item.get("embedding", [])
                    if embedding:
                        batch_embeddings.append(embedding)
                
                if len(batch_embeddings) != len(batch_texts):
                    logger.warning(f"Mismatch in batch embedding count: expected {len(batch_texts)}, got {len(batch_embeddings)}")
                
                all_embeddings.extend(batch_embeddings)
                
                # Log usage info if available
                usage = result.get("usage", {})
                if usage:
                    logger.info(f"Batch {batch_num} usage: {usage.get('total_tokens', 0)} tokens")
            
            except Exception as e:
                logger.error(f"Error generating embeddings for batch {batch_num}: {e}")
                # Add empty embeddings for failed batch
                all_embeddings.extend([[] for _ in batch_texts])
        
        logger.info(f"Generated {len(all_embeddings)} embeddings for {total_texts} texts")
        return all_embeddings
    
    async def _generate_embeddings_local(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using local model as fallback."""
        try:
            from .local_embedding_service import LocalEmbeddingService
            
            if not hasattr(self, '_local_service'):
                logger.info("Initializing local embedding service...")
                self._local_service = LocalEmbeddingService()
            
            logger.info(f"Using local embedding model for {len(texts)} texts")
            embeddings = await self._local_service.generate_embeddings(texts)
            
            if embeddings:
                logger.info(f"Successfully generated {len(embeddings)} local embeddings")
                return embeddings
            else:
                logger.error("Local embedding generation failed")
                # Return empty embeddings as last resort
                return [[] for _ in texts]
                
        except ImportError:
            logger.error("Local embedding service not available (sentence-transformers not installed)")
            # Return empty embeddings as last resort
            return [[] for _ in texts]
        except Exception as e:
            logger.error(f"Local embedding generation failed: {e}")
            # Return empty embeddings as last resort
            return [[] for _ in texts]
    
    async def generate_single_embedding(self, text: str) -> Optional[List[float]]:
        """Generate embedding for a single text."""
        if not text.strip():
            return None
        
        try:
            embeddings = await self.generate_embeddings([text])
            return embeddings[0] if embeddings else None
        except Exception as e:
            logger.error(f"Error generating single embedding: {e}")
            return None
    
    def validate_embedding(self, embedding: List[float]) -> bool:
        """Validate that an embedding is valid."""
        if not embedding:
            return False
        
        if not isinstance(embedding, list):
            return False
        
        if len(embedding) == 0:
            return False
        
        # Check if all values are numbers
        try:
            float_embedding = [float(x) for x in embedding]
            return True
        except (ValueError, TypeError):
            return False
    
    def calculate_embedding_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calculate cosine similarity between two embeddings."""
        try:
            if not embedding1 or not embedding2:
                return 0.0
            
            # Convert to numpy arrays
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # Calculate cosine similarity
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            similarity = dot_product / (norm1 * norm2)
            return float(similarity)
        
        except Exception as e:
            logger.error(f"Error calculating similarity: {e}")
            return 0.0
    
    async def embed_paper_chunks(self, paper_id: int) -> Dict[str, Any]:
        """
        Generate embeddings for all chunks of a paper.
        """
        start_time = datetime.now()
        
        try:
            async with AsyncSessionLocal() as session:
                # Get paper
                paper = await session.get(Paper, paper_id)
                if not paper:
                    raise ValueError(f"Paper with ID {paper_id} not found")
                
                # Get chunks
                from sqlalchemy import select
                chunks_query = select(PaperChunk).where(PaperChunk.paper_id == paper_id).order_by(PaperChunk.chunk_index)
                chunks_result = await session.execute(chunks_query)
                chunks = chunks_result.scalars().all()
                
                if not chunks:
                    raise ValueError(f"No chunks found for paper {paper_id}")
                
                # Prepare texts for embedding
                chunk_texts = []
                chunk_objects = []
                
                for chunk in chunks:
                    if chunk.content and len(chunk.content.strip()) > 0:
                        chunk_texts.append(chunk.content.strip())
                        chunk_objects.append(chunk)
                
                if not chunk_texts:
                    raise ValueError("No valid chunk content found")
                
                logger.info(f"Generating embeddings for {len(chunk_texts)} chunks from paper {paper.arxiv_id}")
                
                # Generate embeddings
                embeddings = await self.generate_embeddings(chunk_texts)
                
                # Validate and save embeddings
                successful_embeddings = 0
                failed_embeddings = 0
                
                for chunk, embedding in zip(chunk_objects, embeddings):
                    if self.validate_embedding(embedding):
                        # Store embedding as JSON string in database
                        chunk.embedding_vector = json.dumps(embedding)
                        chunk.is_embedded = True
                        successful_embeddings += 1
                    else:
                        logger.warning(f"Invalid embedding for chunk {chunk.id}")
                        failed_embeddings += 1
                
                # Update paper embedding status
                if successful_embeddings > 0:
                    paper.is_embedded = True
                    paper.embedding_model = self.model
                    paper.embedding_created_at = datetime.now()
                
                await session.commit()
                
                processing_time = (datetime.now() - start_time).total_seconds()
                
                result = {
                    'success': True,
                    'paper_id': paper_id,
                    'arxiv_id': paper.arxiv_id,
                    'total_chunks': len(chunk_objects),
                    'successful_embeddings': successful_embeddings,
                    'failed_embeddings': failed_embeddings,
                    'embedding_model': self.model,
                    'processing_time': processing_time
                }
                
                logger.info(f"Embedding completed for paper {paper.arxiv_id}: {successful_embeddings} successful, {failed_embeddings} failed")
                
                return result
        
        except Exception as e:
            logger.error(f"Error embedding paper chunks for {paper_id}: {e}")
            return {
                'success': False,
                'paper_id': paper_id,
                'error': str(e),
                'processing_time': (datetime.now() - start_time).total_seconds()
            }
    
    async def search_similar_chunks(
        self, 
        query_text: str, 
        limit: int = 5, 
        similarity_threshold: float = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar chunks based on query text.
        """
        if similarity_threshold is None:
            similarity_threshold = settings.SIMILARITY_THRESHOLD
        
        try:
            # Generate embedding for query
            query_embedding = await self.generate_single_embedding(query_text)
            if not query_embedding:
                return []
            
            # Get all embedded chunks from database
            async with AsyncSessionLocal() as session:
                from sqlalchemy import select
                chunks_query = select(PaperChunk).where(
                    (PaperChunk.is_embedded == True) & 
                    (PaperChunk.embedding_vector.isnot(None))
                )
                chunks_result = await session.execute(chunks_query)
                chunks = chunks_result.scalars().all()
                
                if not chunks:
                    return []
                
                # Calculate similarities
                similarities = []
                
                for chunk in chunks:
                    if chunk.embedding_vector:
                        try:
                            chunk_embedding = json.loads(chunk.embedding_vector)
                            similarity = self.calculate_embedding_similarity(query_embedding, chunk_embedding)
                            
                            if similarity >= similarity_threshold:
                                similarities.append({
                                    'chunk': chunk,
                                    'similarity': similarity
                                })
                        except Exception as e:
                            logger.warning(f"Error processing chunk {chunk.id}: {e}")
                            continue
                
                # Sort by similarity and limit results
                similarities.sort(key=lambda x: x['similarity'], reverse=True)
                top_results = similarities[:limit]
                
                # Format results
                results = []
                for item in top_results:
                    chunk = item['chunk']
                    results.append({
                        'chunk_id': chunk.id,
                        'paper_id': chunk.paper_id,
                        'arxiv_id': chunk.arxiv_id,
                        'content': chunk.content,
                        'chunk_type': chunk.chunk_type,
                        'similarity_score': item['similarity'],
                        'word_count': chunk.word_count,
                        'token_count': chunk.token_count
                    })
                
                return results
        
        except Exception as e:
            logger.error(f"Error searching similar chunks: {e}")
            return []
    
    async def get_embedding_stats(self) -> Dict[str, Any]:
        """Get statistics about embeddings in the database."""
        try:
            async with AsyncSessionLocal() as session:
                from sqlalchemy import select, func, distinct
                
                # Count total chunks
                total_chunks_result = await session.execute(select(func.count(PaperChunk.id)))
                total_chunks = total_chunks_result.scalar()
                
                # Count embedded chunks
                embedded_chunks_result = await session.execute(
                    select(func.count(PaperChunk.id)).where(PaperChunk.is_embedded == True)
                )
                embedded_chunks = embedded_chunks_result.scalar()
                
                # Count papers with embeddings
                embedded_papers_result = await session.execute(
                    select(func.count(distinct(PaperChunk.paper_id))).where(PaperChunk.is_embedded == True)
                )
                embedded_papers = embedded_papers_result.scalar()
                
                # Get embedding model info
                models_result = await session.execute(
                    select(Paper.embedding_model, func.count().label('count'))
                    .where(Paper.is_embedded == True)
                    .group_by(Paper.embedding_model)
                )
                models = models_result.fetchall()
                
                return {
                    'total_chunks': total_chunks,
                    'embedded_chunks': embedded_chunks,
                    'embedding_rate': embedded_chunks / max(total_chunks, 1) * 100,
                    'embedded_papers': embedded_papers,
                    'embedding_models': [{'model': row[0], 'count': row[1]} for row in models],
                    'current_model': self.model
                }
        
        except Exception as e:
            logger.error(f"Error getting embedding stats: {e}")
            return {}
