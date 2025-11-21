from typing import Dict, List, Optional
import logging
from datetime import datetime
import numpy as np

from backend.services.embeddings import embedding_service
from backend.database.vector_store import VectorStore
from backend.database.models import Query
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class RetrievalAgent:
    """
    Agent responsible for retrieving relevant documents using semantic search.
    Performs vector similarity search and filters results.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.vector_store = VectorStore(session)
        self.agent_name = "RetrievalAgent"
    
    def retrieve_documents(
        self,
        query_text: str,
        query_id: int,
        search_params: Dict
    ) -> Dict:
        """
        Retrieve relevant documents for a query
        
        Args:
            query_text: User's question
            query_id: Query record ID
            search_params: Search parameters from router
            
        Returns:
            Retrieval results
        """
        start_time = datetime.now()
        
        try:
            logger.info(
                f"{self.agent_name}: Retrieving documents for query ID {query_id}"
            )
            
            # Step 1: Generate query embedding
            query_embedding = embedding_service.encode_query(query_text)
            
            # Step 2: Perform similarity search
            results = self.vector_store.similarity_search(
                query_embedding=query_embedding,
                top_k=search_params.get('top_k', 5),
                category=search_params.get('category_filter'),
                score_threshold=search_params.get('score_threshold', 0.7)
            )
            
            # Step 3: Post-process results
            processed_results = self._post_process_results(results)
            
            # Step 4: Update query record
            query = self.session.query(Query).filter(Query.id == query_id).first()
            if query:
                query.query_embedding = query_embedding.tolist()
                query.retrieved_doc_ids = [r['document_id'] for r in results]
                self.session.commit()
            
            retrieval_time = (datetime.now() - start_time).total_seconds()
            
            result = {
                'success': True,
                'query_id': query_id,
                'num_results': len(processed_results),
                'results': processed_results,
                'retrieval_time': retrieval_time,
                'stats': self._get_retrieval_stats(results)
            }
            
            logger.info(
                f"{self.agent_name}: Retrieved {len(results)} documents "
                f"in {retrieval_time:.2f}s"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"{self.agent_name}: Error retrieving documents: {e}")
            return {
                'success': False,
                'error': str(e),
                'retrieval_time': (datetime.now() - start_time).total_seconds()
            }
    
    def _post_process_results(self, results: List[Dict]) -> List[Dict]:
        """Post-process and enrich retrieval results"""
        processed = []
        
        for result in results:
            # Add relevance label
            score = result['similarity_score']
            if score >= 0.9:
                relevance = 'highly_relevant'
            elif score >= 0.8:
                relevance = 'relevant'
            elif score >= 0.7:
                relevance = 'somewhat_relevant'
            else:
                relevance = 'marginally_relevant'
            
            result['relevance'] = relevance
            
            # Truncate content if too long (for display)
            if len(result['content']) > 1000:
                result['content_preview'] = result['content'][:1000] + '...'
            else:
                result['content_preview'] = result['content']
            
            processed.append(result)
        
        return processed
    
    def _get_retrieval_stats(self, results: List[Dict]) -> Dict:
        """Generate statistics about retrieved results"""
        if not results:
            return {
                'avg_score': 0.0,
                'max_score': 0.0,
                'min_score': 0.0,
                'categories': {},
                'unique_documents': 0
            }
        
        scores = [r['similarity_score'] for r in results]
        categories = {}
        unique_docs = set()
        
        for r in results:
            cat = r.get('category', 'unknown')
            categories[cat] = categories.get(cat, 0) + 1
            unique_docs.add(r['document_id'])
        
        return {
            'avg_score': np.mean(scores),
            'max_score': max(scores),
            'min_score': min(scores),
            'categories': categories,
            'unique_documents': len(unique_docs)
        }
    
    def retrieve_by_document_id(
        self,
        document_id: int,
        max_chunks: Optional[int] = None
    ) -> Dict:
        """Retrieve all chunks from a specific document"""
        try:
            chunks = self.vector_store.get_document_chunks(document_id)
            
            if max_chunks:
                chunks = chunks[:max_chunks]
            
            return {
                'success': True,
                'document_id': document_id,
                'num_chunks': len(chunks),
                'chunks': [
                    {
                        'chunk_id': c.id,
                        'content': c.content,
                        'page_number': c.page_number,
                        'metadata': c.metadata
                    }
                    for c in chunks
                ]
            }
            
        except Exception as e:
            logger.error(f"{self.agent_name}: Error retrieving document chunks: {e}")
            return {'success': False, 'error': str(e)}
    
    def hybrid_search(
        self,
        query_text: str,
        keywords: List[str],
        search_params: Dict
    ) -> Dict:
        """
        Hybrid search combining semantic and keyword search
        (Can be implemented with full-text search indexes)
        """
        # Placeholder for hybrid search implementation
        # Would combine vector similarity with PostgreSQL full-text search
        return self.retrieve_documents(query_text, 0, search_params)
    
    def diversify_results(
        self,
        results: List[Dict],
        max_per_document: int = 2
    ) -> List[Dict]:
        """Diversify results to avoid too many chunks from same document"""
        document_counts = {}
        diversified = []
        
        for result in results:
            doc_id = result['document_id']
            count = document_counts.get(doc_id, 0)
            
            if count < max_per_document:
                diversified.append(result)
                document_counts[doc_id] = count + 1
        
        return diversified