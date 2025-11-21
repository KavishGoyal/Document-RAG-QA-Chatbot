from typing import List, Dict, Tuple
from sqlalchemy import text
from sqlalchemy.orm import Session
import numpy as np
import logging

from backend.database.models import DocumentChunk, Document
from backend.config import settings

logger = logging.getLogger(__name__)


class VectorStore:
    """Handles vector storage and similarity search operations"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def store_embeddings(
        self,
        document_id: int,
        chunks: List[Dict[str, any]],
        embeddings: np.ndarray
    ) -> List[int]:
        """Store document chunks with embeddings"""
        chunk_ids = []
        
        try:
            for idx, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                chunk_obj = DocumentChunk(
                    document_id=document_id,
                    chunk_index=idx,
                    content=chunk['content'],
                    page_number=chunk.get('page_number'),
                    embedding=embedding.tolist(),
                    metadata=chunk.get('metadata', {})
                )
                self.session.add(chunk_obj)
                self.session.flush()
                chunk_ids.append(chunk_obj.id)
            
            self.session.commit()
            logger.info(f"Stored {len(chunk_ids)} chunks for document {document_id}")
            return chunk_ids
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error storing embeddings: {e}")
            raise
    
    def similarity_search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
        category: str = None,
        score_threshold: float = 0.7
    ) -> List[Dict]:
        """Perform similarity search using cosine distance"""
        try:
            # Convert embedding to list for PostgreSQL
            embedding_list = query_embedding.tolist()
            
            # Build query with optional category filter
            query = text("""
                SELECT 
                    dc.id,
                    dc.document_id,
                    dc.content,
                    dc.page_number,
                    dc.metadata,
                    d.filename,
                    d.category,
                    d.metadata as doc_metadata,
                    (1 - (dc.embedding <=> CAST(:embedding AS vector))) as similarity
                FROM document_chunks dc
                JOIN documents d ON dc.document_id = d.id
                WHERE d.processed = 'completed'
                    AND (:category IS NULL OR d.category = :category)
                    AND (1 - (dc.embedding <=> CAST(:embedding AS vector))) >= :threshold
                ORDER BY dc.embedding <=> CAST(:embedding AS vector)
                LIMIT :top_k
            """)
            
            results = self.session.execute(
                query,
                {
                    'embedding': embedding_list,
                    'category': category,
                    'threshold': score_threshold,
                    'top_k': top_k
                }
            ).fetchall()
            
            # Format results
            formatted_results = []
            for row in results:
                formatted_results.append({
                    'chunk_id': row[0],
                    'document_id': row[1],
                    'content': row[2],
                    'page_number': row[3],
                    'chunk_metadata': row[4],
                    'filename': row[5],
                    'category': row[6],
                    'doc_metadata': row[7],
                    'similarity_score': float(row[8])
                })
            
            logger.info(f"Found {len(formatted_results)} similar chunks")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Similarity search error: {e}")
            raise
    
    def get_document_chunks(self, document_id: int) -> List[DocumentChunk]:
        """Retrieve all chunks for a document"""
        try:
            chunks = self.session.query(DocumentChunk).filter(
                DocumentChunk.document_id == document_id
            ).order_by(DocumentChunk.chunk_index).all()
            
            return chunks
        except Exception as e:
            logger.error(f"Error retrieving document chunks: {e}")
            raise
    
    def delete_document_embeddings(self, document_id: int) -> int:
        """Delete all embeddings for a document"""
        try:
            deleted_count = self.session.query(DocumentChunk).filter(
                DocumentChunk.document_id == document_id
            ).delete()
            
            self.session.commit()
            logger.info(f"Deleted {deleted_count} chunks for document {document_id}")
            return deleted_count
            
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error deleting embeddings: {e}")
            raise
    
    def get_statistics(self) -> Dict:
        """Get vector store statistics"""
        try:
            stats = {
                'total_documents': self.session.query(Document).filter(
                    Document.processed == 'completed'
                ).count(),
                'total_chunks': self.session.query(DocumentChunk).count(),
                'categories': {}
            }
            
            # Get category breakdown
            category_stats = self.session.execute(text("""
                SELECT category, COUNT(*) as count
                FROM documents
                WHERE processed = 'completed'
                GROUP BY category
            """)).fetchall()
            
            for cat, count in category_stats:
                stats['categories'][cat or 'uncategorized'] = count
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            raise