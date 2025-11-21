import streamlit as st
import requests
from typing import List, Dict
import os
from datetime import datetime
import time

# Configuration
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
API_BASE = f"{BACKEND_URL}/api/v1"

# Page configuration
st.set_page_config(
    page_title="Intelligent Document Q&A",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .source-box {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .confidence-high {
        color: #28a745;
        font-weight: bold;
    }
    .confidence-medium {
        color: #ffc107;
        font-weight: bold;
    }
    .confidence-low {
        color: #dc3545;
        font-weight: bold;
    }
    .agent-badge {
        display: inline-block;
        padding: 0.25rem 0.5rem;
        border-radius: 0.25rem;
        font-size: 0.8rem;
        margin: 0.25rem;
    }
    .agent-router { background-color: #e3f2fd; color: #1976d2; }
    .agent-retrieval { background-color: #f3e5f5; color: #7b1fa2; }
    .agent-synthesis { background-color: #e8f5e9; color: #388e3c; }
</style>
""", unsafe_allow_html=True)


# Initialize session state
if 'conversation_history' not in st.session_state:
    st.session_state.conversation_history = []
if 'query_count' not in st.session_state:
    st.session_state.query_count = 0


def query_backend(query: str, conversation_history: List[Dict] = None):
    """Send query to backend"""
    try:
        response = requests.post(
            f"{API_BASE}/query",
            json={
                "query": query,
                "user_id": "streamlit_user",
                "conversation_history": conversation_history or []
            },
            timeout=60
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error querying backend: {e}")
        return None


def upload_document(file):
    """Upload document to backend"""
    try:
        files = {"file": (file.name, file.getvalue(), "application/pdf")}
        response = requests.post(
            f"{API_BASE}/upload",
            files=files,
            timeout=120
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error uploading document: {e}")
        return None


def get_documents(category=None, page=1, page_size=20):
    """Get documents from backend"""
    try:
        params = {"page": page, "page_size": page_size}
        if category:
            params["category"] = category
        
        response = requests.get(f"{API_BASE}/documents", params=params)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error fetching documents: {e}")
        return None


def get_system_stats():
    """Get system statistics"""
    try:
        response = requests.get(f"{API_BASE}/stats")
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Error fetching stats: {e}")
        return None


def display_confidence(score: float):
    """Display confidence score with color coding"""
    if score >= 0.8:
        return f'<span class="confidence-high">High ({score:.2%})</span>'
    elif score >= 0.6:
        return f'<span class="confidence-medium">Medium ({score:.2%})</span>'
    else:
        return f'<span class="confidence-low">Low ({score:.2%})</span>'


def display_sources(sources: List[Dict]):
    """Display source documents"""
    if not sources:
        return
    
    st.markdown("### 📄 Sources")
    for idx, source in enumerate(sources):
        with st.expander(f"Source {idx+1}: {source['filename']} (Page {source['page']})"):
            st.markdown(f"**Similarity Score:** {source['similarity']:.2%}")
            st.markdown(f"**Page:** {source['page']}")


# Sidebar
with st.sidebar:
    st.image("https://via.placeholder.com/150x50/1f77b4/ffffff?text=DocQA", width='stretch')
    
    st.markdown("## 🎯 Navigation")
    page = st.radio(
        "Select Page",
        ["💬 Ask Questions", "📤 Upload Documents", "📊 Dashboard", "⚙️ System Info"],
        label_visibility="collapsed"
    )
    
    st.markdown("---")
    
    # System health check
    if st.button("🔍 Health Check"):
        with st.spinner("Checking system health..."):
            try:
                response = requests.get(f"{API_BASE}/health")
                if response.ok:
                    health = response.json()
                    st.success(f"Status: {health['status'].upper()}")
                    st.info(f"Database: {'✅' if health['database'] else '❌'}")
                    st.info(f"Embeddings: {'✅' if health['embedding_service'] else '❌'}")
                    st.info(f"Groq: {'✅' if health['groq_service'] else '❌'}")
                else:
                    st.error("Health check failed")
            except:
                st.error("Cannot connect to backend")


# Main content
st.markdown('<div class="main-header">🤖 Intelligent Document Q&A System</div>', unsafe_allow_html=True)

if page == "💬 Ask Questions":
    st.markdown("## Ask Questions About Your Documents")
    st.markdown("The multi-agent system will retrieve relevant documents and generate accurate answers using Groq's ultra-fast inference.")
    
    # Query input
    query = st.text_area(
        "Enter your question:",
        height=100,
        placeholder="e.g., What are the key findings in the latest financial report?"
    )
    
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        submit_btn = st.button("🚀 Ask Question", type="primary", use_container_width=True)
    with col2:
        clear_btn = st.button("🗑️ Clear History", use_container_width=True)
    with col3:
        use_context = st.checkbox("Use conversation context", value=True)
    
    if clear_btn:
        st.session_state.conversation_history = []
        st.session_state.query_count = 0
        st.success("Conversation history cleared!")
        st.rerun()
    
    if submit_btn and query:
        with st.spinner("🔄 Processing query through multi-agent workflow..."):
            # Show agent workflow
            workflow_col = st.container()
            with workflow_col:
                st.markdown("### 🤖 Multi-Agent Workflow")
                agent_cols = st.columns(3)
                
                with agent_cols[0]:
                    st.markdown('<div class="agent-badge agent-router">🔀 Router Agent</div>', unsafe_allow_html=True)
                    st.caption("Analyzing query...")
                
                with agent_cols[1]:
                    st.markdown('<div class="agent-badge agent-retrieval">🔍 Retrieval Agent</div>', unsafe_allow_html=True)
                    st.caption("Searching documents...")
                
                with agent_cols[2]:
                    st.markdown('<div class="agent-badge agent-synthesis">✨ Synthesis Agent</div>', unsafe_allow_html=True)
                    st.caption("Generating answer...")
            
            # Query backend
            conversation = st.session_state.conversation_history if use_context else None
            result = query_backend(query, conversation)
            
            if result and result.get('success'):
                # Add to conversation history
                st.session_state.conversation_history.append({
                    'role': 'user',
                    'content': query
                })
                st.session_state.conversation_history.append({
                    'role': 'assistant',
                    'content': result['answer']
                })
                st.session_state.query_count += 1
                
                # Display answer
                st.markdown("---")
                st.markdown("### 💡 Answer")
                st.markdown(result['answer'])
                
                # Display confidence
                st.markdown("---")
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.markdown(f"**Confidence:** {display_confidence(result['confidence_score'])}", unsafe_allow_html=True)
                with col2:
                    st.markdown(f"**Category:** {result['metadata']['classification']['category']}")
                with col3:
                    st.markdown(f"**Sources Used:** {result['metadata']['num_sources']}")
                
                # Display sources
                if result.get('sources'):
                    display_sources(result['sources'])
                
                # Feedback
                st.markdown("---")
                st.markdown("### 📝 Was this answer helpful?")
                feedback_cols = st.columns(3)
                with feedback_cols[0]:
                    if st.button("👍 Yes"):
                        st.success("Thank you for your feedback!")
                with feedback_cols[1]:
                    if st.button("👎 No"):
                        st.info("We'll work on improving our answers!")
            else:
                st.error("Failed to get answer from backend")
    
    # Display conversation history
    if st.session_state.conversation_history:
        st.markdown("---")
        st.markdown("### 💬 Conversation History")
        for msg in st.session_state.conversation_history[-6:]:  # Last 3 exchanges
            if msg['role'] == 'user':
                st.markdown(f"**You:** {msg['content']}")
            else:
                st.markdown(f"**Assistant:** {msg['content'][:200]}...")

elif page == "📤 Upload Documents":
    st.markdown("## Upload PDF Documents")
    st.markdown("Upload PDF documents to be processed and indexed by the system.")
    
    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type=['pdf'],
        help="Upload a PDF document to add to the knowledge base"
    )
    
    if uploaded_file:
        st.info(f"**File:** {uploaded_file.name} ({uploaded_file.size / 1024:.2f} KB)")
        
        if st.button("📤 Upload and Process", type="primary"):
            with st.spinner("⏳ Processing document... This may take a moment."):
                result = upload_document(uploaded_file)
                
                if result and result.get('success'):
                    st.success("✅ Document processed successfully!")
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Document ID", result['document_id'])
                    with col2:
                        st.metric("Pages", result['page_count'])
                    with col3:
                        st.metric("Chunks", result['chunk_count'])
                    
                    st.info(f"**Category:** {result['category']}")
                    st.info(f"**Processing Time:** {result['processing_time']:.2f}s")
                else:
                    st.error("❌ Document processing failed")

elif page == "📊 Dashboard":
    st.markdown("## System Dashboard")
    
    # Get system stats
    stats_data = get_system_stats()
    
    if stats_data and stats_data.get('success'):
        stats = stats_data['stats']
        
        # Metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Documents", stats['total_documents'])
        with col2:
            st.metric("Processed Documents", stats['processed_documents'])
        with col3:
            st.metric("Total Chunks", stats['total_chunks'])
        with col4:
            st.metric("Total Queries", stats['total_queries'])
        
        st.markdown("---")
        
        # Documents list
        st.markdown("### 📚 Recent Documents")
        docs_data = get_documents()
        
        if docs_data and docs_data.get('success'):
            for doc in docs_data['documents'][:10]:
                with st.expander(f"📄 {doc['filename']}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**Category:** {doc['category'] or 'Uncategorized'}")
                        st.write(f"**Pages:** {doc['page_count']}")
                    with col2:
                        st.write(f"**Status:** {doc['processed']}")
                        st.write(f"**Uploaded:** {doc['upload_date'][:10] if doc['upload_date'] else 'N/A'}")

elif page == "⚙️ System Info":
    st.markdown("## System Information")
    
    try:
        response = requests.get(f"{BACKEND_URL}/info")
        if response.ok:
            info = response.json()
            
            st.markdown("### 🤖 Multi-Agent System")
            for agent in info['components']['agents']:
                st.markdown(f"- {agent}")
            
            st.markdown("### 🛠️ Technologies")
            tech = info['components']['technologies']
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Framework:** {tech['framework']}")
                st.write(f"**Orchestration:** {tech['orchestration']}")
                st.write(f"**LLM:** {tech['llm']}")
            with col2:
                st.write(f"**Embeddings:** {tech['embeddings']}")
                st.write(f"**Database:** {tech['database']}")
                st.write(f"**MCP:** {tech['mcp']}")
            
            st.markdown("### ✨ Capabilities")
            for cap in info['capabilities']:
                st.markdown(f"- {cap}")
    except:
        st.error("Cannot fetch system information")

# Footer
st.markdown("---")
st.markdown(
    '<div style="text-align: center; color: #666;">Powered by Groq, LangChain, LangGraph & PostgreSQL</div>',
    unsafe_allow_html=True
)