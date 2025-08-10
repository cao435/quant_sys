"""
Data pipeline service for processing papers through the complete pipeline.
"""
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

from ..core.config import settings
from ..models.paper import Paper
from ..core.database import AsyncSessionLocal
from .pdf_processor import PDFProcessor
from .text_chunker import TextChunker
from .embedding_service import EmbeddingService
from .chroma_service import ChromaDBService

logger = logging.getLogger(__name__)

class DataPipeline:
    """Complete data processing pipeline for papers."""
    
    def __init__(self):
        self.pdf_processor = PDFProcessor()
        self.text_chunker = TextChunker()
        self.embedding_service = EmbeddingService()
        self.chroma_service = ChromaDBService()
        
        # Pipeline configuration
        self.max_concurrent_papers = 3  # Process max 3 papers simultaneously
        self.enable_embeddings = True
        self.enable_chromadb = True  # Use ChromaDB for vector storage
        self.skip_existing = True
    
    async def process_single_paper(
        self, 
        paper_id: int, 
        force_reprocess: bool = False,
        include_embeddings: bool = True
    ) -> Dict[str, Any]:
        """
        Process a single paper through the complete pipeline.
        """
        start_time = datetime.now()
        pipeline_result = {
            'success': False,
            'paper_id': paper_id,
            'steps_completed': [],
            'errors': [],
            'processing_time': 0
        }
        
        try:
            async with AsyncSessionLocal() as session:
                # Get paper
                paper = await session.get(Paper, paper_id)
                if not paper:
                    raise ValueError(f"Paper {paper_id} not found")
                
                pipeline_result.update({
                    'arxiv_id': paper.arxiv_id,
                    'title': paper.title
                })
                
                # Check if already processed
                if not force_reprocess and paper.is_processed and paper.is_embedded:
                    logger.info(f"Paper {paper.arxiv_id} already fully processed, skipping")
                    pipeline_result.update({
                        'success': True,
                        'message': 'Already processed',
                        'processing_time': (datetime.now() - start_time).total_seconds()
                    })
                    return pipeline_result
                
                # Step 1: PDF Processing (if needed)
                if not paper.text_content or force_reprocess:
                    if not paper.pdf_path:
                        raise ValueError(f"No PDF path for paper {paper.arxiv_id}")
                    
                    logger.info(f"Step 1: Processing PDF for {paper.arxiv_id}")
                    pdf_result = self.pdf_processor.process_pdf(
                        pdf_path=paper.pdf_path,
                        paper_id=paper.id,
                        arxiv_id=paper.arxiv_id
                    )
                    
                    if not pdf_result['success']:
                        raise Exception(f"PDF processing failed: {pdf_result.get('error')}")
                    
                    # Update paper with extracted text
                    paper.text_content = pdf_result['cleaned_text']
                    paper.word_count = len(paper.text_content.split())
                    await session.commit()
                    
                    pipeline_result['steps_completed'].append('pdf_processing')
                    pipeline_result['pdf_processing'] = {
                        'word_count': pdf_result['extraction_metadata']['word_count'],
                        'char_count': pdf_result['extraction_metadata']['char_count'],
                        'pages': pdf_result['extraction_metadata']['total_pages'],
                        'sections_found': len(pdf_result.get('sections', []))
                    }
                
                # Step 2: Text Chunking (if needed)
                if not paper.is_processed or force_reprocess:
                    logger.info(f"Step 2: Chunking text for {paper.arxiv_id}")
                    
                    chunking_result = await self.text_chunker.process_paper_chunking(paper.id)
                    
                    if not chunking_result['success']:
                        raise Exception(f"Text chunking failed: {chunking_result.get('error')}")
                    
                    pipeline_result['steps_completed'].append('text_chunking')
                    pipeline_result['text_chunking'] = {
                        'chunks_created': chunking_result['chunks_created'],
                        'total_tokens': chunking_result['total_tokens'],
                        'chunk_types': chunking_result['chunk_types']
                    }
                
                # Step 3: Embedding Generation (if needed and enabled)
                if include_embeddings and self.enable_embeddings and (not paper.is_embedded or force_reprocess):
                    logger.info(f"Step 3: Generating embeddings for {paper.arxiv_id}")
                    
                    embedding_result = await self.embedding_service.embed_paper_chunks(paper.id)
                    
                    if not embedding_result['success']:
                        logger.warning(f"Embedding generation failed for {paper.arxiv_id}: {embedding_result.get('error')}")
                        pipeline_result['errors'].append(f"Embedding failed: {embedding_result.get('error')}")
                    else:
                        pipeline_result['steps_completed'].append('embedding_generation')
                        pipeline_result['embedding_generation'] = {
                            'total_chunks': embedding_result['total_chunks'],
                            'successful_embeddings': embedding_result['successful_embeddings'],
                            'failed_embeddings': embedding_result['failed_embeddings'],
                            'embedding_model': embedding_result['embedding_model']
                        }
                        
                        # Step 4: ChromaDB Storage (if enabled)
                        if self.enable_chromadb:
                            logger.info(f"Step 4: Adding to ChromaDB for {paper.arxiv_id}")
                            
                            # Get chunks for ChromaDB
                            from sqlalchemy import select
                            from ..models.paper import PaperChunk
                            
                            chunks_query = select(PaperChunk).where(
                                PaperChunk.paper_id == paper.id,
                                PaperChunk.is_embedded == True
                            )
                            chunks_result = await session.execute(chunks_query)
                            chunks = chunks_result.scalars().all()
                            
                            # Prepare chunks for ChromaDB
                            chroma_chunks = []
                            for chunk in chunks:
                                chroma_chunk = {
                                    'text': chunk.content,
                                    'type': chunk.chunk_type,
                                    'word_count': len(chunk.content.split()),
                                    'paper_metadata': {
                                        'title': paper.title,
                                        'authors': paper.authors.split(', ') if paper.authors else [],
                                        'categories': paper.categories.split(', ') if paper.categories else [],
                                        'published_date': paper.published_date.isoformat() if paper.published_date else None
                                    }
                                }
                                chroma_chunks.append(chroma_chunk)
                            
                            # Add to ChromaDB
                            chroma_result = await self.chroma_service.add_chunk_embeddings(
                                chunks=chroma_chunks,
                                paper_id=paper.id,
                                arxiv_id=paper.arxiv_id
                            )
                            
                            if chroma_result['success']:
                                pipeline_result['steps_completed'].append('chromadb_storage')
                                pipeline_result['chromadb_storage'] = {
                                    'chunks_added': chroma_result['chunks_added'],
                                    'collection_size': chroma_result['collection_size']
                                }
                            else:
                                logger.warning(f"ChromaDB storage failed for {paper.arxiv_id}: {chroma_result.get('error')}")
                                pipeline_result['errors'].append(f"ChromaDB storage failed: {chroma_result.get('error')}")
                
                # Update final status
                await session.refresh(paper)
                pipeline_result.update({
                    'success': True,
                    'final_status': {
                        'is_processed': paper.is_processed,
                        'is_embedded': paper.is_embedded,
                        'chunk_count': paper.chunk_count,
                        'word_count': paper.word_count
                    }
                })
                
        except Exception as e:
            logger.error(f"Error in pipeline for paper {paper_id}: {e}")
            pipeline_result['errors'].append(str(e))
        
        finally:
            pipeline_result['processing_time'] = (datetime.now() - start_time).total_seconds()
        
        return pipeline_result
    
    async def process_multiple_papers(
        self, 
        paper_ids: List[int], 
        force_reprocess: bool = False,
        include_embeddings: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Process multiple papers concurrently.
        """
        semaphore = asyncio.Semaphore(self.max_concurrent_papers)
        
        async def process_with_semaphore(paper_id: int):
            async with semaphore:
                return await self.process_single_paper(
                    paper_id, 
                    force_reprocess=force_reprocess,
                    include_embeddings=include_embeddings
                )
        
        # Create tasks for all papers
        tasks = [process_with_semaphore(paper_id) for paper_id in paper_ids]
        
        # Process papers concurrently
        logger.info(f"Starting pipeline processing for {len(paper_ids)} papers with max {self.max_concurrent_papers} concurrent")
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle exceptions
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"Exception processing paper {paper_ids[i]}: {result}")
                processed_results.append({
                    'success': False,
                    'paper_id': paper_ids[i],
                    'error': str(result),
                    'steps_completed': [],
                    'processing_time': 0
                })
            else:
                processed_results.append(result)
        
        return processed_results
    
    async def process_unprocessed_papers(
        self, 
        limit: int = None, 
        include_embeddings: bool = True
    ) -> Dict[str, Any]:
        """
        Process all unprocessed papers in the database.
        """
        start_time = datetime.now()
        
        try:
            async with AsyncSessionLocal() as session:
                # Find unprocessed papers
                from sqlalchemy import select, or_
                query = select(Paper.id).where(
                    or_(Paper.is_processed == False, Paper.text_content.is_(None))
                )
                if limit:
                    query = query.limit(limit)
                
                result = await session.execute(query)
                paper_ids = [row[0] for row in result.fetchall()]
                
                if not paper_ids:
                    return {
                        'success': True,
                        'message': 'No unprocessed papers found',
                        'papers_processed': 0,
                        'processing_time': (datetime.now() - start_time).total_seconds()
                    }
                
                logger.info(f"Found {len(paper_ids)} unprocessed papers")
                
                # Process papers
                results = await self.process_multiple_papers(
                    paper_ids, 
                    force_reprocess=False,
                    include_embeddings=include_embeddings
                )
                
                # Analyze results
                successful = sum(1 for r in results if r['success'])
                failed = len(results) - successful
                
                steps_summary = {}
                for result in results:
                    for step in result.get('steps_completed', []):
                        steps_summary[step] = steps_summary.get(step, 0) + 1
                
                return {
                    'success': True,
                    'papers_processed': len(results),
                    'successful': successful,
                    'failed': failed,
                    'steps_summary': steps_summary,
                    'processing_time': (datetime.now() - start_time).total_seconds(),
                    'detailed_results': results
                }
        
        except Exception as e:
            logger.error(f"Error processing unprocessed papers: {e}")
            return {
                'success': False,
                'error': str(e),
                'processing_time': (datetime.now() - start_time).total_seconds()
            }
    
    async def get_pipeline_stats(self) -> Dict[str, Any]:
        """Get pipeline processing statistics."""
        try:
            async with AsyncSessionLocal() as session:
                from sqlalchemy import select, func
                
                # Total papers
                total_papers_result = await session.execute(select(func.count(Paper.id)))
                total_papers = total_papers_result.scalar()
                
                # Papers with PDFs
                papers_with_pdfs_result = await session.execute(
                    select(func.count(Paper.id)).where(Paper.pdf_path.isnot(None))
                )
                papers_with_pdfs = papers_with_pdfs_result.scalar()
                
                # Papers with text content
                papers_with_text_result = await session.execute(
                    select(func.count(Paper.id)).where(Paper.text_content.isnot(None))
                )
                papers_with_text = papers_with_text_result.scalar()
                
                # Processed papers
                processed_papers_result = await session.execute(
                    select(func.count(Paper.id)).where(Paper.is_processed == True)
                )
                processed_papers = processed_papers_result.scalar()
                
                # Embedded papers
                embedded_papers_result = await session.execute(
                    select(func.count(Paper.id)).where(Paper.is_embedded == True)
                )
                embedded_papers = embedded_papers_result.scalar()
                
                # Total chunks
                from ..models.paper import PaperChunk
                total_chunks_result = await session.execute(select(func.count(PaperChunk.id)))
                total_chunks = total_chunks_result.scalar()
                
                # Embedded chunks
                embedded_chunks_result = await session.execute(
                    select(func.count(PaperChunk.id)).where(PaperChunk.is_embedded == True)
                )
                embedded_chunks = embedded_chunks_result.scalar()
                
                # Papers with errors
                papers_with_errors_result = await session.execute(
                    select(func.count(Paper.id)).where(Paper.processing_error.isnot(None))
                )
                papers_with_errors = papers_with_errors_result.scalar()
                
                return {
                    'total_papers': total_papers,
                    'papers_with_pdfs': papers_with_pdfs,
                    'papers_with_text': papers_with_text,
                    'processed_papers': processed_papers,
                    'embedded_papers': embedded_papers,
                    'papers_with_errors': papers_with_errors,
                    'total_chunks': total_chunks,
                    'embedded_chunks': embedded_chunks,
                    'processing_rates': {
                        'pdf_download_rate': papers_with_pdfs / max(total_papers, 1) * 100,
                        'text_extraction_rate': papers_with_text / max(total_papers, 1) * 100,
                        'processing_rate': processed_papers / max(total_papers, 1) * 100,
                        'embedding_rate': embedded_papers / max(total_papers, 1) * 100,
                        'chunk_embedding_rate': embedded_chunks / max(total_chunks, 1) * 100,
                        'error_rate': papers_with_errors / max(total_papers, 1) * 100
                    }
                }
        
        except Exception as e:
            logger.error(f"Error getting pipeline stats: {e}")
            return {}
    
    async def cleanup_failed_processing(self) -> Dict[str, Any]:
        """Clean up papers that failed processing."""
        try:
            async with AsyncSessionLocal() as session:
                from sqlalchemy import update, delete, select
                
                # Reset papers with processing errors
                await session.execute(
                    update(Paper)
                    .where(Paper.processing_error.isnot(None))
                    .values(processing_error=None, is_processed=False)
                )
                
                # Get paper IDs that are not processed
                unprocessed_papers = await session.execute(
                    select(Paper.id).where(Paper.is_processed == False)
                )
                unprocessed_ids = [row[0] for row in unprocessed_papers.fetchall()]
                
                # Delete chunks for non-processed papers
                chunks_deleted = 0
                if unprocessed_ids:
                    from ..models.paper import PaperChunk
                    chunks_result = await session.execute(
                        delete(PaperChunk).where(PaperChunk.paper_id.in_(unprocessed_ids))
                    )
                    chunks_deleted = chunks_result.rowcount
                
                await session.commit()
                
                return {
                    'success': True,
                    'message': 'Cleaned up failed processing',
                    'chunks_deleted': chunks_deleted
                }
        
        except Exception as e:
            logger.error(f"Error cleaning up failed processing: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    async def close(self):
        """Close pipeline resources."""
        await self.embedding_service.close_session()
