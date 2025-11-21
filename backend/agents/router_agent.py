from typing import Dict, Optional
import logging
from datetime import datetime

from backend.services.groq_client import groq_client
from backend.database.models import Query
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class RouterAgent:
    """
    Agent responsible for analyzing queries and routing to appropriate specialists.
    Classifies query intent, category, and determines optimal retrieval strategy.
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.agent_name = "RouterAgent"
    
    def analyze_query(self, query_text: str, user_id: Optional[str] = None) -> Dict:
        """
        Analyze user query and determine routing strategy
        
        Args:
            query_text: User's question
            user_id: Optional user identifier
            
        Returns:
            Analysis result with routing information
        """
        start_time = datetime.now()
        
        try:
            logger.info(f"{self.agent_name}: Analyzing query: {query_text[:100]}...")
            
            # Step 1: Classify query using Groq
            classification = groq_client.classify_query_intent(query_text)
            
            # Step 2: Determine search parameters
            search_params = self._determine_search_params(
                query_text,
                classification
            )
            
            # Step 3: Create query record
            query_record = Query(
                user_id=user_id,
                query_text=query_text,
                category=classification['category']
            )
            
            self.session.add(query_record)
            self.session.flush()
            
            analysis_time = (datetime.now() - start_time).total_seconds()
            
            result = {
                'success': True,
                'query_id': query_record.id,
                'classification': classification,
                'search_params': search_params,
                'routing_decision': self._make_routing_decision(classification),
                'analysis_time': analysis_time
            }
            
            logger.info(
                f"{self.agent_name}: Query classified as {classification['category']} "
                f"with {classification['intent']} intent (confidence: {classification['confidence']:.2f})"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"{self.agent_name}: Error analyzing query: {e}")
            return {
                'success': False,
                'error': str(e),
                'analysis_time': (datetime.now() - start_time).total_seconds()
            }
    
    def _determine_search_params(
        self,
        query: str,
        classification: Dict
    ) -> Dict:
        """Determine optimal search parameters based on classification"""
        params = {
            'top_k': 5,
            'score_threshold': 0.7,
            'category_filter': None,
            'rerank': False
        }
        
        # Adjust based on confidence
        if classification['confidence'] > 0.8:
            params['category_filter'] = classification['category']
        
        # Adjust based on intent
        intent = classification['intent']
        if intent == 'comparison':
            params['top_k'] = 8  # Need more docs for comparison
        elif intent == 'summary':
            params['top_k'] = 10  # More comprehensive for summaries
        elif intent == 'explanation':
            params['top_k'] = 5
            params['rerank'] = True  # Better quality for explanations
        
        # Adjust threshold for technical queries
        if classification['category'] in ['technical', 'legal']:
            params['score_threshold'] = 0.75  # Higher precision needed
        
        return params
    
    def _make_routing_decision(self, classification: Dict) -> Dict:
        """Decide how to route the query through the system"""
        decision = {
            'use_retrieval': True,
            'use_web_search': False,
            'use_multimodal': False,
            'specialist_agent': None
        }
        
        # Determine if specialized handling is needed
        category = classification['category']
        intent = classification['intent']
        
        if category == 'legal' and intent in ['analysis', 'comparison']:
            decision['specialist_agent'] = 'legal_analyzer'
        elif category == 'finance' and intent == 'analysis':
            decision['specialist_agent'] = 'finance_analyzer'
        elif intent == 'summary':
            decision['specialist_agent'] = 'summarizer'
        
        # Check if web search might be helpful
        if classification['confidence'] < 0.6:
            decision['use_web_search'] = True
        
        return decision
    
    def refine_query(self, original_query: str, context: Dict) -> str:
        """
        Refine the query for better retrieval
        
        Args:
            original_query: Original user query
            context: Additional context (conversation history, etc.)
            
        Returns:
            Refined query string
        """
        try:
            # Use Groq to expand/refine the query
            system_prompt = """You are a query refinement assistant. 
Given a user query, expand it with relevant keywords and context 
to improve document retrieval. Keep it concise (1-2 sentences)."""

            refined = groq_client.generate_response(
                prompt=original_query,
                system_message=system_prompt
            )
            
            logger.info(f"{self.agent_name}: Refined query to: {refined[:100]}...")
            return refined
            
        except Exception as e:
            logger.error(f"{self.agent_name}: Error refining query: {e}")
            return original_query
    
    def should_use_conversation_context(
        self,
        query: str,
        conversation_history: list
    ) -> bool:
        """Determine if conversation context should be used"""
        # Use context if query seems to reference previous messages
        context_indicators = [
            'it', 'that', 'this', 'those', 'these',
            'also', 'additionally', 'furthermore',
            'more about', 'previous', 'earlier'
        ]
        
        query_lower = query.lower()
        has_indicator = any(ind in query_lower for ind in context_indicators)
        has_history = len(conversation_history) > 0
        
        return has_indicator and has_history