"""
Prometheus metrics for monitoring the document Q&A system
"""

from prometheus_client import Counter, Histogram, Gauge, Info
import logging
from functools import wraps
import time

logger = logging.getLogger(__name__)

# System Info
system_info = Info('document_qa_system', 'Document Q&A System Information')
system_info.info({
    'version': '1.0.0',
    'python_version': '3.11',
    'framework': 'FastAPI'
})

# Request Metrics
http_requests_total = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

http_request_duration_seconds = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint']
)

# Document Processing Metrics
documents_processed_total = Counter(
    'documents_processed_total',
    'Total documents processed',
    ['status', 'category']
)

document_processing_duration_seconds = Histogram(
    'document_processing_duration_seconds',
    'Document processing time',
    ['category']
)

document_pages_total = Counter(
    'document_pages_total',
    'Total pages processed',
    ['category']
)

document_chunks_total = Counter(
    'document_chunks_total',
    'Total chunks created',
    ['category']
)

# Query Metrics
queries_total = Counter(
    'queries_total',
    'Total queries processed',
    ['category', 'status']
)

query_duration_seconds = Histogram(
    'query_duration_seconds',
    'Query processing time',
    ['category']
)

query_confidence_score = Histogram(
    'query_confidence_score',
    'Query confidence scores',
    ['category'],
    buckets=[0.0, 0.2, 0.4, 0.6, 0.8, 0.9, 0.95, 1.0]
)

retrieved_documents_count = Histogram(
    'retrieved_documents_count',
    'Number of documents retrieved per query',
    buckets=[0, 1, 2, 3, 5, 10, 20]
)

# Agent Metrics
agent_executions_total = Counter(
    'agent_executions_total',
    'Total agent executions',
    ['agent_name', 'status']
)

agent_execution_duration_seconds = Histogram(
    'agent_execution_duration_seconds',
    'Agent execution time',
    ['agent_name']
)

# Embedding Metrics
embeddings_generated_total = Counter(
    'embeddings_generated_total',
    'Total embeddings generated',
    ['type']  # query or document
)

embedding_generation_duration_seconds = Histogram(
    'embedding_generation_duration_seconds',
    'Embedding generation time',
    ['batch_size']
)

# Database Metrics
database_queries_total = Counter(
    'database_queries_total',
    'Total database queries',
    ['operation', 'status']
)

database_query_duration_seconds = Histogram(
    'database_query_duration_seconds',
    'Database query execution time',
    ['operation']
)

vector_search_duration_seconds = Histogram(
    'vector_search_duration_seconds',
    'Vector similarity search time'
)

# System Resource Metrics
active_documents = Gauge(
    'active_documents',
    'Number of active documents in the system'
)

active_chunks = Gauge(
    'active_chunks',
    'Number of active chunks in the system'
)

total_queries_processed = Gauge(
    'total_queries_processed',
    'Total number of queries processed'
)

# Groq API Metrics
groq_api_calls_total = Counter(
    'groq_api_calls_total',
    'Total Groq API calls',
    ['status']
)

groq_api_duration_seconds = Histogram(
    'groq_api_duration_seconds',
    'Groq API call duration'
)

groq_api_tokens_used = Counter(
    'groq_api_tokens_used',
    'Total tokens used by Groq API',
    ['type']  # input or output
)

# Cache Metrics
cache_hits_total = Counter(
    'cache_hits_total',
    'Total cache hits',
    ['cache_type']
)

cache_misses_total = Counter(
    'cache_misses_total',
    'Total cache misses',
    ['cache_type']
)

# Error Metrics
errors_total = Counter(
    'errors_total',
    'Total errors',
    ['component', 'error_type']
)


# Decorator functions for automatic metric tracking

