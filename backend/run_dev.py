#!/usr/bin/env python3
"""
Development server runner.
"""
import sys
import os
import asyncio
from pathlib import Path

# Add app directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

from app.core.config import settings
from app.core.database import init_db

async def init_development_environment():
    """Initialize development environment."""
    print("🚀 Initializing Quant Research Assistant Development Environment")
    
    # Create necessary directories
    directories = [
        settings.PAPERS_DOWNLOAD_DIR,
        settings.UPLOAD_DIR,
        settings.PROCESSED_DIR,
        settings.TEMP_DIR,
        settings.CHROMA_PERSIST_DIRECTORY,
        "data/logs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✅ Created directory: {directory}")
    
    # Initialize database
    try:
        await init_db()
        print("✅ Database initialized successfully")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return False
    
    print("\n🎉 Development environment ready!")
    print(f"📊 API will be available at: http://localhost:8000")
    print(f"📚 API docs will be available at: http://localhost:8000/docs")
    print(f"🔧 Settings loaded from: {settings.__dict__}")
    
    return True

if __name__ == "__main__":
    import uvicorn
    
    # Initialize environment
    success = asyncio.run(init_development_environment())
    
    if not success:
        print("❌ Failed to initialize development environment")
        sys.exit(1)
    
    print("\n🚀 Starting development server...")
    
    # Start development server
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
