from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import time
from contextlib import asynccontextmanager

from backend.config import settings
from backend.database.postgres import db_manager
from backend.api.routes import router
from backend.utils.logger import setup_logging

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting Intelligent Document Q&A System...")
    
    try:
        # Initialize database
        db_manager.init_db()
        logger.info("Database initialized successfully")
        
        # Initialize services
        from backend.services.embeddings import embedding_service
        from backend.services.groq_client import groq_client
        
        logger.info(f"Embedding model: {embedding_service.get_model_info()}")
        logger.info(f"Groq model: {groq_client.model_name}")
        
        logger.info("All services initialized successfully")
        
    except Exception as e:
        logger.error(f"Startup error: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")


# Create FastAPI application
app = FastAPI(
    title="Intelligent Document Q&A System",
    description="Multi-agent system for document retrieval and question answering",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request timing middleware
@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    logger.info(f"{request.method} {request.url.path} - {process_time:.3f}s")
    return response


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "detail": str(exc) if settings.log_level == "DEBUG" else None
        }
    )


# Include API routes
app.include_router(router, prefix="/api/v1", tags=["API"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "Intelligent Document Q&A System",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/info")
async def system_info():
    """System information endpoint"""
    return {
        "system": "Intelligent Document Q&A",
        "components": {
            "agents": [
                "IndexingAgent - Document processing and embedding",
                "RouterAgent - Query analysis and routing",
                "RetrievalAgent - Semantic search and retrieval",
                "SynthesisAgent - Answer generation"
            ],
            "technologies": {
                "framework": "FastAPI",
                "orchestration": "LangGraph",
                "llm": f"Groq ({settings.groq_model})",
                "embeddings": settings.embedding_model,
                "database": "PostgreSQL with pgvector",
                "mcp": "Model Context Protocol"
            }
        },
        "capabilities": [
            "Multi-modal document processing",
            "Semantic search with vector similarity",
            "Category-aware retrieval",
            "Conversational context",
            "Real-time inference with Groq"
        ]
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        workers=settings.api_workers,
        reload=True
    )