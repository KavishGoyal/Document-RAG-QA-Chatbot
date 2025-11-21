from typing import List, Dict, Optional
import logging
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage

from backend.config import settings

logger = logging.getLogger(__name__)


class GroqClient:
    """Client for interacting with Groq's ultra-fast inference API"""
    
    def __init__(self):
        self.api_key = settings.groq_api_key
        self.model_name = settings.groq_model
        self.temperature = settings.groq_temperature
        self.max_tokens = settings.groq_max_tokens
        self.llm = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Groq LLM client"""
        try:
            self.llm = ChatGroq(
                groq_api_key=self.api_key,
                model_name=self.model_name,
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            logger.info(f"Groq client initialized with model: {self.model_name}")
        except Exception as e:
            logger.error(f"Error initializing Groq client: {e}")
            raise
    
    def generate_response(
        self,
        prompt: str,
        system_message: Optional[str] = None,
        context: Optional[str] = None
    ) -> str:
        """
        Generate a response from Groq
        
        Args:
            prompt: User query/prompt
            system_message: Optional system message for instruction
            context: Optional context to include
            
        Returns:
            Generated response text
        """
        try:
            messages = []
            
            if system_message:
                messages.append(SystemMessage(content=system_message))
            
            if context:
                enhanced_prompt = f"Context:\n{context}\n\nQuestion: {prompt}"
            else:
                enhanced_prompt = prompt
            
            messages.append(HumanMessage(content=enhanced_prompt))
            
            response = self.llm.invoke(messages)
            
            logger.info(f"Generated response for prompt: {prompt[:50]}...")
            return response.content
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise
    
    def generate_with_conversation_history(
        self,
        messages: List[Dict[str, str]]
    ) -> str:
        """
        Generate response with conversation history
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            
        Returns:
            Generated response text
        """
        try:
            langchain_messages = []
            
            for msg in messages:
                if msg['role'] == 'system':
                    langchain_messages.append(SystemMessage(content=msg['content']))
                elif msg['role'] == 'user':
                    langchain_messages.append(HumanMessage(content=msg['content']))
                elif msg['role'] == 'assistant':
                    langchain_messages.append(AIMessage(content=msg['content']))
            
            response = self.llm.invoke(langchain_messages)
            return response.content
            
        except Exception as e:
            logger.error(f"Error generating response with history: {e}")
            raise
    
    def classify_query_intent(self, query: str) -> Dict:
        """Classify the intent and category of a query"""
        try:
            system_prompt = """You are a query classifier. Analyze the user's question and return:
1. Category (legal, finance, science, medical, technical, business, general)
2. Intent (search, comparison, summary, analysis, explanation)
3. Confidence score (0-1)

Respond in this exact format:
CATEGORY: <category>
INTENT: <intent>
CONFIDENCE: <score>"""

            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=f"Classify this query: {query}")
            ]
            
            response = self.llm.invoke(messages)
            
            # Parse response
            lines = response.content.strip().split('\n')
            result = {}
            
            for line in lines:
                if ':' in line:
                    key, value = line.split(':', 1)
                    result[key.strip().lower()] = value.strip()
            
            return {
                'category': result.get('category', 'general'),
                'intent': result.get('intent', 'search'),
                'confidence': float(result.get('confidence', 0.5))
            }
            
        except Exception as e:
            logger.error(f"Error classifying query: {e}")
            return {'category': 'general', 'intent': 'search', 'confidence': 0.5}
    
    def synthesize_answer(
        self,
        query: str,
        retrieved_contexts: List[Dict],
        conversation_history: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Synthesize an answer from retrieved contexts
        
        Args:
            query: User's question
            retrieved_contexts: List of retrieved document chunks
            conversation_history: Optional conversation history
            
        Returns:
            Dict with answer and metadata
        """
        try:
            # Build context from retrieved documents
            context_parts = []
            sources = []
            
            for idx, ctx in enumerate(retrieved_contexts):
                context_parts.append(
                    f"[Document {idx+1}: {ctx['filename']}, Page {ctx['page_number']}, "
                    f"Similarity: {ctx['similarity_score']:.2f}]\n{ctx['content']}"
                )
                sources.append({
                    'filename': ctx['filename'],
                    'page': ctx['page_number'],
                    'similarity': ctx['similarity_score']
                })
            
            context_text = "\n\n".join(context_parts)
            
            system_prompt = """You are an intelligent document assistant. Answer questions based on the provided context.

Guidelines:
- Provide accurate, well-structured answers
- Cite specific documents when making claims
- If information is unclear or missing, acknowledge it
- Be concise but comprehensive
- Use bullet points for lists when appropriate"""

            prompt = f"""Based on the following context, answer this question: {query}

Context:
{context_text}

Provide a clear, accurate answer with citations."""

            messages = []
            messages.append(SystemMessage(content=system_prompt))
            
            # Add conversation history if provided
            if conversation_history:
                for msg in conversation_history[-4:]:  # Last 4 messages for context
                    if msg['role'] == 'user':
                        messages.append(HumanMessage(content=msg['content']))
                    elif msg['role'] == 'assistant':
                        messages.append(AIMessage(content=msg['content']))
            
            messages.append(HumanMessage(content=prompt))
            
            response = self.llm.invoke(messages)
            
            return {
                'answer': response.content,
                'sources': sources,
                'num_sources': len(sources)
            }
            
        except Exception as e:
            logger.error(f"Error synthesizing answer: {e}")
            raise
    
    def rerank_results(self, query: str, results: List[Dict]) -> List[Dict]:
        """Use LLM to rerank search results by relevance"""
        try:
            # For now, return as-is (can implement LLM-based reranking later)
            return results
        except Exception as e:
            logger.error(f"Error reranking results: {e}")
            return results


# Global Groq client instance
groq_client = GroqClient()