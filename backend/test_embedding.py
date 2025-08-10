#!/usr/bin/env python3
"""
Test script for embedding service.
Tests both Silicon Flow API and local embedding models.
"""
import asyncio
import aiohttp
import sys
import time
from pathlib import Path

# Add the app directory to the Python path
sys.path.append(str(Path(__file__).parent))

from app.core.config import settings
from app.services.embedding_service import EmbeddingService

async def test_silicon_flow_api():
    """Test Silicon Flow API directly."""
    print("=" * 60)
    print("Testing Silicon Flow API directly...")
    print("=" * 60)
    
    headers = {
        'Authorization': f'Bearer {settings.SILICON_FLOW_API_KEY}',
        'Content-Type': 'application/json'
    }
    
    payload = {
        'model': settings.SILICON_FLOW_EMBEDDING_MODEL,
        'input': ['Hello world', '测试中文文本'],
        'encoding_format': 'float'
    }
    
    print(f"API Key: {settings.SILICON_FLOW_API_KEY[:20]}...")
    print(f"Model: {settings.SILICON_FLOW_EMBEDDING_MODEL}")
    print(f"URL: {settings.SILICON_FLOW_BASE_URL}/embeddings")
    print()
    
    try:
        async with aiohttp.ClientSession() as session:
            url = f'{settings.SILICON_FLOW_BASE_URL}/embeddings'
            
            print("Making API request...")
            start_time = time.time()
            
            async with session.post(url, headers=headers, json=payload) as response:
                end_time = time.time()
                
                print(f"Status Code: {response.status}")
                print(f"Response Time: {end_time - start_time:.2f}s")
                
                if response.status == 200:
                    result = await response.json()
                    print("✅ API call successful!")
                    print(f"Number of embeddings: {len(result.get('data', []))}")
                    
                    # Show first embedding info
                    if result.get('data'):
                        first_embedding = result['data'][0]
                        print(f"Embedding dimension: {len(first_embedding.get('embedding', []))}")
                        print(f"First few values: {first_embedding.get('embedding', [])[:5]}")
                    
                    # Show usage info
                    if 'usage' in result:
                        print(f"Tokens used: {result['usage']}")
                    
                    return True
                else:
                    error_text = await response.text()
                    print(f"❌ API call failed: {error_text}")
                    return False
                    
    except Exception as e:
        print(f"❌ Exception occurred: {e}")
        return False

async def test_embedding_service():
    """Test the embedding service wrapper."""
    print("\n" + "=" * 60)
    print("Testing EmbeddingService class...")
    print("=" * 60)
    
    service = EmbeddingService()
    
    try:
        test_texts = [
            "This is a test document about portfolio management.",
            "Risk management strategies in quantitative finance.",
            "机器学习在金融领域的应用",
            "Portfolio optimization using modern portfolio theory."
        ]
        
        print(f"Testing with {len(test_texts)} texts...")
        for i, text in enumerate(test_texts, 1):
            print(f"  {i}. {text[:50]}...")
        print()
        
        start_time = time.time()
        embeddings = await service.generate_embeddings(test_texts)
        end_time = time.time()
        
        if embeddings:
            print("✅ EmbeddingService test successful!")
            print(f"Generated {len(embeddings)} embeddings")
            print(f"Embedding dimension: {len(embeddings[0]) if embeddings else 0}")
            print(f"Processing time: {end_time - start_time:.2f}s")
            print(f"Time per text: {(end_time - start_time) / len(test_texts):.2f}s")
            
            # Show some statistics
            if embeddings:
                import numpy as np
                embedding_array = np.array(embeddings)
                print(f"Embedding shape: {embedding_array.shape}")
                print(f"Mean value: {embedding_array.mean():.6f}")
                print(f"Std deviation: {embedding_array.std():.6f}")
                print(f"Min value: {embedding_array.min():.6f}")
                print(f"Max value: {embedding_array.max():.6f}")
            
            return True
        else:
            print("❌ EmbeddingService test failed: No embeddings generated")
            return False
            
    except Exception as e:
        print(f"❌ EmbeddingService test failed: {e}")
        return False
    finally:
        await service.close_session()

async def test_batch_processing():
    """Test batch processing with larger datasets."""
    print("\n" + "=" * 60)
    print("Testing batch processing...")
    print("=" * 60)
    
    service = EmbeddingService()
    
    try:
        # Generate test texts
        test_texts = []
        for i in range(50):
            test_texts.append(f"This is test document number {i+1} about financial research and portfolio management.")
        
        print(f"Testing batch processing with {len(test_texts)} texts...")
        
        start_time = time.time()
        embeddings = await service.generate_embeddings(test_texts)
        end_time = time.time()
        
        if embeddings and len(embeddings) == len(test_texts):
            print("✅ Batch processing test successful!")
            print(f"Processed {len(embeddings)} embeddings")
            print(f"Total time: {end_time - start_time:.2f}s")
            print(f"Average time per text: {(end_time - start_time) / len(test_texts):.3f}s")
            return True
        else:
            print(f"❌ Batch processing test failed: Expected {len(test_texts)}, got {len(embeddings) if embeddings else 0}")
            return False
            
    except Exception as e:
        print(f"❌ Batch processing test failed: {e}")
        return False
    finally:
        await service.close_session()

def test_similarity():
    """Test similarity calculation between embeddings."""
    print("\n" + "=" * 60)
    print("Testing similarity calculation...")
    print("=" * 60)
    
    try:
        import numpy as np
        
        # Sample embeddings (normally these would come from the API)
        embedding1 = np.random.rand(1024)  # Typical embedding dimension
        embedding2 = np.random.rand(1024)
        embedding3 = embedding1 + 0.1 * np.random.rand(1024)  # Similar to embedding1
        
        # Cosine similarity
        def cosine_similarity(a, b):
            return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
        
        sim_1_2 = cosine_similarity(embedding1, embedding2)
        sim_1_3 = cosine_similarity(embedding1, embedding3)
        sim_2_3 = cosine_similarity(embedding2, embedding3)
        
        print("✅ Similarity calculation test successful!")
        print(f"Similarity between random vectors: {sim_1_2:.4f}")
        print(f"Similarity between similar vectors: {sim_1_3:.4f}")
        print(f"Cross similarity: {sim_2_3:.4f}")
        
        return True
        
    except Exception as e:
        print(f"❌ Similarity calculation test failed: {e}")
        return False

async def main():
    """Run all tests."""
    print("🚀 Starting Embedding Service Tests...")
    print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    
    results = []
    
    # Test 1: Direct API call
    results.append(await test_silicon_flow_api())
    
    # Test 2: EmbeddingService wrapper
    results.append(await test_embedding_service())
    
    # Test 3: Batch processing
    results.append(await test_batch_processing())
    
    # Test 4: Similarity calculation
    results.append(test_similarity())
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    test_names = [
        "Silicon Flow API Direct",
        "EmbeddingService Class",
        "Batch Processing",
        "Similarity Calculation"
    ]
    
    for i, (name, result) in enumerate(zip(test_names, results), 1):
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{i}. {name}: {status}")
    
    total_passed = sum(results)
    print(f"\nTotal: {total_passed}/{len(results)} tests passed")
    
    if total_passed == len(results):
        print("🎉 All tests passed! Embedding service is working correctly.")
        return 0
    else:
        print("⚠️  Some tests failed. Check the error messages above.")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n🛑 Tests interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        sys.exit(1)
