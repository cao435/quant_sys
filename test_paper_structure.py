#!/usr/bin/env python3
"""
Test script to check the structure of papers returned by the backend API.
"""
import requests
import json
from pprint import pprint

def test_paper_structure():
    """Test the structure of papers returned by the backend API."""
    print("🔍 Testing paper structure from backend API...")
    
    try:
        # Test papers endpoint
        response = requests.get("http://localhost:8000/api/v1/papers/?limit=3")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Papers API response status: {response.status_code}")
            print(f"📄 Total papers: {data.get('total', 'N/A')}")
            
            if 'papers' in data and data['papers']:
                print("\n📝 First paper structure:")
                first_paper = data['papers'][0]
                
                # Check for problematic fields
                problematic_fields = []
                for field, value in first_paper.items():
                    if isinstance(value, list) and field != 'authors' and field != 'categories':
                        problematic_fields.append(f"{field}: {type(value).__name__} = {value}")
                    elif value is None:
                        print(f"⚠️  {field}: None")
                    elif isinstance(value, str) and len(value) > 100:
                        print(f"📏 {field}: {type(value).__name__} (length: {len(value)})")
                    else:
                        print(f"✅ {field}: {type(value).__name__} = {str(value)[:50]}")
                
                if problematic_fields:
                    print(f"\n🚨 Potentially problematic fields:")
                    for field in problematic_fields:
                        print(f"  {field}")
                
                # Check specific fields that might cause issues
                print(f"\n🔍 Detailed field analysis:")
                print(f"  authors: {type(first_paper.get('authors')).__name__} = {first_paper.get('authors')}")
                print(f"  categories: {type(first_paper.get('categories')).__name__} = {first_paper.get('categories')}")
                print(f"  paper_metadata: {type(first_paper.get('paper_metadata')).__name__} = {first_paper.get('paper_metadata')}")
                print(f"  processing_error: {type(first_paper.get('processing_error')).__name__} = {first_paper.get('processing_error')}")
                
            else:
                print("❌ No papers found in response")
                
        else:
            print(f"❌ Papers API failed with status: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error testing papers API: {e}")

def test_specific_paper(arxiv_id):
    """Test a specific paper that's showing errors."""
    print(f"\n🔍 Testing specific paper: {arxiv_id}")
    
    try:
        response = requests.get(f"http://localhost:8000/api/v1/papers/arxiv/{arxiv_id}")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Paper {arxiv_id} retrieved successfully")
            
            # Check for problematic fields
            paper = data
            print(f"\n📝 Paper {arxiv_id} structure:")
            for field, value in paper.items():
                if isinstance(value, list) and field != 'authors' and field != 'categories':
                    print(f"🚨 {field}: {type(value).__name__} = {value}")
                elif value is None:
                    print(f"⚠️  {field}: None")
                elif isinstance(value, str) and len(value) > 100:
                    print(f"📏 {field}: {type(value).__name__} (length: {len(value)})")
                else:
                    print(f"✅ {field}: {type(value).__name__} = {str(value)[:50]}")
                    
        else:
            print(f"❌ Failed to retrieve paper {arxiv_id}: {response.status_code}")
            print(f"Response: {response.text}")
            
    except Exception as e:
        print(f"❌ Error testing paper {arxiv_id}: {e}")

if __name__ == "__main__":
    print("🚀 Paper Structure Test")
    print("=" * 50)
    
    test_paper_structure()
    
    # Test specific papers that were showing errors
    test_specific_paper("2507.18560")
    test_specific_paper("2507.19824")
    test_specific_paper("2507.20039")
