from typing import Dict, List
import logging
from datetime import datetime

from backend.services.pdf_processor import PDFProcessor
from backend.services.embeddings import embedding_service
from backend.database.models import Document
from backend.database.vector_store import VectorStore
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class IndexingAgent:
    """
    Agent responsible for processing documents and creating embeddings.
    Handles PDF extraction, chunking, embedding generation, and storage.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.pdf_processor = PDFProcessor()
        self.vector_store = VectorStore(session)
        self.agent_name = "IndexingAgent"
    
    def process_document(
        self,
        pdf_bytes: bytes,
        filename: str,
        file_size: int
    ) -> Dict:
        """
        Main processing pipeline for a document
        
        Args:
            pdf_bytes: PDF file bytes
            filename: Original filename
            file_size: File size in bytes
            
        Returns:
            Processing result dictionary
        """
        start_time = datetime.now()
        
        try:
            logger.info(f"{self.agent_name}: Processing document {filename}")
            
            # Step 1: Extract text and metadata from PDF
            pdf_data = self.pdf_processor.process_pdf_document(pdf_bytes)
            
            # Step 2: Detect document category
            full_text = ' '.join([c['content'] for c in pdf_data['chunks'][:5]])  # First 5 chunks
            category = self.pdf_processor.detect_category(
                full_text,
                pdf_data['metadata']
            )
            
            # Step 3: Create document record
            document = Document(
                filename=filename,
                content_type='application/pdf',
                file_size=file_size,
                page_count=pdf_data['stats']['page_count'],
                category=category,
                metadata=pdf_data['metadata'],
                processed='processing'
            )
            
            self.session.add(document)
            self.session.flush()
            
            logger.info(f"{self.agent_name}: Created document record with ID {document.id}")
            
            # Step 4: Generate embeddings for chunks
            logger.info(f"{self.agent_name}: Generating embeddings for {len(pdf_data['chunks'])} chunks")
            embeddings = embedding_service.encode_chunks(pdf_data['chunks'])
            
            # Step 5: Store chunks and embeddings
            chunk_ids = self.vector_store.store_embeddings(
                document_id=document.id,
                chunks=pdf_data['chunks'],
                embeddings=embeddings
            )
            
            # Step 6: Update document status
            document.processed = 'completed'
            self.session.commit()
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            result = {
                'success': True,
                'document_id': document.id,
                'filename': filename,
                'category': category,
                'page_count': pdf_data['stats']['page_count'],
                'chunk_count': len(chunk_ids),
                'processing_time': processing_time,
                'stats': pdf_data['stats']
            }
            
            logger.info(
                f"{self.agent_name}: Successfully processed {filename} in {processing_time:.2f}s"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"{self.agent_name}: Error processing document: {e}")
                    # Rollback on error
            # self.session.rollback()
            # Update document status to failed
            try:
                if 'document' in locals():
                    document.processed = 'failed'
                    document.metadata = document.metadata or {}
                    document.metadata['error'] = str(e)
                    self.session.commit()
            except:
                pass
            return {
                'success': False,
                'filename': filename,
                'error': str(e),
                'processing_time': (datetime.now() - start_time).total_seconds()
            }
    
    def reindex_document(self, document_id: int) -> Dict:
        """Reprocess and reindex an existing document"""
        try:
            document = self.session.query(Document).filter(
                Document.id == document_id
            ).first()
            
            if not document:
                return {'success': False, 'error': 'Document not found'}
            
            logger.info(f"{self.agent_name}: Reindexing document {document_id}")
            
            # Delete existing chunks
            self.vector_store.delete_document_embeddings(document_id)
            
            # Process again (assuming we have the file bytes)
            # This would need to be implemented based on where files are stored
            
            return {'success': True, 'document_id': document_id}
            
        except Exception as e:
            logger.error(f"{self.agent_name}: Reindexing error: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_indexing_stats(self) -> Dict:
        """Get statistics about indexed documents"""
        try:
            stats = self.vector_store.get_statistics()
            return {
                'success': True,
                'stats': stats
            }
        except Exception as e:
            logger.error(f"{self.agent_name}: Error getting stats: {e}")
            return {'success': False, 'error': str(e)}