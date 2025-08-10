#!/usr/bin/env python3
"""
Import local PDF files from data/papers directory into the database.
"""
import asyncio
import sys
from pathlib import Path
from typing import List, Dict, Any
import re
import logging

# Add backend to path
sys.path.append('backend')

from backend.app.core.database import AsyncSessionLocal
from backend.app.models.paper import Paper
from backend.app.services.pdf_processor import PDFProcessor
from sqlalchemy import select

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LocalPDFImporter:
    """Import local PDF files into the database."""
    
    def __init__(self):
        self.papers_dir = Path('data/papers')
        self.pdf_processor = PDFProcessor()
    
    def extract_arxiv_id_from_filename(self, filename: str) -> str:
        """Extract arXiv ID from filename like '2507.08394.pdf'."""
        # Pattern for arXiv IDs: YYMM.NNNNN
        match = re.match(r'(\d{4}\.\d{5})\.pdf$', filename)
        if match:
            return match.group(1)
        return filename.replace('.pdf', '')  # fallback
    
    async def get_existing_arxiv_ids(self) -> set:
        """Get set of existing arXiv IDs in database."""
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(Paper.arxiv_id))
            return {row[0] for row in result.fetchall()}
    
    async def create_paper_record(self, pdf_path: Path, arxiv_id: str) -> Paper:
        """Create a paper record from PDF file."""
        try:
            # Process PDF to extract metadata
            pdf_result = self.pdf_processor.process_pdf(
                str(pdf_path), 
                arxiv_id=arxiv_id
            )
            
            if not pdf_result['success']:
                raise Exception(f"PDF processing failed: {pdf_result.get('error', 'Unknown error')}")
            
            # Extract info from PDF processing result
            text_metadata = pdf_result.get('text_metadata', {})
            sections = pdf_result.get('sections', {})
            
            # Create paper record
            paper = Paper(
                arxiv_id=arxiv_id,
                title=text_metadata.get('title', f'Paper {arxiv_id}'),
                abstract=sections.get('abstract', text_metadata.get('abstract', '')),
                authors=text_metadata.get('authors', []),
                categories=['q-fin.PM'],  # Default category for financial papers
                primary_category='q-fin.PM',
                pdf_url=f'file://{pdf_path.absolute()}',
                arxiv_url=f'https://arxiv.org/abs/{arxiv_id}',
                full_text=pdf_result.get('cleaned_text', ''),
                word_count=pdf_result.get('word_count', 0),
                page_count=pdf_result.get('page_count', 0),
                pdf_path=str(pdf_path),
                file_hash=pdf_result.get('file_hash'),
                is_downloaded=True,
                is_processed=False,  # Will be processed later
                is_embedded=False,
                processing_error=None
            )
            
            return paper
            
        except Exception as e:
            logger.error(f"Error creating paper record for {pdf_path}: {e}")
            # Create minimal record even if processing fails
            paper = Paper(
                arxiv_id=arxiv_id,
                title=f'Paper {arxiv_id}',
                categories=['q-fin.PM'],
                primary_category='q-fin.PM',
                pdf_url=f'file://{pdf_path.absolute()}',
                arxiv_url=f'https://arxiv.org/abs/{arxiv_id}',
                pdf_path=str(pdf_path),
                is_downloaded=True,
                is_processed=False,
                is_embedded=False,
                processing_error=str(e)
            )
            return paper
    
    async def import_pdfs(self) -> Dict[str, Any]:
        """Import all PDF files from papers directory."""
        start_time = asyncio.get_event_loop().time()
        
        if not self.papers_dir.exists():
            raise FileNotFoundError(f"Papers directory not found: {self.papers_dir}")
        
        # Get all PDF files
        pdf_files = list(self.papers_dir.glob('*.pdf'))
        logger.info(f"Found {len(pdf_files)} PDF files in {self.papers_dir}")
        
        if not pdf_files:
            return {
                'success': True,
                'message': 'No PDF files found',
                'imported': 0,
                'skipped': 0,
                'errors': 0
            }
        
        # Get existing arXiv IDs to avoid duplicates
        existing_ids = await self.get_existing_arxiv_ids()
        logger.info(f"Found {len(existing_ids)} existing papers in database")
        
        imported = 0
        skipped = 0
        errors = 0
        
        async with AsyncSessionLocal() as session:
            for pdf_file in pdf_files:
                try:
                    arxiv_id = self.extract_arxiv_id_from_filename(pdf_file.name)
                    
                    # Skip if already exists
                    if arxiv_id in existing_ids:
                        logger.info(f"Skipping {arxiv_id} - already exists")
                        skipped += 1
                        continue
                    
                    logger.info(f"Importing {pdf_file.name} as {arxiv_id}")
                    
                    # Create paper record
                    paper = await self.create_paper_record(pdf_file, arxiv_id)
                    
                    # Add to session
                    session.add(paper)
                    imported += 1
                    
                    # Commit every 10 papers to avoid memory issues
                    if imported % 10 == 0:
                        await session.commit()
                        logger.info(f"Committed {imported} papers...")
                    
                except Exception as e:
                    logger.error(f"Error importing {pdf_file.name}: {e}")
                    errors += 1
                    continue
            
            # Final commit
            await session.commit()
        
        duration = asyncio.get_event_loop().time() - start_time
        
        result = {
            'success': True,
            'imported': imported,
            'skipped': skipped,
            'errors': errors,
            'total_files': len(pdf_files),
            'duration': duration
        }
        
        logger.info(f"Import completed: {result}")
        return result

async def main():
    """Main function to import PDFs."""
    print("🚀 Starting PDF import...")
    
    try:
        importer = LocalPDFImporter()
        result = await importer.import_pdfs()
        
        print("\n✅ Import Results:")
        print(f"  📄 Total PDF files: {result['total_files']}")
        print(f"  ✅ Imported: {result['imported']}")
        print(f"  ⏭️  Skipped: {result['skipped']}")
        print(f"  ❌ Errors: {result['errors']}")
        print(f"  ⏱️  Duration: {result['duration']:.2f}s")
        
        if result['imported'] > 0:
            print(f"\n🎉 Successfully imported {result['imported']} papers!")
            print("📝 Next step: Process papers through pipeline")
        
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
