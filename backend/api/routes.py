"""
Continuation of API routes - add these to the same routes.py file
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import List, Optional
import logging
from datetime import datetime

from backend.api.schemas import (
    QueryRequest, QueryResponse, DocumentUploadResponse,
    DocumentListResponse, QueryHistoryResponse, SystemStatsResponse,
    HealthCheckResponse, FeedbackRequest, SearchRequest, SearchResponse
)
from backend.database.postgres import db_manager
from backend.database.models import Document, Query
from backend.agents.indexing_agent import IndexingAgent
from backend.graph.workflow import DocumentQAWorkflow
from backend.mcp.tools import MCPTools

logger = logging.getLogger(__name__)

router = APIRouter()


# # Dependency to get database session
# def get_db():
#     return db_manager.get_db()
# CORRECT Dependency function
def get_db():
    """Database session dependency"""
    db = db_manager.SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/query", response_model=QueryResponse)
async def query_documents(
    request: QueryRequest,
    db: Session = Depends(get_db)
):
    """
    Main query endpoint - processes user questions through multi-agent workflow
    """
    try:
        logger.info(f"API: Received query: {request.query[:100]}...")
        
        # Initialize workflow
        workflow = DocumentQAWorkflow(db)
        
        # Execute workflow
        result = workflow.run(
            query_text=request.query,
            user_id=request.user_id,
            conversation_history=request.conversation_history
        )
        
        if result['success']:
            return QueryResponse(
                success=True,
                query_id=result['query_id'],
                answer=result['answer'],
                sources=result['sources'],
                confidence_score=result['confidence_score'],
                metadata=result['metadata']
            )
        else:
            return QueryResponse(
                success=False,
                error=result.get('error', 'Unknown error occurred')
            )
        
    except Exception as e:
        logger.error(f"API: Query error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload and process a PDF document
    """
    try:
        # Validate file type
        if not file.filename.endswith('.pdf'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are supported"
            )
        
        logger.info(f"API: Uploading document: {file.filename}")
        
        # Read file content
        pdf_bytes = await file.read()
        file_size = len(pdf_bytes)
        
        # Process document
        indexing_agent = IndexingAgent(db)
        result = indexing_agent.process_document(
            pdf_bytes=pdf_bytes,
            filename=file.filename,
            file_size=file_size
        )
        
        if result['success']:
            return DocumentUploadResponse(
                success=True,
                document_id=result['document_id'],
                filename=result['filename'],
                category=result['category'],
                page_count=result['page_count'],
                chunk_count=result['chunk_count'],
                processing_time=result['processing_time']
            )
        else:
            return DocumentUploadResponse(
                success=False,
                filename=file.filename,
                error=result.get('error', 'Processing failed')
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"API: Upload error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    category: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db)
):
    """
    List documents with optional filtering and pagination
    """
    try:
        query = db.query(Document)
        
        if category:
            query = query.filter(Document.category == category)
        
        # Get total count
        total = query.count()
        
        # Apply pagination
        offset = (page - 1) * page_size
        documents = query.order_by(
            Document.created_at.desc()
        ).offset(offset).limit(page_size).all()
        
        return DocumentListResponse(
            success=True,
            documents=[
                {
                    'id': doc.id,
                    'filename': doc.filename,
                    'category': doc.category,
                    'page_count': doc.page_count,
                    'file_size': doc.file_size,
                    'processed': doc.processed,
                    'upload_date': doc.upload_date,
                    'metadata': dict(doc.metadata) if isinstance(doc.metadata, dict) else None
                }
                for doc in documents
            ],
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        logger.error(f"API: List documents error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/documents/{document_id}")
async def get_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific document
    """
    try:
        mcp_tools = MCPTools(db)
        result = await mcp_tools.get_document_info(document_id)
        
        if 'error' in result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=result['error']
            )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"API: Get document error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    """
    Delete a document and its associated chunks
    """
    try:
        from backend.database.vector_store import VectorStore
        
        document = db.query(Document).filter(Document.id == document_id).first()
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )
        
        # Delete chunks
        vector_store = VectorStore(db)
        vector_store.delete_document_embeddings(document_id)
        
        # Delete document
        db.delete(document)
        db.commit()
        
        return {"success": True, "message": "Document deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"API: Delete document error: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.get("/query-history", response_model=QueryHistoryResponse)
async def get_query_history(
    user_id: Optional[str] = None,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    Get query history for a user
    """
    try:
        query = db.query(Query)
        
        if user_id:
            query = query.filter(Query.user_id == user_id)
        
        total = query.count()
        queries = query.order_by(Query.created_at.desc()).limit(limit).all()
        
        return QueryHistoryResponse(
            success=True,
            queries=[
                {
                    'id': q.id,
                    'query_text': q.query_text,
                    'category': q.category,
                    'answer': q.answer,
                    'confidence_score': q.confidence_score,
                    'created_at': q.created_at
                }
                for q in queries
            ],
            total=total
        )
        
    except Exception as e:
        logger.error(f"API: Query history error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/feedback")
async def submit_feedback(
    request: FeedbackRequest,
    db: Session = Depends(get_db)
):
    """
    Submit feedback for a query
    """
    try:
        query = db.query(Query).filter(Query.id == request.query_id).first()
        
        if not query:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Query not found"
            )
        
        query.feedback = request.feedback
        if request.comment:
            query.metadata = query.metadata or {}
            query.metadata['feedback_comment'] = request.comment
        
        db.commit()
        
        return {"success": True, "message": "Feedback submitted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"API: Feedback error: {e}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/search", response_model=SearchResponse)
async def search_documents(
    request: SearchRequest,
    db: Session = Depends(get_db)
):
    """
    Search documents by keyword
    """
    try:
        mcp_tools = MCPTools(db)
        results = await mcp_tools.search_documents_by_keyword(
            keyword=request.keyword,
            category=request.category,
            limit=request.limit
        )
        
        return SearchResponse(
            success=True,
            results=results,
            total=len(results)
        )
        
    except Exception as e:
        logger.error(f"API: Search error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/stats", response_model=SystemStatsResponse)
async def get_system_stats(db: Session = Depends(get_db)):
    """
    Get system statistics
    """
    try:
        mcp_tools = MCPTools(db)
        stats = await mcp_tools.get_system_stats()
        
        return SystemStatsResponse(
            success=True,
            stats=stats,
            timestamp=datetime.utcnow()
        )
        
    except Exception as e:
        logger.error(f"API: Stats error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/health", response_model=HealthCheckResponse)
async def health_check(db: Session = Depends(get_db)):
    """
    Health check endpoint
    """
    try:
        # Check database
        db_healthy = db_manager.health_check()
        
        # Check embedding service
        from backend.services.embeddings import embedding_service
        embedding_healthy = embedding_service.model is not None
        
        # Check Groq service
        from backend.services.groq_client import groq_client
        groq_healthy = groq_client.llm is not None
        
        overall_status = "healthy" if all([
            db_healthy, embedding_healthy, groq_healthy
        ]) else "unhealthy"
        
        return HealthCheckResponse(
            status=overall_status,
            database=db_healthy,
            embedding_service=embedding_healthy,
            groq_service=groq_healthy,
            timestamp=datetime.utcnow()
        )
        
    except Exception as e:
        logger.error(f"API: Health check error: {e}")
        return HealthCheckResponse(
            status="unhealthy",
            database=False,
            embedding_service=False,
            groq_service=False,
            timestamp=datetime.utcnow()
        )


@router.get("/categories")
async def get_categories(db: Session = Depends(get_db)):
    """
    Get list of document categories
    """
    try:
        from sqlalchemy import func
        
        categories = db.query(
            Document.category,
            func.count(Document.id).label('count')
        ).group_by(Document.category).all()
        
        return {
            "success": True,
            "categories": [
                {"name": cat, "count": count}
                for cat, count in categories
                if cat is not None
            ]
        }
        
    except Exception as e:
        logger.error(f"API: Get categories error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/mcp/tools")
async def get_mcp_tools(db: Session = Depends(get_db)):
    """
    Get list of available MCP tools
    """
    try:
        mcp_tools = MCPTools(db)
        tools = mcp_tools.get_available_tools()
        
        return {
            "success": True,
            "tools": tools
        }
        
    except Exception as e:
        logger.error(f"API: Get MCP tools error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )