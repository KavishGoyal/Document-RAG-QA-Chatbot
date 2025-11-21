from typing import Dict, List, Optional
import logging
from datetime import datetime

from backend.services.groq_client import groq_client
from backend.database.models import Query, AgentLog
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class SynthesisAgent:
    """
    Agent responsible for synthesizing final answers from retrieved contexts.
    Uses Groq's ultra-fast inference to generate comprehensive responses.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.agent_name = "SynthesisAgent"
    
    def synthesize_answer(
        self,
        query_text: str,
        query_id: int,
        retrieved_results: List[Dict],
        conversation_history: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Synthesize a comprehensive answer from retrieved contexts
        
        Args:
            query_text: Original user query
            query_id: Query record ID
            retrieved_results: Retrieved document chunks
            conversation_history: Optional conversation history
            
        Returns:
            Synthesized answer with metadata
        """
        start_time = datetime.now()
        
        try:
            logger.info(
                f"{self.agent_name}: Synthesizing answer for query ID {query_id}"
            )
            
            # Check if we have enough context
            if not retrieved_results:
                return self._generate_no_context_response(query_text, query_id)
            
            # Step 1: Prepare contexts for synthesis
            prepared_contexts = self._prepare_contexts(retrieved_results)
            
            # Step 2: Generate answer using Groq
            synthesis_result = groq_client.synthesize_answer(
                query=query_text,
                retrieved_contexts=prepared_contexts,
                conversation_history=conversation_history
            )
            
            # Step 3: Compute confidence score
            confidence = self._compute_confidence_score(
                retrieved_results,
                synthesis_result
            )
            
            # Step 4: Update query record
            query = self.session.query(Query).filter(Query.id == query_id).first()
            if query:
                query.answer = synthesis_result['answer']
                query.confidence_score = confidence
                query.response_time = (datetime.now() - start_time).total_seconds()
                self.session.commit()
            
            # Step 5: Log agent execution
            self._log_execution(
                query_id=query_id,
                input_data={'query': query_text, 'num_contexts': len(retrieved_results)},
                output_data={'answer_length': len(synthesis_result['answer']), 'confidence': confidence},
                execution_time=(datetime.now() - start_time).total_seconds(),
                status='success'
            )
            
            synthesis_time = (datetime.now() - start_time).total_seconds()
            
            result = {
                'success': True,
                'query_id': query_id,
                'answer': synthesis_result['answer'],
                'sources': synthesis_result['sources'],
                'confidence_score': confidence,
                'synthesis_time': synthesis_time,
                'metadata': {
                    'num_sources_used': synthesis_result['num_sources'],
                    'avg_source_relevance': self._avg_relevance(retrieved_results)
                }
            }
            
            logger.info(
                f"{self.agent_name}: Generated answer in {synthesis_time:.2f}s "
                f"with confidence {confidence:.2f}"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"{self.agent_name}: Error synthesizing answer: {e}")
            
            self._log_execution(
                query_id=query_id,
                input_data={'query': query_text},
                output_data={},
                execution_time=(datetime.now() - start_time).total_seconds(),
                status='error',
                error_message=str(e)
            )
            
            return {
                'success': False,
                'error': str(e),
                'synthesis_time': (datetime.now() - start_time).total_seconds()
            }
    
    def _prepare_contexts(self, results: List[Dict]) -> List[Dict]:
        """Prepare and format contexts for LLM"""
        contexts = []
        
        for result in results:
            contexts.append({
                'content': result['content'],
                'filename': result['filename'],
                'page_number': result.get('page_number'),
                'similarity_score': result['similarity_score'],
                'category': result.get('category', 'unknown')
            })
        
        return contexts
    
    def _compute_confidence_score(
        self,
        results: List[Dict],
        synthesis_result: Dict
    ) -> float:
        """Compute confidence score for the answer"""
        if not results:
            return 0.0
        
        # Factors affecting confidence
        avg_similarity = sum(r['similarity_score'] for r in results) / len(results)
        num_sources = len(results)
        answer_length = len(synthesis_result['answer'])
        
        # Weighted confidence calculation
        confidence = (
            avg_similarity * 0.5 +  # 50% weight on retrieval quality
            min(num_sources / 5, 1.0) * 0.3 +  # 30% weight on number of sources
            min(answer_length / 500, 1.0) * 0.2  # 20% weight on answer completeness
        )
        
        return round(confidence, 2)
    
    def _avg_relevance(self, results: List[Dict]) -> float:
        """Calculate average relevance score"""
        if not results:
            return 0.0
        return sum(r['similarity_score'] for r in results) / len(results)
    
    def _generate_no_context_response(
        self,
        query_text: str,
        query_id: int
    ) -> Dict:
        """Generate response when no relevant documents found"""
        answer = (
            "I couldn't find any relevant documents in the database to answer your question. "
            "This might mean:\n"
            "1. No documents matching your query have been indexed yet\n"
            "2. The query might need to be rephrased\n"
            "3. The information might not be available in the current document collection\n\n"
            "Please try:\n"
            "- Rephrasing your question\n"
            "- Using different keywords\n"
            "- Checking if relevant documents have been uploaded"
        )
        
        # Update query record
        query = self.session.query(Query).filter(Query.id == query_id).first()
        if query:
            query.answer = answer
            query.confidence_score = 0.0
            self.session.commit()
        
        return {
            'success': True,
            'query_id': query_id,
            'answer': answer,
            'sources': [],
            'confidence_score': 0.0,
            'synthesis_time': 0.0,
            'metadata': {
                'num_sources_used': 0,
                'no_relevant_docs': True
            }
        }
    
    def _log_execution(
        self,
        query_id: int,
        input_data: Dict,
        output_data: Dict,
        execution_time: float,
        status: str,
        error_message: Optional[str] = None
    ):
        """Log agent execution details"""
        try:
            log_entry = AgentLog(
                query_id=query_id,
                agent_name=self.agent_name,
                action='synthesize_answer',
                input_data=input_data,
                output_data=output_data,
                execution_time=execution_time,
                status=status,
                error_message=error_message
            )
            
            self.session.add(log_entry)
            self.session.commit()
            
        except Exception as e:
            logger.error(f"{self.agent_name}: Error logging execution: {e}")
    
    def refine_answer(
        self,
        original_answer: str,
        feedback: str,
        contexts: List[Dict]
    ) -> str:
        """Refine an answer based on user feedback"""
        try:
            system_prompt = f"""You previously gave this answer:
{original_answer}

User feedback: {feedback}

Refine the answer addressing the feedback while staying true to the source documents."""

            refined = groq_client.generate_response(
                prompt="Please provide a refined answer",
                system_message=system_prompt
            )
            
            return refined
            
        except Exception as e:
            logger.error(f"{self.agent_name}: Error refining answer: {e}")
            return original_answer