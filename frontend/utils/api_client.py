"""
API Client utilities for Streamlit frontend
Handles all communication with the backend API
"""

import requests
from typing import Dict, List, Optional, Any
import logging
import os
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


class APIClient:
    """Client for interacting with the backend API"""
    
    def __init__(self, base_url: str = None):
        self.base_url = base_url or os.getenv("BACKEND_URL", "http://localhost:8000")
        self.api_base = f"{self.base_url}/api/v1"
        self.timeout = 60
        
        # Setup session with retry logic
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
    
    def _handle_response(self, response: requests.Response) -> Dict:
        """Handle API response and errors"""
        try:
            response.raise_for_status()
            return response.json()
        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP Error: {e}")
            return {"success": False, "error": str(e)}
        except requests.exceptions.RequestException as e:
            logger.error(f"Request Error: {e}")
            return {"success": False, "error": str(e)}
        except ValueError as e:
            logger.error(f"JSON Decode Error: {e}")
            return {"success": False, "error": "Invalid response format"}
    
    # Query endpoints
    
    def query(
        self,
        query: str,
        user_id: str = None,
        conversation_history: List[Dict] = None
    ) -> Dict:
        """Send a query to the backend"""
        try:
            response = self.session.post(
                f"{self.api_base}/query",
                json={
                    "query": query,
                    "user_id": user_id or "streamlit_user",
                    "conversation_history": conversation_history or []
                },
                timeout=self.timeout
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"Query error: {e}")
            return {"success": False, "error": str(e)}
    
    # Document endpoints
    
    def upload_document(self, file_bytes: bytes, filename: str) -> Dict:
        """Upload a document"""
        try:
            files = {"file": (filename, file_bytes, "application/pdf")}
            response = self.session.post(
                f"{self.api_base}/upload",
                files=files,
                timeout=120
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"Upload error: {e}")
            return {"success": False, "error": str(e)}
    
    def list_documents(
        self,
        category: str = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict:
        """List documents"""
        try:
            params = {"page": page, "page_size": page_size}
            if category:
                params["category"] = category
            
            response = self.session.get(
                f"{self.api_base}/documents",
                params=params,
                timeout=self.timeout
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"List documents error: {e}")
            return {"success": False, "error": str(e)}
    
    def get_document(self, document_id: int) -> Dict:
        """Get document details"""
        try:
            response = self.session.get(
                f"{self.api_base}/documents/{document_id}",
                timeout=self.timeout
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"Get document error: {e}")
            return {"success": False, "error": str(e)}
    
    def delete_document(self, document_id: int) -> Dict:
        """Delete a document"""
        try:
            response = self.session.delete(
                f"{self.api_base}/documents/{document_id}",
                timeout=self.timeout
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"Delete document error: {e}")
            return {"success": False, "error": str(e)}
    
    # Query history endpoints
    
    def get_query_history(
        self,
        user_id: str = None,
        limit: int = 20
    ) -> Dict:
        """Get query history"""
        try:
            params = {"limit": limit}
            if user_id:
                params["user_id"] = user_id
            
            response = self.session.get(
                f"{self.api_base}/query-history",
                params=params,
                timeout=self.timeout
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"Query history error: {e}")
            return {"success": False, "error": str(e)}
    
    # Feedback endpoints
    
    def submit_feedback(
        self,
        query_id: int,
        feedback: str,
        comment: str = None
    ) -> Dict:
        """Submit feedback for a query"""
        try:
            response = self.session.post(
                f"{self.api_base}/feedback",
                json={
                    "query_id": query_id,
                    "feedback": feedback,
                    "comment": comment
                },
                timeout=self.timeout
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"Feedback error: {e}")
            return {"success": False, "error": str(e)}
    
    # Search endpoints
    
    def search_documents(
        self,
        keyword: str,
        category: str = None,
        limit: int = 20
    ) -> Dict:
        """Search documents by keyword"""
        try:
            response = self.session.post(
                f"{self.api_base}/search",
                json={
                    "keyword": keyword,
                    "category": category,
                    "limit": limit
                },
                timeout=self.timeout
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"Search error: {e}")
            return {"success": False, "error": str(e)}
    
    # Statistics endpoints
    
    def get_system_stats(self) -> Dict:
        """Get system statistics"""
        try:
            response = self.session.get(
                f"{self.api_base}/stats",
                timeout=self.timeout
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"Stats error: {e}")
            return {"success": False, "error": str(e)}
    
    def get_categories(self) -> Dict:
        """Get list of categories"""
        try:
            response = self.session.get(
                f"{self.api_base}/categories",
                timeout=self.timeout
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"Categories error: {e}")
            return {"success": False, "error": str(e)}
    
    # Health check
    
    def health_check(self) -> Dict:
        """Check backend health"""
        try:
            response = self.session.get(
                f"{self.api_base}/health",
                timeout=10
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"Health check error: {e}")
            return {"success": False, "error": str(e)}
    
    # System info
    
    def get_system_info(self) -> Dict:
        """Get system information"""
        try:
            response = self.session.get(
                f"{self.base_url}/info",
                timeout=self.timeout
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"System info error: {e}")
            return {"success": False, "error": str(e)}
    
    # MCP endpoints
    
    def get_mcp_tools(self) -> Dict:
        """Get available MCP tools"""
        try:
            response = self.session.get(
                f"{self.api_base}/mcp/tools",
                timeout=self.timeout
            )
            return self._handle_response(response)
        except Exception as e:
            logger.error(f"MCP tools error: {e}")
            return {"success": False, "error": str(e)}


# Global API client instance
api_client = APIClient()