def track_query_metrics(category: str = 'unknown'):
    """Decorator to track query metrics"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            status = 'success'
            
            try:
                result = func(*args, **kwargs)
                
                # Track confidence if available
                if isinstance(result, dict) and 'confidence_score' in result:
                    query_confidence_score.labels(category=category).observe(
                        result['confidence_score']
                    )
                
                return result
                
            except Exception as e:
                status = 'error'
                errors_total.labels(
                    component='query_processing',
                    error_type=type(e).__name__
                ).inc()
                raise
                
            finally:
                duration = time.time() - start_time
                query_duration_seconds.labels(category=category).observe(duration)
                queries_total.labels(category=category, status=status).inc()
        
        return wrapper
    return decorator


def track_document_processing(category: str = 'unknown'):
    """Decorator to track document processing metrics"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            status = 'success'
            
            try:
                result = func(*args, **kwargs)
                
                # Track pages and chunks if available
                if isinstance(result, dict):
                    if 'page_count' in result:
                        document_pages_total.labels(category=category).inc(
                            result['page_count']
                        )
                    if 'chunk_count' in result:
                        document_chunks_total.labels(category=category).inc(
                            result['chunk_count']
                        )
                
                return result
                
            except Exception as e:
                status = 'error'
                errors_total.labels(
                    component='document_processing',
                    error_type=type(e).__name__
                ).inc()
                raise
                
            finally:
                duration = time.time() - start_time
                document_processing_duration_seconds.labels(
                    category=category
                ).observe(duration)
                documents_processed_total.labels(
                    status=status,
                    category=category
                ).inc()
        
        return wrapper
    return decorator


def track_agent_execution(agent_name: str):
    """Decorator to track agent execution metrics"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            status = 'success'
            
            try:
                result = func(*args, **kwargs)
                return result
                
            except Exception as e:
                status = 'error'
                errors_total.labels(
                    component=agent_name,
                    error_type=type(e).__name__
                ).inc()
                raise
                
            finally:
                duration = time.time() - start_time
                agent_execution_duration_seconds.labels(
                    agent_name=agent_name
                ).observe(duration)
                agent_executions_total.labels(
                    agent_name=agent_name,
                    status=status
                ).inc()
        
        return wrapper
    return decorator


def track_database_operation(operation: str):
    """Decorator to track database operations"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            status = 'success'
            
            try:
                result = func(*args, **kwargs)
                return result
                
            except Exception as e:
                status = 'error'
                raise
                
            finally:
                duration = time.time() - start_time
                database_query_duration_seconds.labels(
                    operation=operation
                ).observe(duration)
                database_queries_total.labels(
                    operation=operation,
                    status=status
                ).inc()
        
        return wrapper
    return decorator


def update_system_gauges(db_session):
    """Update system-wide gauge metrics"""
    try:
        from backend.database.models import Document, DocumentChunk, Query
        
        # Update document and chunk counts
        doc_count = db_session.query(Document).filter(
            Document.processed == 'completed'
        ).count()
        active_documents.set(doc_count)
        
        chunk_count = db_session.query(DocumentChunk).count()
        active_chunks.set(chunk_count)
        
        query_count = db_session.query(Query).count()
        total_queries_processed.set(query_count)
        
    except Exception as e:
        logger.error(f"Error updating system gauges: {e}")


# Metrics collection functions

def get_metrics_summary(db_session) -> dict:
    """Get a summary of current metrics"""
    from backend.database.models import Document, Query
    
    try:
        total_docs = db_session.query(Document).count()
        processed_docs = db_session.query(Document).filter(
            Document.processed == 'completed'
        ).count()
        pending_docs = db_session.query(Document).filter(
            Document.processed == 'pending'
        ).count()
        failed_docs = db_session.query(Document).filter(
            Document.processed == 'failed'
        ).count()
        
        total_queries = db_session.query(Query).count()
        
        return {
            'documents': {
                'total': total_docs,
                'processed': processed_docs,
                'pending': pending_docs,
                'failed': failed_docs
            },
            'queries': {
                'total': total_queries
            },
            'timestamp': time.time()
        }
        
    except Exception as e:
        logger.error(f"Error getting metrics summary: {e}")
        return {}


# Initialize metrics endpoint for FastAPI
def setup_metrics_endpoint(app):
    """
    Setup Prometheus metrics endpoint for FastAPI
    
    Usage:
        from prometheus_client import make_asgi_app
        metrics_app = make_asgi_app()
        app.mount("/metrics", metrics_app)
    """
    try:
        from prometheus_client import make_asgi_app
        metrics_app = make_asgi_app()
        app.mount("/metrics", metrics_app)
        logger.info("Metrics endpoint enabled at /metrics")
    except Exception as e:
        logger.error(f"Failed to setup metrics endpoint: {e}")