"""
Upload component for document management
Provides drag-and-drop upload interface with progress tracking
"""

import streamlit as st
from typing import List, Dict, Optional
import time


class UploadComponent:
    """Document upload component with advanced features"""
    
    def __init__(self):
        self.supported_formats = ['.pdf']
        self.max_file_size_mb = 50
    
    def render_upload_area(
        self,
        multiple: bool = False,
        accept_multiple_files: bool = False
    ):
        """Render file upload area"""
        st.markdown("""
        <div style='text-align: center; padding: 2rem; 
                    border: 2px dashed #ccc; border-radius: 10px;
                    background-color: #f8f9fa;'>
            <h3>📤 Upload Documents</h3>
            <p>Drag and drop your PDF files here or click to browse</p>
            <p style='color: #666; font-size: 0.9rem;'>
                Supported: PDF | Max size: {self.max_file_size_mb}MB
            </p>
        </div>
        """.format(self=self), unsafe_allow_html=True)
        
        st.markdown("")  # Spacer
        
        uploaded_files = st.file_uploader(
            "Choose files",
            type=['pdf'],
            accept_multiple_files=accept_multiple_files,
            label_visibility="collapsed"
        )
        
        return uploaded_files
    
    def validate_file(self, file) -> tuple[bool, Optional[str]]:
        """
        Validate uploaded file
        
        Returns:
            (is_valid, error_message)
        """
        # Check file extension
        if not file.name.lower().endswith('.pdf'):
            return False, "Only PDF files are supported"
        
        # Check file size
        file_size_mb = len(file.getvalue()) / (1024 * 1024)
        if file_size_mb > self.max_file_size_mb:
            return False, f"File size exceeds {self.max_file_size_mb}MB limit"
        
        return True, None
    
    def display_file_info(self, file):
        """Display file information"""
        file_size = len(file.getvalue()) / 1024  # KB
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown(f"**📄 {file.name}**")
        
        with col2:
            if file_size < 1024:
                st.caption(f"{file_size:.2f} KB")
            else:
                st.caption(f"{file_size/1024:.2f} MB")
    
    def render_processing_status(
        self,
        status: str,
        progress: float = 0.0,
        details: Optional[Dict] = None
    ):
        """
        Display processing status
        
        Args:
            status: 'uploading', 'processing', 'completed', 'error'
            progress: Progress value (0.0 to 1.0)
            details: Additional details to display
        """
        if status == 'uploading':
            st.info("⏳ Uploading file...")
            st.progress(progress)
        
        elif status == 'processing':
            st.info("🔄 Processing document...")
            with st.spinner("Extracting text, generating embeddings..."):
                st.progress(progress)
        
        elif status == 'completed':
            st.success("✅ Document processed successfully!")
            
            if details:
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Document ID", details.get('document_id', 'N/A'))
                
                with col2:
                    st.metric("Pages", details.get('page_count', 'N/A'))
                
                with col3:
                    st.metric("Chunks", details.get('chunk_count', 'N/A'))
                
                with col4:
                    st.metric("Category", details.get('category', 'Unknown'))
                
                if 'processing_time' in details:
                    st.caption(f"⏱️ Processed in {details['processing_time']:.2f}s")
        
        elif status == 'error':
            st.error("❌ Error processing document")
            if details and 'error' in details:
                st.error(details['error'])
    
    def render_batch_upload(self):
        """Render batch upload interface"""
        st.markdown("### 📚 Batch Upload")
        st.info("Upload multiple PDF documents at once")
        
        uploaded_files = st.file_uploader(
            "Choose PDF files",
            type=['pdf'],
            accept_multiple_files=True
        )
        
        if uploaded_files:
            st.markdown(f"**{len(uploaded_files)} files selected**")
            
            # Display file list
            with st.expander("View selected files"):
                for idx, file in enumerate(uploaded_files):
                    col1, col2, col3 = st.columns([1, 3, 1])
                    with col1:
                        st.markdown(f"**{idx+1}.**")
                    with col2:
                        st.markdown(file.name)
                    with col3:
                        file_size_mb = len(file.getvalue()) / (1024 * 1024)
                        st.caption(f"{file_size_mb:.2f} MB")
            
            return uploaded_files
        
        return None
    
    def render_upload_history(self, uploads: List[Dict]):
        """Display upload history"""
        if not uploads:
            st.info("No upload history available")
            return
        
        st.markdown("### 📜 Recent Uploads")
        
        for upload in uploads[:10]:  # Show last 10
            with st.expander(
                f"📄 {upload['filename']} - {upload['timestamp']}"
            ):
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown(f"**Status:** {upload['status']}")
                    st.markdown(f"**Category:** {upload.get('category', 'Unknown')}")
                
                with col2:
                    st.markdown(f"**Pages:** {upload.get('page_count', 'N/A')}")
                    st.markdown(f"**Chunks:** {upload.get('chunk_count', 'N/A')}")
    
    def render_upload_guidelines(self):
        """Display upload guidelines and tips"""
        with st.expander("📖 Upload Guidelines"):
            st.markdown("""
            ### Document Upload Guidelines
            
            **Supported Formats:**
            - PDF documents only
            
            **File Size:**
            - Maximum: 50MB per file
            - Recommended: Under 20MB for faster processing
            
            **Best Practices:**
            - ✅ Use clear, searchable PDFs (not scanned images)
            - ✅ Ensure documents have selectable text
            - ✅ Remove password protection before uploading
            - ✅ Use descriptive filenames
            
            **Processing Time:**
            - Small documents (< 10 pages): ~5-10 seconds
            - Medium documents (10-50 pages): ~15-30 seconds
            - Large documents (> 50 pages): ~30-60 seconds
            
            **What Happens After Upload:**
            1. Text extraction from PDF
            2. Document chunking for optimal retrieval
            3. Embedding generation for semantic search
            4. Indexing in vector database
            5. Category auto-detection
            """)
    
    def render_upload_stats(self, stats: Dict):
        """Display upload statistics"""
        st.markdown("### 📊 Upload Statistics")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Total Uploads",
                stats.get('total_uploads', 0)
            )
        
        with col2:
            st.metric(
                "Successful",
                stats.get('successful', 0)
            )
        
        with col3:
            st.metric(
                "Failed",
                stats.get('failed', 0)
            )
        
        with col4:
            success_rate = 0
            if stats.get('total_uploads', 0) > 0:
                success_rate = (stats.get('successful', 0) / stats['total_uploads']) * 100
            st.metric(
                "Success Rate",
                f"{success_rate:.1f}%"
            )
    
    def render_drag_drop_area(self):
        """Render enhanced drag and drop area"""
        st.markdown("""
        <div style='
            border: 3px dashed #4CAF50;
            border-radius: 15px;
            padding: 3rem;
            text-align: center;
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            margin: 2rem 0;
            transition: all 0.3s ease;
        '>
            <div style='font-size: 4rem; margin-bottom: 1rem;'>📁</div>
            <h2 style='color: #333; margin-bottom: 0.5rem;'>Drop your PDF files here</h2>
            <p style='color: #666; font-size: 1.1rem;'>or click to browse</p>
            <p style='color: #999; font-size: 0.9rem; margin-top: 1rem;'>
                Supports: PDF • Max size: 50MB
            </p>
        </div>
        """, unsafe_allow_html=True)


# Global upload component instance
upload_component = UploadComponent()