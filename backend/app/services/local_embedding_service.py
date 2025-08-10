"""
Local embedding service using sentence-transformers as fallback.
"""
import logging
import numpy as np
from typing import List, Optional
import asyncio

logger = logging.getLogger(__name__)

class LocalEmbeddingService:
    """Local embedding service using sentence-transformers."""
    
    def __init__(self):
        self.model = None
        self.model_name = "all-MiniLM-L6-v2"  # Lightweight model
        self.embedding_dim = 384  # Dimension for this model
        
    def _load_model(self):
        """Load the sentence transformer model."""
        if self.model is None:
            try:
                from sentence_transformers import SentenceTransformer
                logger.info(f"Loading local embedding model: {self.model_name}")
                self.model = SentenceTransformer(self.model_name)
                logger.info("Local embedding model loaded successfully")
            except ImportError:
                logger.error("sentence-transformers not installed. Install with: pip install sentence-transformers")
                raise
            except Exception as e:
                logger.error(f"Failed to load local embedding model: {e}")
                raise
    
    async def generate_embeddings(self, texts: List[str]) -> Optional[List[List[float]]]:
        """Generate embeddings for texts using local model."""
        if not texts:
            return []
        
        try:
            # Load model if not already loaded
            if self.model is None:
                self._load_model()
            
            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            embeddings = await loop.run_in_executor(
                None, 
                self._encode_texts, 
                texts
            )
            
            if embeddings is not None:
                return embeddings.tolist()
            else:
                logger.error("Embedding generation returned None")
                return []
            
        except Exception as e:
            logger.error(f"Error generating local embeddings: {e}")
            return []
    
    def _encode_texts(self, texts: List[str]) -> np.ndarray:
        """Encode texts using the model (runs in thread pool)."""
        return self.model.encode(texts, show_progress_bar=False)
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of embeddings."""
        return self.embedding_dim
