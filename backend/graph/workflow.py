from typing import TypedDict, Dict, List, Optional
from langgraph.graph import StateGraph, END
# from langgraph.prebuilt import ToolExecutor
import logging

from backend.agents.router_agent import RouterAgent
from backend.agents.retrieval_agent import RetrievalAgent
from backend.agents.synthesis_agent import SynthesisAgent
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)


class AgentState(TypedDict):
    """State shared between agents in the workflow"""
    query_text: str
    user_id: Optional[str]
    query_id: Optional[int]
    conversation_history: Optional[List[Dict]]
    
    # Router outputs
    classification: Optional[Dict]
    search_params: Optional[Dict]
    routing_decision: Optional[Dict]
    
    # Retrieval outputs
    retrieved_results: Optional[List[Dict]]
    retrieval_stats: Optional[Dict]
    
    # Synthesis outputs
    final_answer: Optional[str]
    sources: Optional[List[Dict]]
    confidence_score: Optional[float]
    
    # Metadata
    total_time: Optional[float]
    error: Optional[str]


class DocumentQAWorkflow:
    """
    LangGraph workflow orchestrating multi-agent document Q&A system.
    Implements a sequential pipeline: Route -> Retrieve -> Synthesize
    """
    
    def __init__(self, session: Session):
        self.session = session
        self.router_agent = RouterAgent(session)
        self.retrieval_agent = RetrievalAgent(session)
        self.synthesis_agent = SynthesisAgent(session)
        
        # Build the graph
        self.workflow = self._build_workflow()
        self.app = self.workflow.compile()
    
    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow"""
        workflow = StateGraph(AgentState)
        
        # Add nodes for each agent
        workflow.add_node("router", self.route_query)
        workflow.add_node("retrieval", self.retrieve_documents)
        workflow.add_node("synthesis", self.synthesize_answer)
        
        # Define the workflow edges
        workflow.set_entry_point("router")
        
        # Router -> Retrieval (always)
        workflow.add_edge("router", "retrieval")
        
        # Retrieval -> Synthesis (always)
        workflow.add_edge("retrieval", "synthesis")
        
        # Synthesis -> END (always)
        workflow.add_edge("synthesis", END)
        
        return workflow
    
    def route_query(self, state: AgentState) -> AgentState:
        """Router agent node"""
        try:
            logger.info("Workflow: Routing query")
            
            result = self.router_agent.analyze_query(
                query_text=state["query_text"],
                user_id=state.get("user_id")
            )
            
            if result['success']:
                state["query_id"] = result['query_id']
                state["classification"] = result['classification']
                state["search_params"] = result['search_params']
                state["routing_decision"] = result['routing_decision']
            else:
                state["error"] = result.get('error')
            
            return state
            
        except Exception as e:
            logger.error(f"Workflow: Error in routing: {e}")
            state["error"] = str(e)
            return state
    
    def retrieve_documents(self, state: AgentState) -> AgentState:
        """Retrieval agent node"""
        try:
            logger.info("Workflow: Retrieving documents")
            
            # Skip if there was an error in routing
            if state.get("error"):
                return state
            
            result = self.retrieval_agent.retrieve_documents(
                query_text=state["query_text"],
                query_id=state["query_id"],
                search_params=state["search_params"]
            )
            
            if result['success']:
                state["retrieved_results"] = result['results']
                state["retrieval_stats"] = result['stats']
            else:
                state["error"] = result.get('error')
            
            return state
            
        except Exception as e:
            logger.error(f"Workflow: Error in retrieval: {e}")
            state["error"] = str(e)
            return state
    
    def synthesize_answer(self, state: AgentState) -> AgentState:
        """Synthesis agent node"""
        try:
            logger.info("Workflow: Synthesizing answer")
            
            # Skip if there was an error in previous steps
            if state.get("error"):
                return state
            
            result = self.synthesis_agent.synthesize_answer(
                query_text=state["query_text"],
                query_id=state["query_id"],
                retrieved_results=state.get("retrieved_results", []),
                conversation_history=state.get("conversation_history")
            )
            
            if result['success']:
                state["final_answer"] = result['answer']
                state["sources"] = result['sources']
                state["confidence_score"] = result['confidence_score']
            else:
                state["error"] = result.get('error')
            
            return state
            
        except Exception as e:
            logger.error(f"Workflow: Error in synthesis: {e}")
            state["error"] = str(e)
            return state
    
    def run(
        self,
        query_text: str,
        user_id: Optional[str] = None,
        conversation_history: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Execute the complete workflow
        
        Args:
            query_text: User's question
            user_id: Optional user identifier
            conversation_history: Optional conversation history
            
        Returns:
            Final result dictionary
        """
        try:
            # Initialize state
            initial_state = {
                "query_text": query_text,
                "user_id": user_id,
                "conversation_history": conversation_history,
                "query_id": None,
                "classification": None,
                "search_params": None,
                "routing_decision": None,
                "retrieved_results": None,
                "retrieval_stats": None,
                "final_answer": None,
                "sources": None,
                "confidence_score": None,
                "total_time": None,
                "error": None
            }
            
            # Run the workflow
            logger.info("Workflow: Starting execution")
            final_state = self.app.invoke(initial_state)
            
            # Format response
            if final_state.get("error"):
                return {
                    "success": False,
                    "error": final_state["error"]
                }
            
            return {
                "success": True,
                "query_id": final_state["query_id"],
                "answer": final_state["final_answer"],
                "sources": final_state["sources"],
                "confidence_score": final_state["confidence_score"],
                "metadata": {
                    "classification": final_state["classification"],
                    "retrieval_stats": final_state["retrieval_stats"],
                    "num_sources": len(final_state["sources"])
                }
            }
            
        except Exception as e:
            logger.error(f"Workflow: Execution error: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def stream_run(self, query_text: str, **kwargs):
        """Execute workflow with streaming output"""
        # Can be implemented for real-time streaming responses
        pass


class ConversationalWorkflow(DocumentQAWorkflow):
    """
    Extended workflow with conversation memory and context awareness
    """
    
    def __init__(self, session: Session):
        super().__init__(session)
    
    def route_query(self, state: AgentState) -> AgentState:
        """Enhanced routing with conversation context"""
        # Check if we should use conversation context
        if state.get("conversation_history"):
            should_use_context = self.router_agent.should_use_conversation_context(
                state["query_text"],
                state["conversation_history"]
            )
            
            if should_use_context:
                # Refine query with context
                state["query_text"] = self.router_agent.refine_query(
                    state["query_text"],
                    {"history": state["conversation_history"]}
                )
        
        return super().route_query(state)