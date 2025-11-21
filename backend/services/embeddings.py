from typing import List, Union
import numpy as np
from sentence_transformers import SentenceTransformer
import logging
import torch

from backend.config import settings

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Handles text embedding generation using sentence transformers"""
    
    def __init__(self):
        self.model_name = settings.embedding_model
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """Load the embedding model"""
        try:
            logger.info(f"Loading embedding model: {self.model_name} on {self.device}")
            self.model = SentenceTransformer(self.model_name, device=self.device)
            logger.info("Embedding model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading embedding model: {e}")
            raise
    
    def encode_text(self, text: Union[str, List[str]], batch_size: int = 32) -> np.ndarray:
        """
        Generate embeddings for text(s)
        
        Args:
            text: Single text string or list of text strings
            batch_size: Batch size for processing multiple texts
            
        Returns:
            numpy array of embeddings
        """
        try:
            if isinstance(text, str):
                text = [text]
            
            # Generate embeddings
            embeddings = self.model.encode(
                text,
                batch_size=batch_size,
                show_progress_bar=len(text) > 100,
                convert_to_numpy=True,
                normalize_embeddings=True  # Normalize for cosine similarity
            )
            
            logger.info(f"Generated embeddings for {len(text)} texts")
            return embeddings
            
        except Exception as e:
            logger.error(f"Error encoding text: {e}")
            raise
    
    def encode_chunks(self, chunks: List[dict]) -> np.ndarray:
        """Generate embeddings for document chunks"""
        try:
            texts = [chunk['content'] for chunk in chunks]
            embeddings = self.encode_text(texts)
            
            return embeddings
            
        except Exception as e:
            logger.error(f"Error encoding chunks: {e}")
            raise
    
    def encode_query(self, query: str) -> np.ndarray:
        """Generate embedding for a single query"""
        try:
            embedding = self.encode_text(query)
            return embedding[0]  # Return single embedding vector
            
        except Exception as e:
            logger.error(f"Error encoding query: {e}")
            raise
    
    def compute_similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """Compute cosine similarity between two embeddings"""
        try:
            # Normalize if not already normalized
            embedding1 = embedding1 / np.linalg.norm(embedding1)
            embedding2 = embedding2 / np.linalg.norm(embedding2)
            
            similarity = np.dot(embedding1, embedding2)
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Error computing similarity: {e}")
            raise
    
    def batch_compute_similarities(
        self,
        query_embedding: np.ndarray,
        document_embeddings: np.ndarray
    ) -> np.ndarray:
        """Compute similarities between query and multiple documents"""
        try:
            # Normalize embeddings
            query_norm = query_embedding / np.linalg.norm(query_embedding)
            doc_norms = document_embeddings / np.linalg.norm(
                document_embeddings,
                axis=1,
                keepdims=True
            )
            
            # Compute dot products (cosine similarity for normalized vectors)
            similarities = np.dot(doc_norms, query_norm)
            
            return similarities
            
        except Exception as e:
            logger.error(f"Error computing batch similarities: {e}")
            raise
    
    def get_model_info(self) -> dict:
        """Get information about the loaded model"""
        return {
            'model_name': self.model_name,
            'embedding_dimension': self.model.get_sentence_embedding_dimension(),
            'max_seq_length': self.model.max_seq_length,
            'device': str(self.device)
        }


# Global embedding service instance
embedding_service = EmbeddingService()