"""
Paper model for storing arXiv paper information.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Float, JSON
from sqlalchemy.sql import func
from datetime import datetime
from typing import Optional, List, Dict, Any

from ..core.database import Base

class Paper(Base):
    """Model for storing arXiv paper information."""
    
    __tablename__ = "papers"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # arXiv identifiers
    arxiv_id = Column(String(50), unique=True, index=True, nullable=False)
    arxiv_url = Column(String(255), nullable=True)
    pdf_url = Column(String(255), nullable=True)
    
    # Paper metadata
    title = Column(Text, nullable=False)
    abstract = Column(Text, nullable=True)
    authors = Column(JSON, nullable=True)  # List of author names
    categories = Column(JSON, nullable=True)  # List of categories
    primary_category = Column(String(50), nullable=True)
    
    # Dates
    published_date = Column(DateTime, nullable=True)
    updated_date = Column(DateTime, nullable=True)
    submitted_date = Column(DateTime, nullable=True)
    
    # File information
    pdf_path = Column(String(500), nullable=True)
    pdf_size = Column(Integer, nullable=True)  # Size in bytes
    
    # Processing status
    is_downloaded = Column(Boolean, default=False)
    is_processed = Column(Boolean, default=False)
    is_embedded = Column(Boolean, default=False)
    processing_error = Column(Text, nullable=True)
    
    # Content analysis
    text_content = Column(Text, nullable=True)
    chunk_count = Column(Integer, default=0)
    word_count = Column(Integer, default=0)
    
    # Metrics
    citation_count = Column(Integer, default=0)
    download_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    
    # Embeddings metadata
    embedding_model = Column(String(100), nullable=True)
    embedding_created_at = Column(DateTime, nullable=True)
    
    # Quality scores
    relevance_score = Column(Float, nullable=True)
    quality_score = Column(Float, nullable=True)
    
    # Additional metadata
    paper_metadata = Column(JSON, nullable=True)
    tags = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<Paper(arxiv_id='{self.arxiv_id}', title='{self.title[:50]}...')>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert paper to dictionary."""
        return {
            "id": self.id,
            "arxiv_id": self.arxiv_id,
            "arxiv_url": self.arxiv_url,
            "pdf_url": self.pdf_url,
            "title": self.title,
            "abstract": self.abstract,
            "authors": self.authors,
            "categories": self.categories,
            "primary_category": self.primary_category,
            "published_date": self.published_date.isoformat() if self.published_date else None,
            "updated_date": self.updated_date.isoformat() if self.updated_date else None,
            "submitted_date": self.submitted_date.isoformat() if self.submitted_date else None,
            "pdf_path": self.pdf_path,
            "pdf_size": self.pdf_size,
            "is_downloaded": self.is_downloaded,
            "is_processed": self.is_processed,
            "is_embedded": self.is_embedded,
            "processing_error": self.processing_error,
            "chunk_count": self.chunk_count,
            "word_count": self.word_count,
            "citation_count": self.citation_count,
            "download_count": self.download_count,
            "view_count": self.view_count,
            "embedding_model": self.embedding_model,
            "embedding_created_at": self.embedding_created_at.isoformat() if self.embedding_created_at else None,
            "relevance_score": self.relevance_score,
            "quality_score": self.quality_score,
            "paper_metadata": self.paper_metadata,
            "tags": self.tags,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }

class PaperChunk(Base):
    """Model for storing paper text chunks."""
    
    __tablename__ = "paper_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, nullable=False, index=True)
    arxiv_id = Column(String(50), nullable=False, index=True)
    
    # Chunk content
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    chunk_type = Column(String(50), nullable=True)  # title, abstract, body, references
    
    # Position information
    start_char = Column(Integer, nullable=True)
    end_char = Column(Integer, nullable=True)
    page_number = Column(Integer, nullable=True)
    
    # Processing metadata
    word_count = Column(Integer, default=0)
    token_count = Column(Integer, default=0)
    
    # Embedding information
    embedding_id = Column(String(100), nullable=True)  # ChromaDB document ID
    embedding_vector = Column(Text, nullable=True)  # JSON serialized embedding vector
    is_embedded = Column(Boolean, default=False)
    
    # Quality metrics
    relevance_score = Column(Float, nullable=True)
    readability_score = Column(Float, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<PaperChunk(paper_id={self.paper_id}, chunk_index={self.chunk_index})>"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert chunk to dictionary."""
        return {
            "id": self.id,
            "paper_id": self.paper_id,
            "arxiv_id": self.arxiv_id,
            "content": self.content,
            "chunk_index": self.chunk_index,
            "chunk_type": self.chunk_type,
            "start_char": self.start_char,
            "end_char": self.end_char,
            "page_number": self.page_number,
            "word_count": self.word_count,
            "token_count": self.token_count,
            "embedding_id": self.embedding_id,
            "embedding_vector": self.embedding_vector,
            "is_embedded": self.is_embedded,
            "relevance_score": self.relevance_score,
            "readability_score": self.readability_score,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat()
        }
