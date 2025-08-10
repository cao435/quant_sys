#!/usr/bin/env python3
"""
Force import of all local PDF files - ignore existing records.
"""
import asyncio
import sys
from pathlib import Path
import re
import logging

# Add backend to path
sys.path.append('backend')

from backend.app.core.database import AsyncSessionLocal
from backend.app.models.paper import Paper

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ForcePDFImporter:
    """Force import of all PDF files - ignore existing records."""
    
    def __init__(self):
        self.papers_dir = Path('data/papers')
    
    def extract_arxiv_id_from_filename(self, filename: str) -> str:
        """Extract arXiv ID from filename like '2507.08394.pdf'."""
        match = re.match(r'(\d{4}\.\d{5})\.pdf$', filename)
        if match:
            return match.group(1)
        return filename.replace('.pdf', '')
    
    async def force_import(self) -> dict:
        """Force import - create paper records for all PDFs."""
        start_time = asyncio.get_event_loop().time()
        
        if not self.papers_dir.exists():
            raise FileNotFoundError(f"Papers directory not found: {self.papers_dir}")
        
        # Get all PDF files
        pdf_files = list(self.papers_dir.glob('*.pdf'))
        logger.info(f"Found {len(pdf_files)} PDF files")
        
        if not pdf_files:
            return {'imported': 0, 'errors': 0}
        
        imported = 0
        errors = 0
        
        async with AsyncSessionLocal() as session:
            for pdf_file in pdf_files:
                try:
                    arxiv_id = self.extract_arxiv_id_from_filename(pdf_file.name)
                    
                    # Create minimal paper record
                    paper = Paper(
                        arxiv_id=arxiv_id,
                        title=f"Paper {arxiv_id}",
                        abstract="",
                        authors=[],
                        categories=['q-fin.PM'],
                        primary_category='q-fin.PM',
                        pdf_url=f'file://{pdf_file.absolute()}',
                        arxiv_url=f'https://arxiv.org/abs/{arxiv_id}',
                        pdf_path=str(pdf_file),
                        is_downloaded=True,
                        is_processed=False,  # To be processed later
                        is_embedded=False
                    )
                    
                    session.add(paper)
                    imported += 1
                    
                    if imported % 10 == 0:
                        await session.commit()
                        logger.info(f"Imported {imported} papers...")
                
                except Exception as e:
                    logger.error(f"Error importing {pdf_file.name}: {e}")
                    errors += 1
                    continue
            
            await session.commit()
        
        duration = asyncio.get_event_loop().time() - start_time
        
        return {
            'imported': imported,
            'total_files': len(pdf_files),
            'errors': errors,
            'duration': duration
        }

async def main():
    """Main function."""
    print("🚀 Force PDF import starting...")
    
    try:
        importer = ForcePDFImporter()
        result = await importer.force_import()
        
        print(f"\n✅ Import completed:")
        print(f"  📄 Total files: {result['total_files']}")
        print(f"  ✅ Imported: {result['imported']}")
        print(f"  ❌ Errors: {result['errors']}")
        print(f"  ⏱️  Duration: {result['duration']:.2f}s")
        
        if result['imported'] > 0:
            print(f"\n🎉 {result['imported']} papers imported!")
            print("📝 Next: Use /api/v1/pipeline/process/unprocessed to process them")
        
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
