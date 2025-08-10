#!/usr/bin/env python3
"""
Test backend database connection with updated configuration.
"""
import asyncio
import sys
from pathlib import Path

# Add backend to path
sys.path.append('backend')

from backend.app.core.database import AsyncSessionLocal
from backend.app.models.paper import Paper

async def test_database_connection():
    """Test database connection and count papers."""
    print("🔍 Testing backend database connection...")
    
    try:
        async with AsyncSessionLocal() as session:
            # Count papers
            from sqlalchemy import text
            result = await session.execute(text("SELECT COUNT(*) FROM papers"))
            total = result.scalar()
            print(f"✅ Database connected successfully!")
            print(f"📄 Total papers in database: {total}")
            
            # Get sample papers
            result = await session.execute(
                text("SELECT id, arxiv_id, is_processed, is_embedded FROM papers LIMIT 5")
            )
            papers = result.fetchall()
            print("📝 Sample papers:")
            for p in papers:
                print(f"  ID: {p[0]}, arXiv: {p[1]}, Processed: {p[2]}, Embedded: {p[3]}")
            
            return total
            
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return None

async def main():
    """Main function."""
    print("🚀 Testing Backend Database Connection")
    print("=" * 50)
    
    total = await test_database_connection()
    
    if total is not None:
        print(f"\n🎉 Success! Database contains {total} papers.")
        if total == 49:
            print("✅ This matches the expected count from the root database.")
        else:
            print(f"⚠️  Expected 49 papers, but found {total}.")
    else:
        print("\n❌ Database connection test failed.")

if __name__ == "__main__":
    asyncio.run(main())
