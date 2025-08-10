#!/usr/bin/env python3
"""
Check database status and content.
"""
import sqlite3
import os
from pathlib import Path

def check_database(db_path):
    """Check database content."""
    print(f"\n🔍 Checking database: {db_path}")
    
    if not os.path.exists(db_path):
        print(f"❌ Database file not found: {db_path}")
        return
    
    # Get file size
    file_size = os.path.getsize(db_path)
    print(f"📁 File size: {file_size:,} bytes")
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        print(f"📋 Tables: {[t[0] for t in tables]}")
        
        if 'papers' in [t[0] for t in tables]:
            # Count papers
            cursor.execute("SELECT COUNT(*) FROM papers")
            total = cursor.fetchone()[0]
            print(f"📄 Total papers: {total}")
            
            # Get sample papers
            cursor.execute("SELECT id, arxiv_id, is_processed, is_embedded, is_downloaded FROM papers LIMIT 5")
            papers = cursor.fetchall()
            print("📝 Sample papers:")
            for p in papers:
                print(f"  ID: {p[0]}, arXiv: {p[1]}, Processed: {p[2]}, Embedded: {p[3]}, Downloaded: {p[4]}")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ Error checking database: {e}")

def main():
    """Main function."""
    print("🚀 Database Status Check")
    
    # Check both database locations
    check_database("quant_sys.db")  # Current directory
    check_database("../quant_sys.db")  # Parent directory
    
    # Check PDF files
    pdf_dir = Path("../data/papers")
    if pdf_dir.exists():
        pdf_files = list(pdf_dir.glob("*.pdf"))
        print(f"\n📚 PDF files in {pdf_dir}: {len(pdf_files)}")
        print(f"📋 First 5 PDFs: {[f.stem for f in pdf_files[:5]]}")

if __name__ == "__main__":
    main()
