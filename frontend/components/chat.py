"""
Chat component for Streamlit frontend
Provides interactive chat interface with message history
"""

import streamlit as st
from typing import List, Dict, Optional
from datetime import datetime


class ChatComponent:
    """Enhanced chat component with rich features"""
    
    def __init__(self):
        self.initialize_session_state()
    
    @staticmethod
    def initialize_session_state():
        """Initialize chat-related session state"""
        if 'messages' not in st.session_state:
            st.session_state.messages = []
        if 'query_results' not in st.session_state:
            st.session_state.query_results = []
    
    def display_message(
        self,
        role: str,
        content: str,
        metadata: Optional[Dict] = None,
        avatar: Optional[str] = None
    ):
        """
        Display a single chat message
        
        Args:
            role: 'user' or 'assistant'
            content: Message content
            metadata: Optional metadata (sources, confidence, etc.)
            avatar: Optional avatar emoji or icon
        """
        # Set default avatars
        if avatar is None:
            avatar = "👤" if role == "user" else "🤖"
        
        # Create message container
        with st.container():
            col1, col2 = st.columns([1, 15])
            
            with col1:
                st.markdown(f"<div style='font-size: 2rem;'>{avatar}</div>", 
                           unsafe_allow_html=True)
            
            with col2:
                # Display role
                role_label = "You" if role == "user" else "Assistant"
                st.markdown(f"**{role_label}**")
                
                # Display content
                st.markdown(content)
                
                # Display metadata if available
                if metadata and role == "assistant":
                    self._display_metadata(metadata)
            
            st.markdown("---")
    
    def _display_metadata(self, metadata: Dict):
        """Display message metadata"""
        if not metadata:
            return
        
        # Confidence score
        if 'confidence_score' in metadata:
            confidence = metadata['confidence_score']
            color = self._get_confidence_color(confidence)
            st.markdown(
                f"<span style='color: {color}; font-weight: bold;'>"
                f"Confidence: {confidence:.0%}</span>",
                unsafe_allow_html=True
            )
        
        # Category
        if 'classification' in metadata and 'category' in metadata['classification']:
            category = metadata['classification']['category']
            st.caption(f"📂 Category: {category}")
        
        # Number of sources
        if 'num_sources' in metadata:
            st.caption(f"📄 Sources: {metadata['num_sources']}")
    
    @staticmethod
    def _get_confidence_color(score: float) -> str:
        """Get color based on confidence score"""
        if score >= 0.8:
            return "#28a745"  # Green
        elif score >= 0.6:
            return "#ffc107"  # Yellow
        else:
            return "#dc3545"  # Red
    
    def display_sources(self, sources: List[Dict]):
        """Display source documents"""
        if not sources:
            return
        
        st.markdown("### 📚 Sources")
        
        for idx, source in enumerate(sources):
            with st.expander(
                f"📄 Source {idx+1}: {source['filename']} "
                f"(Page {source['page']}, Similarity: {source['similarity']:.0%})"
            ):
                st.markdown(f"**Filename:** {source['filename']}")
                st.markdown(f"**Page:** {source['page']}")
                st.markdown(f"**Relevance:** {source['similarity']:.2%}")
    
    def display_conversation(self, messages: List[Dict]):
        """Display entire conversation history"""
        for message in messages:
            self.display_message(
                role=message['role'],
                content=message['content'],
                metadata=message.get('metadata')
            )
    
    def render_chat_input(self, placeholder: str = "Ask a question...") -> Optional[str]:
        """Render chat input field"""
        return st.chat_input(placeholder)
    
    def add_message(
        self,
        role: str,
        content: str,
        metadata: Optional[Dict] = None
    ):
        """Add message to session state"""
        message = {
            'role': role,
            'content': content,
            'timestamp': datetime.now().isoformat()
        }
        
        if metadata:
            message['metadata'] = metadata
        
        st.session_state.messages.append(message)
    
    def clear_history(self):
        """Clear conversation history"""
        st.session_state.messages = []
        st.session_state.query_results = []
    
    def export_conversation(self) -> str:
        """Export conversation as text"""
        export_text = "# Conversation Export\n\n"
        export_text += f"Exported on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        
        for message in st.session_state.messages:
            role = "User" if message['role'] == 'user' else "Assistant"
            export_text += f"## {role}\n{message['content']}\n\n"
        
        return export_text
    
    def render_feedback_buttons(self, query_id: int) -> Optional[str]:
        """Render feedback buttons for a response"""
        col1, col2, col3 = st.columns(3)
        
        feedback = None
        with col1:
            if st.button("👍 Helpful", key=f"helpful_{query_id}"):
                feedback = "positive"
        
        with col2:
            if st.button("👎 Not Helpful", key=f"not_helpful_{query_id}"):
                feedback = "negative"
        
        with col3:
            if st.button("🤷 Neutral", key=f"neutral_{query_id}"):
                feedback = "neutral"
        
        return feedback
    
    def render_agent_workflow(self, show_details: bool = False):
        """Display multi-agent workflow status"""
        st.markdown("### 🤖 Multi-Agent Workflow")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown("""
            <div style='text-align: center; padding: 1rem; background-color: #e3f2fd; border-radius: 0.5rem;'>
                <div style='font-size: 2rem;'>🔀</div>
                <div style='font-weight: bold;'>Router</div>
                <div style='font-size: 0.8rem; color: #666;'>Analyzing query</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown("""
            <div style='text-align: center; padding: 1rem; background-color: #f3e5f5; border-radius: 0.5rem;'>
                <div style='font-size: 2rem;'>🔍</div>
                <div style='font-weight: bold;'>Retrieval</div>
                <div style='font-size: 0.8rem; color: #666;'>Finding documents</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown("""
            <div style='text-align: center; padding: 1rem; background-color: #e8f5e9; border-radius: 0.5rem;'>
                <div style='font-size: 2rem;'>✨</div>
                <div style='font-weight: bold;'>Synthesis</div>
                <div style='font-size: 0.8rem; color: #666;'>Generating answer</div>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            st.markdown("""
            <div style='text-align: center; padding: 1rem; background-color: #fff3e0; border-radius: 0.5rem;'>
                <div style='font-size: 2rem;'>⚡</div>
                <div style='font-weight: bold;'>Groq</div>
                <div style='font-size: 0.8rem; color: #666;'>Ultra-fast inference</div>
            </div>
            """, unsafe_allow_html=True)
    
    def render_conversation_stats(self):
        """Display conversation statistics"""
        if not st.session_state.messages:
            return
        
        st.markdown("### 📊 Conversation Stats")
        
        col1, col2, col3 = st.columns(3)
        
        total_messages = len(st.session_state.messages)
        user_messages = sum(1 for m in st.session_state.messages if m['role'] == 'user')
        assistant_messages = sum(1 for m in st.session_state.messages if m['role'] == 'assistant')
        
        with col1:
            st.metric("Total Messages", total_messages)
        
        with col2:
            st.metric("Your Questions", user_messages)
        
        with col3:
            st.metric("Responses", assistant_messages)


# Global chat component instance
chat_component = ChatComponent()