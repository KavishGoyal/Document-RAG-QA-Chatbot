from sqlalchemy import Column, Integer, String, Text, DateTime, Float, JSON, LargeBinary
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
from datetime import datetime

Base = declarative_base()


class Document(Base):
    """Document metadata table"""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(500), nullable=False)
    file_path = Column(String(1000))
    content_type = Column(String(100))
    file_size = Column(Integer)
    page_count = Column(Integer)
    category = Column(String(100))  # legal, finance, science, etc.
    meta_data = Column('metadata', JSON)
    upload_date = Column(DateTime(timezone=True), server_default=func.now())
    processed = Column(String(20), default="pending")  # pending, processing, completed, failed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class DocumentChunk(Base):
    """Document chunks with embeddings"""
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    document_id = Column(Integer, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    page_number = Column(Integer)
    embedding = Column(Vector(384))  # Dimension matches embedding model
    meta_data = Column('metadata',JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Query(Base):
    """Query history table"""
    __tablename__ = "queries"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(100))
    query_text = Column(Text, nullable=False)
    query_embedding = Column(Vector(384))
    category = Column(String(100))
    retrieved_doc_ids = Column(JSON)
    answer = Column(Text)
    confidence_score = Column(Float)
    response_time = Column(Float)
    feedback = Column(String(20))  # positive, negative, neutral
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AgentLog(Base):
    """Agent execution logs"""
    __tablename__ = "agent_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    query_id = Column(Integer)
    agent_name = Column(String(100), nullable=False)
    action = Column(String(200))
    input_data = Column(JSON)
    output_data = Column(JSON)
    execution_time = Column(Float)
    status = Column(String(20))  # success, error, retry
    error_message = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())