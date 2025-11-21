"""
Integration tests for the multi-agent workflow
Run with: pytest tests/test_workflow.py -v
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os

from backend.config import settings
from backend.database.models import Base, Document, DocumentChunk, Query
from backend.agents.indexing_agent import IndexingAgent
from backend.graph.workflow import DocumentQAWorkflow


@pytest.fixture(scope="function")
def db_session():
    """Create a test database session"""
    # Use test database
    test_db_url = settings.database_url.replace('document_qa', 'document_qa_test')
    engine = create_engine(test_db_url)
    
    # Create tables
    Base.metadata.create_all(engine)
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    yield session
    
    # Cleanup
    session.close()
    Base.metadata.drop_all(engine)


@pytest.fixture
def sample_pdf():
    """Create a sample PDF for testing"""
    # This would load a real test PDF
    # For now, we'll skip actual PDF processing in tests
    return b"Sample PDF content"


class TestIndexingAgent:
    """Test the Indexing Agent"""
    
    def test_document_processing(self, db_session, sample_pdf):
        """Test document upload and processing"""
        agent = IndexingAgent(db_session)
        
        # Note: This requires actual PDF processing
        # In production tests, use a real small PDF file
        # result = agent.process_document(
        #     pdf_bytes=sample_pdf,
        #     filename="test_document.pdf",
        #     file_size=len(sample_pdf)
        # )
        
        # assert result['success'] == True
        # assert result['document_id'] is not None
        # assert result['chunk_count'] > 0
        pass
    
    def test_category_detection(self, db_session):
        """Test document category detection"""
        from backend.services.pdf_processor import PDFProcessor
        
        processor = PDFProcessor()
        
        # Test legal document
        legal_text = "This contract agreement between parties hereby establishes..."
        category = processor.detect_category(legal_text, {})
        assert category == 'legal'
        
        # Test financial document
        finance_text = "The quarterly revenue increased by 15% with profit margins..."
        category = processor.detect_category(finance_text, {})
        assert category == 'finance'


class TestRouterAgent:
    """Test the Router Agent"""
    
    def test_query_classification(self, db_session):
        """Test query classification"""
        from backend.agents.router_agent import RouterAgent
        
        agent = RouterAgent(db_session)
        
        # Test legal query
        result = agent.analyze_query(
            "What are the terms of the employment contract?"
        )
        
        assert result['success'] == True
        assert result['classification'] is not None
        assert result['search_params'] is not None
    
    def test_routing_decision(self, db_session):
        """Test routing decision making"""
        from backend.agents.router_agent import RouterAgent
        
        agent = RouterAgent(db_session)
        
        classification = {
            'category': 'legal',
            'intent': 'analysis',
            'confidence': 0.85
        }
        
        decision = agent._make_routing_decision(classification)
        
        assert decision['use_retrieval'] == True
        assert 'specialist_agent' in decision


class TestRetrievalAgent:
    """Test the Retrieval Agent"""
    
    def test_vector_search(self, db_session):
        """Test vector similarity search"""
        from backend.agents.retrieval_agent import RetrievalAgent
        from backend.services.embeddings import embedding_service
        
        agent = RetrievalAgent(db_session)
        
        # Create a test query embedding
        query_embedding = embedding_service.encode_query(
            "What is the company's revenue?"
        )
        
        # Test retrieval (requires documents in DB)
        # search_params = {
        #     'top_k': 5,
        #     'score_threshold': 0.7
        # }
        # result = agent.retrieve_documents(
        #     query_text="What is the company's revenue?",
        #     query_id=1,
        #     search_params=search_params
        # )
        # assert 'results' in result
        pass


class TestSynthesisAgent:
    """Test the Synthesis Agent"""
    
    def test_answer_synthesis(self, db_session):
        """Test answer synthesis"""
        from backend.agents.synthesis_agent import SynthesisAgent
        
        agent = SynthesisAgent(db_session)
        
        # Mock retrieved results
        mock_results = [
            {
                'content': 'The company revenue for Q4 was $10 million.',
                'filename': 'financial_report.pdf',
                'page_number': 5,
                'similarity_score': 0.92,
                'category': 'finance'
            }
        ]
        
        # Test synthesis (requires Groq API key)
        # result = agent.synthesize_answer(
        #     query_text="What was the company revenue?",
        #     query_id=1,
        #     retrieved_results=mock_results
        # )
        # assert result['success'] == True
        # assert result['answer'] is not None
        pass
    
    def test_confidence_scoring(self, db_session):
        """Test confidence score calculation"""
        from backend.agents.synthesis_agent import SynthesisAgent
        
        agent = SynthesisAgent(db_session)
        
        results = [
            {'similarity_score': 0.9},
            {'similarity_score': 0.85}
        ]
        
        synthesis_result = {'answer': 'Test answer with sufficient detail.'}
        
        confidence = agent._compute_confidence_score(results, synthesis_result)
        
        assert 0.0 <= confidence <= 1.0
        assert confidence > 0.7  # Should be high for good similarity


class TestWorkflow:
    """Test the complete LangGraph workflow"""
    
    def test_complete_workflow(self, db_session):
        """Test end-to-end workflow execution"""
        workflow = DocumentQAWorkflow(db_session)
        
        # Test with a simple query
        # Note: This requires documents in the database
        # result = workflow.run(
        #     query_text="What are the main topics covered?",
        #     user_id="test_user"
        # )
        # assert result['success'] == True or 'error' in result
        pass
    
    def test_workflow_state_management(self, db_session):
        """Test workflow state transitions"""
        workflow = DocumentQAWorkflow(db_session)
        
        # Create initial state
        initial_state = {
            'query_text': 'Test query',
            'user_id': 'test_user',
            'conversation_history': None
        }
        
        # Test router step
        state_after_router = workflow.route_query(initial_state)
        assert 'classification' in state_after_router or 'error' in state_after_router


class TestEmbeddings:
    """Test embedding service"""
    
    def test_embedding_generation(self):
        """Test embedding generation"""
        from backend.services.embeddings import embedding_service
        
        text = "This is a test document for embedding generation."
        embedding = embedding_service.encode_query(text)
        
        assert embedding is not None
        assert len(embedding) == settings.vector_dimension
    
    def test_batch_embeddings(self):
        """Test batch embedding generation"""
        from backend.services.embeddings import embedding_service
        
        chunks = [
            {'content': 'First chunk of text'},
            {'content': 'Second chunk of text'},
            {'content': 'Third chunk of text'}
        ]
        
        embeddings = embedding_service.encode_chunks(chunks)
        
        assert len(embeddings) == len(chunks)
        assert embeddings.shape[1] == settings.vector_dimension


class TestGroqIntegration:
    """Test Groq API integration"""
    
    def test_groq_response_generation(self):
        """Test Groq response generation"""
        from backend.services.groq_client import groq_client
        
        # Skip if no API key
        if not settings.groq_api_key or settings.groq_api_key == "your_groq_api_key_here":
            pytest.skip("Groq API key not configured")
        
        response = groq_client.generate_response(
            prompt="What is 2+2?",
            system_message="You are a helpful assistant."
        )
        
        assert response is not None
        assert len(response) > 0
    
    def test_query_classification(self):
        """Test query classification with Groq"""
        from backend.services.groq_client import groq_client
        
        if not settings.groq_api_key or settings.groq_api_key == "your_groq_api_key_here":
            pytest.skip("Groq API key not configured")
        
        result = groq_client.classify_query_intent(
            "What are the legal implications of this contract?"
        )
        
        assert 'category' in result
        assert 'intent' in result
        assert 'confidence' in result


# Performance tests
class TestPerformance:
    """Performance and load tests"""
    
    def test_embedding_speed(self):
        """Test embedding generation speed"""
        import time
        from backend.services.embeddings import embedding_service
        
        texts = ["Test text" for _ in range(100)]
        
        start = time.time()
        embeddings = embedding_service.encode_text(texts)
        duration = time.time() - start
        
        assert duration < 10.0  # Should process 100 texts in under 10 seconds
    
    def test_retrieval_speed(self, db_session):
        """Test retrieval speed"""
        # This would test actual retrieval performance
        # Requires populated database
        pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])