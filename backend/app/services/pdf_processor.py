"""
PDF processing service for extracting text from arXiv papers.
"""
import fitz  # PyMuPDF
import pdfplumber
import re
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import logging
from datetime import datetime
import hashlib

from ..core.config import settings
from ..models.paper import Paper
from ..utils.text_processing import clean_text, extract_sections

logger = logging.getLogger(__name__)

class PDFProcessor:
    """Service for processing PDF files and extracting text content."""
    
    def __init__(self):
        self.temp_dir = Path(settings.TEMP_DIR)
        self.processed_dir = Path(settings.PROCESSED_DIR)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.processed_dir.mkdir(parents=True, exist_ok=True)
    
    def extract_text_pymupdf(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract text from PDF using PyMuPDF (fitz).
        Fast and good for most academic papers.
        """
        try:
            doc = fitz.open(pdf_path)
            text_content = []
            page_info = []
            
            total_pages = len(doc)
            
            for page_num in range(total_pages):
                page = doc[page_num]
                
                # Extract text
                text = page.get_text()
                
                # Extract page metadata
                page_info.append({
                    'page_number': page_num + 1,
                    'char_count': len(text),
                    'word_count': len(text.split()),
                    'bbox': page.rect  # Bounding box
                })
                
                text_content.append(text)
            
            doc.close()
            
            # Combine all text
            full_text = '\n\n'.join(text_content)
            
            return {
                'text': full_text,
                'pages': text_content,
                'page_info': page_info,
                'total_pages': total_pages,
                'extraction_method': 'pymupdf',
                'char_count': len(full_text),
                'word_count': len(full_text.split())
            }
            
        except Exception as e:
            logger.error(f"Error extracting text with PyMuPDF: {e}")
            return None
    
    def extract_text_pdfplumber(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract text from PDF using pdfplumber.
        Better for complex layouts and tables.
        """
        try:
            text_content = []
            page_info = []
            tables_info = []
            
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    # Extract text
                    text = page.extract_text()
                    if text:
                        text_content.append(text)
                    
                    # Extract tables
                    tables = page.extract_tables()
                    if tables:
                        for table_idx, table in enumerate(tables):
                            tables_info.append({
                                'page': page_num + 1,
                                'table_index': table_idx,
                                'rows': len(table),
                                'cols': len(table[0]) if table else 0,
                                'data': table
                            })
                    
                    # Page metadata
                    page_info.append({
                        'page_number': page_num + 1,
                        'char_count': len(text) if text else 0,
                        'word_count': len(text.split()) if text else 0,
                        'has_tables': len(tables) > 0,
                        'table_count': len(tables)
                    })
            
            # Combine all text
            full_text = '\n\n'.join(text_content)
            
            return {
                'text': full_text,
                'pages': text_content,
                'page_info': page_info,
                'tables': tables_info,
                'total_pages': len(text_content),
                'extraction_method': 'pdfplumber',
                'char_count': len(full_text),
                'word_count': len(full_text.split())
            }
            
        except Exception as e:
            logger.error(f"Error extracting text with pdfplumber: {e}")
            return None
    
    def extract_text_hybrid(self, pdf_path: str) -> Dict[str, Any]:
        """
        Hybrid approach: try PyMuPDF first, fallback to pdfplumber if needed.
        """
        # Try PyMuPDF first (faster)
        result = self.extract_text_pymupdf(pdf_path)
        
        if result and result.get('char_count', 0) > 100:
            # Good extraction with PyMuPDF
            return result
        
        logger.info(f"PyMuPDF extraction insufficient, trying pdfplumber for {pdf_path}")
        
        # Fallback to pdfplumber
        result = self.extract_text_pdfplumber(pdf_path)
        
        if result:
            return result
        
        logger.error(f"Both extraction methods failed for {pdf_path}")
        return None
    
    def detect_document_structure(self, text: str) -> Dict[str, Any]:
        """
        Detect document structure (abstract, introduction, sections, etc.).
        """
        try:
            structure = {
                'has_abstract': False,
                'has_introduction': False,
                'has_conclusion': False,
                'has_references': False,
                'sections': [],
                'estimated_sections': 0
            }
            
            text_lower = text.lower()
            
            # Check for common sections
            if re.search(r'\babstract\b', text_lower):
                structure['has_abstract'] = True
            
            if re.search(r'\bintroduction\b', text_lower):
                structure['has_introduction'] = True
            
            if re.search(r'\b(conclusion|conclusions)\b', text_lower):
                structure['has_conclusion'] = True
            
            if re.search(r'\b(references|bibliography)\b', text_lower):
                structure['has_references'] = True
            
            # Find section headers (numbered sections)
            section_pattern = r'(?:^|\n)\s*(\d+(?:\.\d+)*)\s+([A-Z][^\n]{5,50})\s*(?:\n|$)'
            sections = re.findall(section_pattern, text, re.MULTILINE)
            
            structure['sections'] = [
                {'number': num, 'title': title.strip()}
                for num, title in sections
            ]
            structure['estimated_sections'] = len(sections)
            
            return structure
            
        except Exception as e:
            logger.error(f"Error detecting document structure: {e}")
            return {}
    
    def extract_metadata_from_text(self, text: str) -> Dict[str, Any]:
        """
        Extract additional metadata from the text content.
        """
        try:
            metadata = {}
            
            # Extract DOI
            doi_pattern = r'(?:DOI|doi)[:.\s]*(?:https?://(?:dx\.)?doi\.org/)?(10\.\d+/[^\s]+)'
            doi_match = re.search(doi_pattern, text, re.IGNORECASE)
            if doi_match:
                metadata['doi'] = doi_match.group(1)
            
            # Extract arXiv ID from text
            arxiv_pattern = r'arXiv:(\d{4}\.\d{4,5}(?:v\d+)?)'
            arxiv_match = re.search(arxiv_pattern, text)
            if arxiv_match:
                metadata['arxiv_id_in_text'] = arxiv_match.group(1)
            
            # Extract keywords
            keywords_pattern = r'(?:Keywords?|Key words?)[:.\s]*(.*?)(?:\n\n|\n[A-Z]|$)'
            keywords_match = re.search(keywords_pattern, text, re.IGNORECASE | re.DOTALL)
            if keywords_match:
                keywords_text = keywords_match.group(1).strip()
                # Split by common separators
                keywords = [k.strip() for k in re.split(r'[,;·•]', keywords_text) if k.strip()]
                metadata['keywords'] = keywords[:10]  # Limit to 10 keywords
            
            # Extract email addresses
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, text)
            if emails:
                metadata['emails'] = list(set(emails))  # Remove duplicates
            
            # Extract URLs
            url_pattern = r'https?://[^\s<>"{}|\\^`[\]]+[^\s<>"{}|\\^`[\].,;:]'
            urls = re.findall(url_pattern, text)
            if urls:
                metadata['urls'] = list(set(urls))[:5]  # Limit to 5 URLs
            
            # Estimate reading time (average 200 words per minute)
            word_count = len(text.split())
            metadata['estimated_reading_time_minutes'] = round(word_count / 200)
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting metadata from text: {e}")
            return {}
    
    def validate_extraction(self, extraction_result: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        Validate the text extraction result.
        """
        issues = []
        
        if not extraction_result:
            return False, ["Extraction result is None"]
        
        text = extraction_result.get('text', '')
        
        # Check minimum length
        if len(text) < 500:
            issues.append("Text too short (< 500 characters)")
        
        # Check for mostly gibberish (high ratio of non-alphanumeric characters)
        alphanumeric_ratio = sum(c.isalnum() or c.isspace() for c in text) / len(text)
        if alphanumeric_ratio < 0.7:
            issues.append("High ratio of non-alphanumeric characters")
        
        # Check for repeated characters (OCR errors)
        repeated_chars = re.findall(r'(.)\1{10,}', text)
        if repeated_chars:
            issues.append("Repeated character sequences detected")
        
        # Check word count
        word_count = extraction_result.get('word_count', 0)
        if word_count < 100:
            issues.append("Too few words extracted")
        
        # Check for common academic paper elements
        text_lower = text.lower()
        has_abstract = 'abstract' in text_lower
        has_intro = 'introduction' in text_lower
        has_refs = any(word in text_lower for word in ['references', 'bibliography'])
        
        academic_score = sum([has_abstract, has_intro, has_refs])
        if academic_score == 0:
            issues.append("No common academic paper sections found")
        
        return len(issues) == 0, issues
    
    def process_pdf(
        self, 
        pdf_path: str, 
        paper_id: Optional[int] = None,
        arxiv_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Main method to process a PDF file.
        """
        start_time = datetime.now()
        
        try:
            pdf_path = Path(pdf_path)
            
            if not pdf_path.exists():
                raise FileNotFoundError(f"PDF file not found: {pdf_path}")
            
            logger.info(f"Processing PDF: {pdf_path}")
            
            # Extract text
            extraction_result = self.extract_text_hybrid(str(pdf_path))
            
            if not extraction_result:
                raise Exception("Text extraction failed")
            
            # Validate extraction
            is_valid, issues = self.validate_extraction(extraction_result)
            
            if not is_valid:
                logger.warning(f"Extraction quality issues: {issues}")
            
            # Clean text
            cleaned_text = clean_text(extraction_result['text'])
            
            # Detect structure
            structure = self.detect_document_structure(cleaned_text)
            
            # Extract additional metadata
            text_metadata = self.extract_metadata_from_text(cleaned_text)
            
            # Extract sections
            sections = extract_sections(cleaned_text)
            
            # Calculate file hash for deduplication
            file_hash = hashlib.md5(pdf_path.read_bytes()).hexdigest()
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            result = {
                'success': True,
                'paper_id': paper_id,
                'arxiv_id': arxiv_id,
                'file_path': str(pdf_path),
                'file_size': pdf_path.stat().st_size,
                'file_hash': file_hash,
                'raw_text': extraction_result['text'],
                'cleaned_text': cleaned_text,
                'text_content': cleaned_text,  # For compatibility
                'char_count': len(cleaned_text),
                'word_count': len(cleaned_text.split()),
                'extraction_metadata': {
                    'method': extraction_result.get('extraction_method'),
                    'total_pages': extraction_result.get('total_pages'),
                    'char_count': len(cleaned_text),
                    'word_count': len(cleaned_text.split()),
                    'page_info': extraction_result.get('page_info'),
                    'tables': extraction_result.get('tables', [])
                },
                'document_structure': structure,
                'text_metadata': text_metadata,
                'sections': sections,
                'quality_assessment': {
                    'is_valid': is_valid,
                    'issues': issues,
                    'academic_score': sum([
                        structure.get('has_abstract', False),
                        structure.get('has_introduction', False),
                        structure.get('has_conclusion', False),
                        structure.get('has_references', False)
                    ])
                },
                'processing_time': processing_time,
                'processed_at': datetime.now().isoformat()
            }
            
            logger.info(f"PDF processed successfully: {pdf_path} ({processing_time:.2f}s)")
            return result
            
        except Exception as e:
            logger.error(f"Error processing PDF {pdf_path}: {e}")
            return {
                'success': False,
                'error': str(e),
                'paper_id': paper_id,
                'arxiv_id': arxiv_id,
                'file_path': str(pdf_path) if 'pdf_path' in locals() else None,
                'processing_time': (datetime.now() - start_time).total_seconds(),
                'processed_at': datetime.now().isoformat()
            }
    
    def batch_process_pdfs(
        self, 
        pdf_paths: List[str], 
        max_workers: int = 4
    ) -> List[Dict[str, Any]]:
        """
        Process multiple PDFs in parallel.
        """
        import concurrent.futures
        
        results = []
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all tasks
            future_to_path = {
                executor.submit(self.process_pdf, pdf_path): pdf_path 
                for pdf_path in pdf_paths
            }
            
            # Collect results
            for future in concurrent.futures.as_completed(future_to_path):
                pdf_path = future_to_path[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    logger.error(f"Error processing {pdf_path}: {e}")
                    results.append({
                        'success': False,
                        'error': str(e),
                        'file_path': pdf_path
                    })
        
        return results
