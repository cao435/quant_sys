#!/usr/bin/env python3
"""
Test setup and basic functionality.
"""
import sys
import os
import asyncio
from pathlib import Path

# Add app directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

async def test_imports():
    """Test that all modules can be imported."""
    print("🧪 Testing imports...")
    
    try:
        from app.core.config import settings
        print("✅ Core config imported")
        
        from app.core.database import init_db, AsyncSessionLocal
        print("✅ Database modules imported")
        
        from app.models.paper import Paper, PaperChunk
        print("✅ Paper models imported")
        
        from app.models.chat import ChatSession, ChatMessage
        print("✅ Chat models imported")
        
        from app.models.evaluation import EvaluationRun, EvaluationResult
        print("✅ Evaluation models imported")
        
        from app.services.arxiv_crawler import ArxivCrawler
        print("✅ ArXiv crawler imported")
        
        from app.services.pdf_processor import PDFProcessor
        print("✅ PDF processor imported")
        
        from app.utils.text_processing import clean_text, extract_sections
        print("✅ Text processing utilities imported")
        
        from app.services.text_chunker import TextChunker
        print("✅ Text chunker imported")
        
        from app.services.embedding_service import EmbeddingService
        print("✅ Embedding service imported")
        
        from app.services.data_pipeline import DataPipeline
        print("✅ Data pipeline imported")
        
        return True
        
    except Exception as e:
        print(f"❌ Import failed: {e}")
        return False

async def test_configuration():
    """Test configuration settings."""
    print("\n🔧 Testing configuration...")
    
    try:
        from app.core.config import settings
        
        print(f"✅ Project name: {settings.PROJECT_NAME}")
        print(f"✅ API version: {settings.VERSION}")
        print(f"✅ Debug mode: {settings.DEBUG}")
        print(f"✅ Database URL: {settings.DATABASE_URL}")
        print(f"✅ Papers download dir: {settings.PAPERS_DOWNLOAD_DIR}")
        print(f"✅ ChromaDB dir: {settings.CHROMA_PERSIST_DIRECTORY}")
        
        # Check if required environment variables are set
        if not hasattr(settings, 'SILICON_FLOW_API_KEY') or not settings.SILICON_FLOW_API_KEY:
            print("⚠️  Warning: SILICON_FLOW_API_KEY not set")
        else:
            print("✅ Silicon Flow API key configured")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False

async def test_directory_creation():
    """Test directory creation."""
    print("\n📁 Testing directory creation...")
    
    try:
        from app.core.config import settings
        
        directories = [
            settings.PAPERS_DOWNLOAD_DIR,
            settings.UPLOAD_DIR,
            settings.PROCESSED_DIR,
            settings.TEMP_DIR,
            settings.CHROMA_PERSIST_DIRECTORY
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
            if Path(directory).exists():
                print(f"✅ Directory created/exists: {directory}")
            else:
                print(f"❌ Failed to create directory: {directory}")
                return False
        
        return True
        
    except Exception as e:
        print(f"❌ Directory creation failed: {e}")
        return False

async def test_database_connection():
    """Test database connection."""
    print("\n💾 Testing database connection...")
    
    try:
        from app.core.database import init_db, AsyncSessionLocal
        
        # Initialize database
        await init_db()
        print("✅ Database tables created")
        
        # Test session creation
        async with AsyncSessionLocal() as session:
            print("✅ Database session created successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

async def test_arxiv_crawler():
    """Test arXiv crawler initialization."""
    print("\n🔍 Testing arXiv crawler...")
    
    try:
        from app.services.arxiv_crawler import ArxivCrawler
        
        crawler = ArxivCrawler()
        print(f"✅ ArXiv crawler initialized")
        print(f"✅ Base URL: {crawler.base_url}")
        print(f"✅ Categories: {crawler.categories}")
        print(f"✅ Download directory: {crawler.download_dir}")
        
        return True
        
    except Exception as e:
        print(f"❌ ArXiv crawler test failed: {e}")
        return False

async def test_pdf_processor():
    """Test PDF processor initialization."""
    print("\n📄 Testing PDF processor...")
    
    try:
        from app.services.pdf_processor import PDFProcessor
        
        processor = PDFProcessor()
        print(f"✅ PDF processor initialized")
        print(f"✅ Temp directory: {processor.temp_dir}")
        print(f"✅ Processed directory: {processor.processed_dir}")
        
        return True
        
    except Exception as e:
        print(f"❌ PDF processor test failed: {e}")
        return False

async def test_text_processing():
    """Test text processing utilities."""
    print("\n📝 Testing text processing...")
    
    try:
        from app.utils.text_processing import clean_text, extract_sections
        
        # Test text cleaning
        sample_text = "This  is    a   test   text.\n\n\nWith multiple    spaces."
        cleaned = clean_text(sample_text)
        print(f"✅ Text cleaning works")
        
        # Test section extraction
        sample_paper = """
        1. Introduction
        This is the introduction.
        
        2. Background
        This is the background section.
        
        3. Methodology
        This is the methodology.
        """
        sections = extract_sections(sample_paper)
        print(f"✅ Section extraction works (found {len(sections)} sections)")
        
        return True
        
    except Exception as e:
        print(f"❌ Text processing test failed: {e}")
        return False

async def run_all_tests():
    """Run all tests."""
    print("🧪 Running Quant Research Assistant Setup Tests\n")
    print("=" * 60)
    
    tests = [
        ("Imports", test_imports),
        ("Configuration", test_configuration),
        ("Directory Creation", test_directory_creation),
        ("Database Connection", test_database_connection),
        ("ArXiv Crawler", test_arxiv_crawler),
        ("PDF Processor", test_pdf_processor),
        ("Text Processing", test_text_processing),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
        
        print("-" * 40)
    
    # Summary
    print("\n📊 Test Results Summary:")
    print("=" * 60)
    
    passed = 0
    failed = 0
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:20} {status}")
        
        if result:
            passed += 1
        else:
            failed += 1
    
    print("-" * 60)
    print(f"Total: {len(results)} tests")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    
    if failed == 0:
        print("\n🎉 All tests passed! Your setup is ready.")
        return True
    else:
        print(f"\n⚠️  {failed} tests failed. Please check the errors above.")
        return False

if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    
    if success:
        print("\n🚀 Ready to start the development server!")
        print("Run: python run_dev.py")
    else:
        print("\n❌ Please fix the issues before starting the server.")
        sys.exit(1)
