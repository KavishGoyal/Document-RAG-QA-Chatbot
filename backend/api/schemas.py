from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime


class QueryRequest(BaseModel):
    """Request schema for query endpoint"""
    query: str = Field(..., min_length=1, description="User's question")
    user_id: Optional[str] = Field(None, description="User identifier")
    conversation_history: Optional[List[Dict]] = Field(
        None,
        description="Previous conversation messages"
    )


class QueryResponse(BaseModel):
    """Response schema for query endpoint"""
    success: bool
    query_id: Optional[int] = None
    answer: Optional[str] = None
    sources: Optional[List[Dict]] = None
    confidence_score: Optional[float] = None
    metadata: Optional[Dict] = None
    error: Optional[str] = None


class DocumentUploadResponse(BaseModel):
    """Response schema for document upload"""
    success: bool
    document_id: Optional[int] = None
    filename: str
    category: Optional[str] = None
    page_count: Optional[int] = None
    chunk_count: Optional[int] = None
    processing_time: Optional[float] = None
    error: Optional[str] = None


class DocumentInfo(BaseModel):
    """Document information schema"""
    id: int
    filename: str
    category: Optional[str] = None
    page_count: Optional[int] = None
    file_size: Optional[int] = None
    processed: str
    upload_date: Optional[datetime] = None
    metadata: Optional[Dict] = None


class DocumentListResponse(BaseModel):
    """Response schema for document list"""
    success: bool
    documents: List[DocumentInfo]
    total: int
    page: int
    page_size: int


class QueryHistoryItem(BaseModel):
    """Query history item schema"""
    id: int
    query_text: str
    category: Optional[str] = None
    answer: Optional[str] = None
    confidence_score: Optional[float] = None
    created_at: Optional[datetime] = None


class QueryHistoryResponse(BaseModel):
    """Response schema for query history"""
    success: bool
    queries: List[QueryHistoryItem]
    total: int


class SystemStatsResponse(BaseModel):
    """Response schema for system statistics"""
    success: bool
    stats: Dict
    timestamp: datetime


class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str
    database: bool
    embedding_service: bool
    groq_service: bool
    timestamp: datetime


class FeedbackRequest(BaseModel):
    """Request schema for query feedback"""
    query_id: int
    feedback: str = Field(..., pattern="^(positive|negative|neutral)$")
    comment: Optional[str] = None


class SearchRequest(BaseModel):
    """Request schema for document search"""
    keyword: str = Field(..., min_length=1)
    category: Optional[str] = None
    limit: int = Field(20, ge=1, le=100)


class SearchResponse(BaseModel):
    """Response schema for document search"""
    success: bool
    results: List[Dict]
    total: int
    error: Optional[str] = None