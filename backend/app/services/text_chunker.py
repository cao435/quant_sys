"""
Text chunking service for splitting documents into semantic chunks.
"""
import re
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import logging
import tiktoken
from langchain.text_splitter import RecursiveCharacterTextSplitter, TokenTextSplitter
from langchain.schema import Document

from ..core.config import settings
from ..models.paper import Paper, PaperChunk
from ..core.database import AsyncSessionLocal
from ..utils.text_processing import clean_text, extract_sections

logger = logging.getLogger(__name__)

class TextChunker:
    """Service for chunking text into meaningful segments."""
    
    def __init__(self):
        self.chunk_size = settings.CHUNK_SIZE
        self.chunk_overlap = settings.CHUNK_OVERLAP
        self.max_chunk_size = settings.MAX_CHUNK_SIZE
        self.min_chunk_size = settings.MIN_CHUNK_SIZE
        
        # Initialize tokenizer for token counting
        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")  # GPT-4 tokenizer
        except Exception as e:
            logger.warning(f"Could not load tiktoken encoder: {e}")
            self.tokenizer = None
    
    def count_tokens(self, text: str) -> int:
        """Count tokens in text."""
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        else:
            # Fallback: rough estimation (1 token ≈ 4 characters)
            return len(text) // 4
    
    def create_recursive_splitter(self, chunk_size: int = None, chunk_overlap: int = None) -> RecursiveCharacterTextSplitter:
        """Create a recursive character text splitter."""
        chunk_size = chunk_size or self.chunk_size
        chunk_overlap = chunk_overlap or self.chunk_overlap
        
        return RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=[
                "\n\n",  # Paragraphs
                "\n",    # Lines
                ". ",    # Sentences
                "! ",    
                "? ",
                "; ",    # Clauses
                ", ",    # Phrases
                " ",     # Words
                ""       # Characters
            ],
            keep_separator=True
        )
    
    def create_token_splitter(self, chunk_size: int = None, chunk_overlap: int = None) -> TokenTextSplitter:
        """Create a token-based text splitter."""
        chunk_size = chunk_size or self.chunk_size
        chunk_overlap = chunk_overlap or self.chunk_overlap
        
        return TokenTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            encoding_name="cl100k_base"
        )
    
    def semantic_chunking(self, text: str, title: str = "") -> List[Dict[str, Any]]:
        """
        Create semantic chunks based on document structure.
        """
        chunks = []
        
        try:
            # Extract sections first
            sections = extract_sections(text)
            
            if sections and len(sections) > 2:
                # If we have good section detection, chunk by sections
                for i, section in enumerate(sections):
                    section_text = section.get('content', '')
                    section_title = section.get('title', f'Section {i+1}')
                    
                    if len(section_text.strip()) < self.min_chunk_size:
                        continue
                    
                    # If section is too large, split it further
                    if self.count_tokens(section_text) > self.chunk_size:
                        sub_chunks = self._split_large_section(section_text, section_title)
                        chunks.extend(sub_chunks)
                    else:
                        chunks.append({
                            'content': section_text.strip(),
                            'chunk_type': 'section',
                            'section_title': section_title,
                            'section_number': section.get('number'),
                            'word_count': len(section_text.split()),
                            'token_count': self.count_tokens(section_text)
                        })
            else:
                # Fallback to recursive splitting
                chunks = self._recursive_chunking(text, title)
        
        except Exception as e:
            logger.error(f"Error in semantic chunking: {e}")
            # Fallback to simple chunking
            chunks = self._recursive_chunking(text, title)
        
        return chunks
    
    def _split_large_section(self, section_text: str, section_title: str) -> List[Dict[str, Any]]:
        """Split a large section into smaller chunks."""
        splitter = self.create_recursive_splitter()
        text_chunks = splitter.split_text(section_text)
        
        chunks = []
        for i, chunk_text in enumerate(text_chunks):
            chunks.append({
                'content': chunk_text.strip(),
                'chunk_type': 'section_part',
                'section_title': section_title,
                'part_index': i,
                'word_count': len(chunk_text.split()),
                'token_count': self.count_tokens(chunk_text)
            })
        
        return chunks
    
    def _recursive_chunking(self, text: str, title: str = "") -> List[Dict[str, Any]]:
        """Fallback recursive chunking method."""
        splitter = self.create_recursive_splitter()
        text_chunks = splitter.split_text(text)
        
        chunks = []
        for i, chunk_text in enumerate(text_chunks):
            chunks.append({
                'content': chunk_text.strip(),
                'chunk_type': 'recursive',
                'chunk_index': i,
                'word_count': len(chunk_text.split()),
                'token_count': self.count_tokens(chunk_text)
            })
        
        return chunks
    
    def extract_special_chunks(self, text: str) -> List[Dict[str, Any]]:
        """Extract special chunks like abstract, introduction, conclusion."""
        special_chunks = []
        
        try:
            # Extract abstract
            abstract_patterns = [
                r'(?i)(?:^|\n)\s*(?:abstract|summary)\s*[:\-.]?\s*(.*?)(?=\n\s*(?:keywords?|introduction|1\.|I\.|\n\n))',
                r'(?i)(?:^|\n)\s*(.*?)(?=\n\s*(?:keywords?|introduction|1\.|I\.))'
            ]
            
            for pattern in abstract_patterns:
                match = re.search(pattern, text, re.DOTALL)
                if match:
                    abstract_text = match.group(1).strip()
                    if 50 <= len(abstract_text) <= 2000:  # Reasonable abstract length
                        special_chunks.append({
                            'content': abstract_text,
                            'chunk_type': 'abstract',
                            'word_count': len(abstract_text.split()),
                            'token_count': self.count_tokens(abstract_text)
                        })
                        break
            
            # Extract conclusion
            conclusion_patterns = [
                r'(?i)(?:^|\n)\s*(?:conclusion|conclusions|summary|final remarks)\s*[:\-.]?\s*(.*?)(?=\n\s*(?:references|bibliography|acknowledgments|$))',
            ]
            
            for pattern in conclusion_patterns:
                match = re.search(pattern, text, re.DOTALL)
                if match:
                    conclusion_text = match.group(1).strip()
                    if len(conclusion_text) >= 100:
                        special_chunks.append({
                            'content': conclusion_text,
                            'chunk_type': 'conclusion',
                            'word_count': len(conclusion_text.split()),
                            'token_count': self.count_tokens(conclusion_text)
                        })
                        break
        
        except Exception as e:
            logger.error(f"Error extracting special chunks: {e}")
        
        return special_chunks
    
    def chunk_paper(self, paper_id: int, text: str, title: str = "") -> List[Dict[str, Any]]:
        """
        Main method to chunk a paper's text.
        Returns list of chunk dictionaries ready for database storage.
        """
        start_time = datetime.now()
        
        try:
            # Clean text first
            cleaned_text = clean_text(text)
            
            if len(cleaned_text.strip()) < self.min_chunk_size:
                logger.warning(f"Text too short for chunking: {len(cleaned_text)} characters")
                return []
            
            # Extract special chunks (abstract, conclusion)
            special_chunks = self.extract_special_chunks(cleaned_text)
            
            # Create semantic chunks
            content_chunks = self.semantic_chunking(cleaned_text, title)
            
            # Combine all chunks
            all_chunks = special_chunks + content_chunks
            
            # Prepare chunks for database
            db_chunks = []
            for i, chunk_data in enumerate(all_chunks):
                if len(chunk_data['content'].strip()) < self.min_chunk_size:
                    continue
                
                db_chunk = {
                    'paper_id': paper_id,
                    'content': chunk_data['content'],
                    'chunk_index': i,
                    'chunk_type': chunk_data.get('chunk_type', 'content'),
                    'word_count': chunk_data.get('word_count', len(chunk_data['content'].split())),
                    'token_count': chunk_data.get('token_count', self.count_tokens(chunk_data['content'])),
                    'section_title': chunk_data.get('section_title'),
                    'section_number': chunk_data.get('section_number'),
                    'part_index': chunk_data.get('part_index')
                }
                
                db_chunks.append(db_chunk)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            logger.info(f"Created {len(db_chunks)} chunks for paper {paper_id} in {processing_time:.2f}s")
            
            return db_chunks
        
        except Exception as e:
            logger.error(f"Error chunking paper {paper_id}: {e}")
            return []
    
    async def save_chunks_to_db(self, paper: Paper, chunks_data: List[Dict[str, Any]]) -> List[PaperChunk]:
        """Save chunks to database."""
        saved_chunks = []
        
        try:
            async with AsyncSessionLocal() as session:
                # Delete existing chunks for this paper
                from sqlalchemy import text
                await session.execute(
                    text("DELETE FROM paper_chunks WHERE paper_id = :paper_id"),
                    {"paper_id": paper.id}
                )
                
                # Create new chunks
                for chunk_data in chunks_data:
                    chunk = PaperChunk(
                        paper_id=paper.id,
                        arxiv_id=paper.arxiv_id,
                        content=chunk_data['content'],
                        chunk_index=chunk_data['chunk_index'],
                        chunk_type=chunk_data.get('chunk_type'),
                        word_count=chunk_data.get('word_count', 0),
                        token_count=chunk_data.get('token_count', 0)
                    )
                    
                    session.add(chunk)
                    saved_chunks.append(chunk)
                
                # Update paper chunk count
                paper.chunk_count = len(saved_chunks)
                paper.is_processed = True
                
                await session.commit()
                logger.info(f"Saved {len(saved_chunks)} chunks for paper {paper.arxiv_id}")
        
        except Exception as e:
            logger.error(f"Error saving chunks to database: {e}")
            raise
        
        return saved_chunks
    
    async def process_paper_chunking(self, paper_id: int) -> Dict[str, Any]:
        """
        Complete pipeline to process a paper's text into chunks.
        """
        start_time = datetime.now()
        
        try:
            async with AsyncSessionLocal() as session:
                # Get paper
                paper = await session.get(Paper, paper_id)
                if not paper:
                    raise ValueError(f"Paper with ID {paper_id} not found")
                
                if not paper.text_content:
                    raise ValueError(f"Paper {paper.arxiv_id} has no text content")
                
                # Create chunks
                chunks_data = self.chunk_paper(
                    paper_id=paper.id,
                    text=paper.text_content,
                    title=paper.title or ""
                )
                
                if not chunks_data:
                    raise ValueError("No chunks created")
                
                # Save chunks to database
                saved_chunks = await self.save_chunks_to_db(paper, chunks_data)
                
                processing_time = (datetime.now() - start_time).total_seconds()
                
                return {
                    'success': True,
                    'paper_id': paper_id,
                    'arxiv_id': paper.arxiv_id,
                    'chunks_created': len(saved_chunks),
                    'total_tokens': sum(chunk.token_count for chunk in saved_chunks),
                    'processing_time': processing_time,
                    'chunk_types': list(set(chunk.chunk_type for chunk in saved_chunks if chunk.chunk_type))
                }
        
        except Exception as e:
            logger.error(f"Error processing paper chunking for {paper_id}: {e}")
            return {
                'success': False,
                'paper_id': paper_id,
                'error': str(e),
                'processing_time': (datetime.now() - start_time).total_seconds()
            }
    
    def get_chunk_statistics(self, chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate statistics for a set of chunks."""
        if not chunks:
            return {}
        
        total_chunks = len(chunks)
        total_tokens = sum(chunk.get('token_count', 0) for chunk in chunks)
        total_words = sum(chunk.get('word_count', 0) for chunk in chunks)
        
        token_counts = [chunk.get('token_count', 0) for chunk in chunks]
        word_counts = [chunk.get('word_count', 0) for chunk in chunks]
        
        chunk_types = {}
        for chunk in chunks:
            chunk_type = chunk.get('chunk_type', 'unknown')
            chunk_types[chunk_type] = chunk_types.get(chunk_type, 0) + 1
        
        return {
            'total_chunks': total_chunks,
            'total_tokens': total_tokens,
            'total_words': total_words,
            'avg_tokens_per_chunk': total_tokens / total_chunks if total_chunks > 0 else 0,
            'avg_words_per_chunk': total_words / total_chunks if total_chunks > 0 else 0,
            'max_tokens': max(token_counts) if token_counts else 0,
            'min_tokens': min(token_counts) if token_counts else 0,
            'max_words': max(word_counts) if word_counts else 0,
            'min_words': min(word_counts) if word_counts else 0,
            'chunk_types': chunk_types
        }
