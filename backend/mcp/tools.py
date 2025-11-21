from typing import Dict, List, Any
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class MCPTools:
    """
    Model Context Protocol (MCP) tools for external integrations.
    Provides standardized interfaces for database and API operations.
    """
    
    def __init__(self, db_session):
        self.session = db_session
    
    async def query_database(self, query: str, params: Dict = None) -> List[Dict]:
        """
        Execute a database query
        
        Args:
            query: SQL query string
            params: Query parameters
            
        Returns:
            Query results as list of dictionaries
        """
        try:
            from sqlalchemy import text
            
            result = self.session.execute(text(query), params or {})
            columns = result.keys()
            
            rows = []
            for row in result:
                rows.append(dict(zip(columns, row)))
            
            logger.info(f"MCP: Query executed, returned {len(rows)} rows")
            return rows
            
        except Exception as e:
            logger.error(f"MCP: Database query error: {e}")
            raise
    
    async def get_document_info(self, document_id: int) -> Dict:
        """Get detailed information about a document"""
        try:
            from backend.database.models import Document, DocumentChunk
            
            doc = self.session.query(Document).filter(
                Document.id == document_id
            ).first()
            
            if not doc:
                return {"error": "Document not found"}
            
            chunk_count = self.session.query(DocumentChunk).filter(
                DocumentChunk.document_id == document_id
            ).count()
            
            return {
                "id": doc.id,
                "filename": doc.filename,
                "category": doc.category,
                "page_count": doc.page_count,
                "chunk_count": chunk_count,
                "processed": doc.processed,
                "upload_date": doc.upload_date.isoformat() if doc.upload_date else None,
                "metadata": doc.metadata
            }
            
        except Exception as e:
            logger.error(f"MCP: Error getting document info: {e}")
            raise
    
    async def list_documents(
        self,
        category: str = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Dict]:
        """List documents with optional filtering"""
        try:
            from backend.database.models import Document
            
            query = self.session.query(Document)
            
            if category:
                query = query.filter(Document.category == category)
            
            query = query.order_by(Document.created_at.desc())
            query = query.offset(offset).limit(limit)
            
            docs = query.all()
            
            return [
                {
                    "id": doc.id,
                    "filename": doc.filename,
                    "category": doc.category,
                    "page_count": doc.page_count,
                    "processed": doc.processed,
                    "upload_date": doc.upload_date.isoformat() if doc.upload_date else None
                }
                for doc in docs
            ]
            
        except Exception as e:
            logger.error(f"MCP: Error listing documents: {e}")
            raise
    
    async def get_query_history(
        self,
        user_id: str = None,
        limit: int = 10
    ) -> List[Dict]:
        """Get query history for a user"""
        try:
            from backend.database.models import Query
            
            query = self.session.query(Query)
            
            if user_id:
                query = query.filter(Query.user_id == user_id)
            
            query = query.order_by(Query.created_at.desc()).limit(limit)
            
            queries = query.all()
            
            return [
                {
                    "id": q.id,
                    "query_text": q.query_text,
                    "category": q.category,
                    "confidence_score": q.confidence_score,
                    "created_at": q.created_at.isoformat() if q.created_at else None
                }
                for q in queries
            ]
            
        except Exception as e:
            logger.error(f"MCP: Error getting query history: {e}")
            raise
    
    async def get_system_stats(self) -> Dict:
        """Get system statistics"""
        try:
            from backend.database.models import Document, DocumentChunk, Query
            
            total_docs = self.session.query(Document).count()
            processed_docs = self.session.query(Document).filter(
                Document.processed == 'completed'
            ).count()
            total_chunks = self.session.query(DocumentChunk).count()
            total_queries = self.session.query(Query).count()
            
            return {
                "total_documents": total_docs,
                "processed_documents": processed_docs,
                "total_chunks": total_chunks,
                "total_queries": total_queries,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"MCP: Error getting system stats: {e}")
            raise
    
    async def search_documents_by_keyword(
        self,
        keyword: str,
        category: str = None,
        limit: int = 20
    ) -> List[Dict]:
        """Search documents by keyword (full-text search)"""
        try:
            from backend.database.models import Document, DocumentChunk
            from sqlalchemy import or_, func
            
            query = self.session.query(DocumentChunk).join(Document)
            
            # Simple keyword search (can be enhanced with PostgreSQL full-text search)
            query = query.filter(
                or_(
                    DocumentChunk.content.ilike(f'%{keyword}%'),
                    Document.filename.ilike(f'%{keyword}%')
                )
            )
            
            if category:
                query = query.filter(Document.category == category)
            
            results = query.limit(limit).all()
            
            return [
                {
                    "chunk_id": chunk.id,
                    "document_id": chunk.document_id,
                    "content": chunk.content[:200] + '...' if len(chunk.content) > 200 else chunk.content,
                    "page_number": chunk.page_number
                }
                for chunk in results
            ]
            
        except Exception as e:
            logger.error(f"MCP: Error searching documents: {e}")
            raise
    
    def get_available_tools(self) -> List[Dict]:
        """Return list of available MCP tools"""
        return [
            {
                "name": "query_database",
                "description": "Execute SQL queries on the database",
                "parameters": ["query", "params"]
            },
            {
                "name": "get_document_info",
                "description": "Get detailed document information",
                "parameters": ["document_id"]
            },
            {
                "name": "list_documents",
                "description": "List documents with filtering",
                "parameters": ["category", "limit", "offset"]
            },
            {
                "name": "get_query_history",
                "description": "Get query history for a user",
                "parameters": ["user_id", "limit"]
            },
            {
                "name": "get_system_stats",
                "description": "Get system statistics",
                "parameters": []
            },
            {
                "name": "search_documents_by_keyword",
                "description": "Search documents by keyword",
                "parameters": ["keyword", "category", "limit"]
            }
        ]