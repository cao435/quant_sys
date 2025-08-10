"""
arXiv API crawler for downloading portfolio management papers.
"""
import asyncio
import aiohttp
import xml.etree.ElementTree as ET
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
import logging
from pathlib import Path
import hashlib
import re

from ..core.config import settings
from ..models.paper import Paper
from ..core.database import AsyncSessionLocal

logger = logging.getLogger(__name__)

class ArxivCrawler:
    """arXiv API crawler for portfolio management papers."""
    
    def __init__(self):
        self.base_url = settings.ARXIV_BASE_URL
        self.categories = settings.ARXIV_CATEGORIES
        self.max_papers = settings.MAX_PAPERS_PER_REQUEST
        self.download_dir = Path(settings.PAPERS_DOWNLOAD_DIR)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        
        # Rate limiting
        self._last_request_time = 0
        self._min_request_interval = 3.0  # arXiv rate limit: 1 request per 3 seconds
    
    async def _wait_for_rate_limit(self):
        """Ensure we don't exceed arXiv rate limits."""
        current_time = asyncio.get_event_loop().time()
        time_since_last = current_time - self._last_request_time
        
        if time_since_last < self._min_request_interval:
            wait_time = self._min_request_interval - time_since_last
            logger.info(f"Rate limiting: waiting {wait_time:.2f} seconds")
            await asyncio.sleep(wait_time)
        
        self._last_request_time = asyncio.get_event_loop().time()
    
    def _build_query_url(
        self, 
        category: str, 
        start: int = 0, 
        max_results: int = None,
        sort_by: str = "submittedDate",
        sort_order: str = "descending"
    ) -> str:
        """Build arXiv API query URL."""
        if max_results is None:
            max_results = self.max_papers
        
        # Build search query for category
        search_query = f"cat:{category}"
        
        # Construct URL
        url = (
            f"{self.base_url}?"
            f"search_query={search_query}&"
            f"start={start}&"
            f"max_results={max_results}&"
            f"sortBy={sort_by}&"
            f"sortOrder={sort_order}"
        )
        
        return url
    
    def _parse_paper_xml(self, entry: ET.Element) -> Dict[str, Any]:
        """Parse paper information from XML entry."""
        # Namespace mapping
        ns = {
            'atom': 'http://www.w3.org/2005/Atom',
            'arxiv': 'http://arxiv.org/schemas/atom'
        }
        
        # Extract basic information
        paper_data = {}
        
        # ID and URLs
        id_element = entry.find('atom:id', ns)
        if id_element is not None:
            arxiv_url = id_element.text
            # Extract arXiv ID from URL
            arxiv_id = arxiv_url.split('/')[-1]
            # Handle version numbers (e.g., 2301.12345v2 -> 2301.12345)
            arxiv_id = re.sub(r'v\d+$', '', arxiv_id)
            
            paper_data['arxiv_id'] = arxiv_id
            paper_data['arxiv_url'] = arxiv_url
            paper_data['pdf_url'] = arxiv_url.replace('/abs/', '/pdf/') + '.pdf'
        
        # Title
        title_element = entry.find('atom:title', ns)
        if title_element is not None:
            # Clean up title (remove extra whitespace and newlines)
            title = re.sub(r'\s+', ' ', title_element.text.strip())
            paper_data['title'] = title
        
        # Abstract
        summary_element = entry.find('atom:summary', ns)
        if summary_element is not None:
            # Clean up abstract
            abstract = re.sub(r'\s+', ' ', summary_element.text.strip())
            paper_data['abstract'] = abstract
        
        # Authors
        authors = []
        for author in entry.findall('atom:author', ns):
            name_element = author.find('atom:name', ns)
            if name_element is not None:
                authors.append(name_element.text.strip())
        paper_data['authors'] = authors
        
        # Categories
        categories = []
        primary_category = None
        
        # Primary category
        primary_cat = entry.find('arxiv:primary_category', ns)
        if primary_cat is not None:
            primary_category = primary_cat.get('term')
            categories.append(primary_category)
        
        # Additional categories
        for category in entry.findall('atom:category', ns):
            term = category.get('term')
            if term and term not in categories:
                categories.append(term)
        
        paper_data['primary_category'] = primary_category
        paper_data['categories'] = categories
        
        # Dates
        from datetime import timezone
        published_element = entry.find('atom:published', ns)
        if published_element is not None:
            try:
                published_date = datetime.fromisoformat(
                    published_element.text.replace('Z', '+00:00')
                )
                # Ensure timezone is UTC for consistent comparison
                if published_date.tzinfo is None:
                    published_date = published_date.replace(tzinfo=timezone.utc)
                paper_data['published_date'] = published_date
            except ValueError:
                logger.warning(f"Could not parse published date: {published_element.text}")
        
        updated_element = entry.find('atom:updated', ns)
        if updated_element is not None:
            try:
                updated_date = datetime.fromisoformat(
                    updated_element.text.replace('Z', '+00:00')
                )
                # Ensure timezone is UTC for consistent comparison
                if updated_date.tzinfo is None:
                    updated_date = updated_date.replace(tzinfo=timezone.utc)
                paper_data['updated_date'] = updated_date
            except ValueError:
                logger.warning(f"Could not parse updated date: {updated_element.text}")
        
        # Additional metadata
        metadata = {}
        
        # DOI
        for link in entry.findall('atom:link', ns):
            if link.get('title') == 'doi':
                metadata['doi'] = link.get('href')
        
        # Comment
        comment_element = entry.find('arxiv:comment', ns)
        if comment_element is not None:
            metadata['comment'] = comment_element.text.strip()
        
        # Journal reference
        journal_element = entry.find('arxiv:journal_ref', ns)
        if journal_element is not None:
            metadata['journal_ref'] = journal_element.text.strip()
        
        paper_data['metadata'] = metadata
        
        return paper_data
    
    async def _fetch_papers_from_api(
        self, 
        category: str, 
        start: int = 0, 
        max_results: int = None
    ) -> List[Dict[str, Any]]:
        """Fetch papers from arXiv API."""
        url = self._build_query_url(category, start, max_results)
        
        await self._wait_for_rate_limit()
        
        try:
            async with aiohttp.ClientSession() as session:
                logger.info(f"Fetching papers from: {url}")
                async with session.get(url) as response:
                    if response.status != 200:
                        logger.error(f"arXiv API request failed: {response.status}")
                        return []
                    
                    content = await response.text()
                    
            # Parse XML response
            root = ET.fromstring(content)
            
            # Namespace
            ns = {'atom': 'http://www.w3.org/2005/Atom'}
            
            # Extract papers
            papers = []
            for entry in root.findall('atom:entry', ns):
                try:
                    paper_data = self._parse_paper_xml(entry)
                    papers.append(paper_data)
                except Exception as e:
                    logger.error(f"Error parsing paper XML: {e}")
                    continue
            
            logger.info(f"Successfully fetched {len(papers)} papers for category {category}")
            return papers
            
        except Exception as e:
            logger.error(f"Error fetching papers from arXiv: {e}")
            return []
    
    async def get_latest_papers(
        self, 
        days_back: int = 1, 
        max_papers_per_category: int = None
    ) -> List[Dict[str, Any]]:
        """Get latest papers from the last N days."""
        if max_papers_per_category is None:
            max_papers_per_category = self.max_papers
        
        all_papers = []
        # Create timezone-aware cutoff date for comparison
        from datetime import timezone
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
        
        for category in self.categories:
            logger.info(f"Fetching latest papers for category: {category}")
            
            papers = await self._fetch_papers_from_api(
                category, 
                start=0, 
                max_results=max_papers_per_category
            )
            
            # Filter papers by date
            recent_papers = []
            for paper in papers:
                published_date = paper.get('published_date')
                if published_date:
                    if published_date >= cutoff_date:
                        recent_papers.append(paper)
                else:
                    logger.warning(f"No published_date for paper: {paper.get('arxiv_id', 'unknown')}")
            
            all_papers.extend(recent_papers)
            logger.info(f"Found {len(recent_papers)} recent papers in {category}")
        
        # Remove duplicates based on arXiv ID
        unique_papers = {}
        for paper in all_papers:
            arxiv_id = paper.get('arxiv_id')
            if arxiv_id and arxiv_id not in unique_papers:
                unique_papers[arxiv_id] = paper
        
        result_papers = list(unique_papers.values())
        logger.info(f"Total unique papers found: {len(result_papers)}")
        
        return result_papers
    
    async def download_pdf(self, paper_data: Dict[str, Any]) -> Optional[str]:
        """Download PDF file for a paper."""
        arxiv_id = paper_data.get('arxiv_id')
        pdf_url = paper_data.get('pdf_url')
        
        if not arxiv_id or not pdf_url:
            logger.error("Missing arXiv ID or PDF URL")
            return None
        
        # Create filename
        filename = f"{arxiv_id}.pdf"
        filepath = self.download_dir / filename
        
        # Skip if file already exists
        if filepath.exists():
            logger.info(f"PDF already exists: {filepath}")
            return str(filepath)
        
        try:
            await self._wait_for_rate_limit()
            
            async with aiohttp.ClientSession() as session:
                logger.info(f"Downloading PDF: {pdf_url}")
                async with session.get(pdf_url) as response:
                    if response.status != 200:
                        logger.error(f"PDF download failed: {response.status}")
                        return None
                    
                    content = await response.read()
                    
                    # Write to file
                    with open(filepath, 'wb') as f:
                        f.write(content)
                    
                    logger.info(f"PDF downloaded successfully: {filepath}")
                    return str(filepath)
                    
        except Exception as e:
            logger.error(f"Error downloading PDF {arxiv_id}: {e}")
            return None
    
    async def save_papers_to_db(self, papers_data: List[Dict[str, Any]]) -> List[Paper]:
        """Save papers to database."""
        saved_papers = []
        
        async with AsyncSessionLocal() as session:
            for paper_data in papers_data:
                try:
                    arxiv_id = paper_data.get('arxiv_id')
                    if not arxiv_id:
                        logger.warning("Paper missing arXiv ID, skipping")
                        continue
                    
                    # Check if paper already exists
                    from sqlalchemy import select
                    existing_query = select(Paper).where(Paper.arxiv_id == arxiv_id)
                    existing_result = await session.execute(existing_query)
                    existing_paper = existing_result.scalar_one_or_none()
                    
                    if existing_paper:
                        logger.info(f"Paper {arxiv_id} already exists in database")
                        continue
                    
                    # Create new paper
                    paper = Paper(
                        arxiv_id=arxiv_id,
                        arxiv_url=paper_data.get('arxiv_url'),
                        pdf_url=paper_data.get('pdf_url'),
                        title=paper_data.get('title'),
                        abstract=paper_data.get('abstract'),
                        authors=paper_data.get('authors'),
                        categories=paper_data.get('categories'),
                        primary_category=paper_data.get('primary_category'),
                        published_date=paper_data.get('published_date'),
                        updated_date=paper_data.get('updated_date'),
                        paper_metadata=paper_data.get('metadata'),
                        submitted_date=paper_data.get('published_date')  # Use published as submitted
                    )
                    
                    session.add(paper)
                    saved_papers.append(paper)
                    
                except Exception as e:
                    logger.error(f"Error saving paper to database: {e}")
                    continue
            
            # Commit all papers
            await session.commit()
            logger.info(f"Saved {len(saved_papers)} papers to database")
        
        return saved_papers
    
    async def crawl_latest_papers(self, download_pdfs: bool = True, days_back: int = 1) -> Dict[str, Any]:
        """Crawl latest papers and optionally download PDFs."""
        start_time = datetime.now()
        
        try:
            # Get latest papers
            papers_data = await self.get_latest_papers(days_back=days_back)
            
            if not papers_data:
                return {
                    'success': True,
                    'papers_found': 0,
                    'papers_saved': 0,
                    'pdfs_downloaded': 0,
                    'duration': (datetime.now() - start_time).total_seconds()
                }
            
            # Save to database
            saved_papers = await self.save_papers_to_db(papers_data)
            
            # Download PDFs if requested
            pdfs_downloaded = 0
            if download_pdfs:
                for paper_data in papers_data:
                    pdf_path = await self.download_pdf(paper_data)
                    if pdf_path:
                        pdfs_downloaded += 1
                        
                        # Update paper with PDF path
                        async with AsyncSessionLocal() as session:
                            paper = await session.get(Paper, paper_data['arxiv_id'])
                            if paper:
                                paper.pdf_path = pdf_path
                                paper.pdf_size = Path(pdf_path).stat().st_size
                                paper.is_downloaded = True
                                await session.commit()
            
            return {
                'success': True,
                'papers_found': len(papers_data),
                'papers_saved': len(saved_papers),
                'pdfs_downloaded': pdfs_downloaded,
                'duration': (datetime.now() - start_time).total_seconds(),
                'categories': self.categories
            }
            
        except Exception as e:
            logger.error(f"Error in crawl_latest_papers: {e}")
            return {
                'success': False,
                'error': str(e),
                'duration': (datetime.now() - start_time).total_seconds()
            }
