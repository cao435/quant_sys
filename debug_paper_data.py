#!/usr/bin/env python3
"""
Debug paper data to identify the 'list' object has no attribute 'get' error.
"""
import sqlite3
import json

def debug_problematic_papers():
    """Debug papers that are causing frontend errors."""
    print("🔍 Debugging problematic papers...")
    
    # Connect to the root database
    conn = sqlite3.connect('quant_sys.db')
    cursor = conn.cursor()
    
    # Get the problematic papers mentioned by user
    problematic_arxiv_ids = ['2507.18560', '2507.19824', '2507.20039']
    
    for arxiv_id in problematic_arxiv_ids:
        print(f"\n📄 Checking paper: {arxiv_id}")
        
        cursor.execute("""
            SELECT id, arxiv_id, title, authors, categories, abstract, 
                   processing_error, paper_metadata, created_at
            FROM papers 
            WHERE arxiv_id = ?
        """, (arxiv_id,))
        
        paper = cursor.fetchone()
        if paper:
            print(f"  ID: {paper[0]}")
            print(f"  Title: {paper[2]}")
            print(f"  Authors: {paper[3]} (type: {type(paper[3])})")
            print(f"  Categories: {paper[4]} (type: {type(paper[4])})")
            print(f"  Abstract: {paper[5][:100] if paper[5] else 'None'}...")
            print(f"  Processing Error: {paper[6]}")
            print(f"  Paper Metadata: {paper[7]} (type: {type(paper[7])})")
            print(f"  Created: {paper[8]}")
            
            # Check if authors or categories are stored as JSON strings
            if paper[3] and isinstance(paper[3], str):
                try:
                    parsed_authors = json.loads(paper[3])
                    print(f"  Parsed Authors: {parsed_authors} (type: {type(parsed_authors)})")
                except json.JSONDecodeError:
                    print(f"  Authors is not valid JSON: {paper[3]}")
            
            if paper[4] and isinstance(paper[4], str):
                try:
                    parsed_categories = json.loads(paper[4])
                    print(f"  Parsed Categories: {parsed_categories} (type: {type(parsed_categories)})")
                except json.JSONDecodeError:
                    print(f"  Categories is not valid JSON: {paper[4]}")
        else:
            print(f"  ❌ Paper not found in database")
    
    # Check for any papers with unusual data types
    print(f"\n🔍 Checking for papers with unusual data types...")
    
    cursor.execute("""
        SELECT arxiv_id, authors, categories, paper_metadata
        FROM papers 
        WHERE authors IS NOT NULL OR categories IS NOT NULL OR paper_metadata IS NOT NULL
        LIMIT 10
    """)
    
    papers = cursor.fetchall()
    for paper in papers:
        print(f"\n  arXiv: {paper[0]}")
        print(f"    Authors type: {type(paper[1])}, value: {paper[1]}")
        print(f"    Categories type: {type(paper[2])}, value: {paper[2]}")
        print(f"    Metadata type: {type(paper[3])}, value: {paper[3]}")
    
    conn.close()

if __name__ == "__main__":
    debug_problematic_papers()
