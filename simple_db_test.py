#!/usr/bin/env python3
"""
Simple database connection test.
"""
import sqlite3
import os

def test_direct_connection():
    """Test direct SQLite connection."""
    print("🔍 Testing direct SQLite connection...")
    
    # Test root database
    root_db = "quant_sys.db"
    if os.path.exists(root_db):
        print(f"📁 Root database exists: {root_db}")
        try:
            conn = sqlite3.connect(root_db)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM papers")
            total = cursor.fetchone()[0]
            print(f"✅ Root database: {total} papers")
            conn.close()
        except Exception as e:
            print(f"❌ Root database error: {e}")
    
    # Test backend database
    backend_db = "backend/quant_sys.db"
    if os.path.exists(backend_db):
        print(f"📁 Backend database exists: {backend_db}")
        try:
            conn = sqlite3.connect(backend_db)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM papers")
            total = cursor.fetchone()[0]
            print(f"✅ Backend database: {total} papers")
            conn.close()
        except Exception as e:
            print(f"❌ Backend database error: {e}")

def test_config_paths():
    """Test configuration paths."""
    print("\n🔍 Testing configuration paths...")
    
    # Test relative paths from backend directory
    backend_dir = "backend"
    if os.path.exists(backend_dir):
        os.chdir(backend_dir)
        print(f"📁 Changed to backend directory: {os.getcwd()}")
        
        # Test ../quant_sys.db path
        parent_db = "../quant_sys.db"
        if os.path.exists(parent_db):
            print(f"✅ Parent database exists: {parent_db}")
            try:
                conn = sqlite3.connect(parent_db)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM papers")
                total = cursor.fetchone()[0]
                print(f"📄 Parent database: {total} papers")
                conn.close()
            except Exception as e:
                print(f"❌ Parent database error: {e}")
        else:
            print(f"❌ Parent database not found: {parent_db}")
        
        # Go back to root
        os.chdir("..")
        print(f"📁 Back to root directory: {os.getcwd()}")

if __name__ == "__main__":
    print("🚀 Simple Database Test")
    print("=" * 40)
    
    test_direct_connection()
    test_config_paths()
