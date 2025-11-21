# 🤖 Intelligent Document Q&A System

A production-ready multi-agent AI system for intelligent document retrieval and question answering, powered by Groq's ultra-fast inference, LangChain, LangGraph, and PostgreSQL with pgvector.

## 🌟 Features

### Multi-Agent Architecture
- **Indexing Agent**: Processes PDFs, extracts text, generates embeddings, and stores in vector database
- **Router Agent**: Analyzes queries, classifies intent/category, determines optimal retrieval strategy
- **Retrieval Agent**: Performs semantic search using vector similarity with pgvector
- **Synthesis Agent**: Generates comprehensive answers using Groq's LLMs with ultra-fast inference

### Key Capabilities
- ✅ Real-time document processing and indexing
- ✅ Semantic search with vector embeddings
- ✅ Category-aware document retrieval (legal, finance, science, medical, technical, business)
- ✅ Conversation context awareness
- ✅ Source attribution and confidence scoring
- ✅ MCP (Model Context Protocol) integration
- ✅ Multi-modal support (text, metadata)
- ✅ Production-ready with Docker deployment
- ✅ Interactive Streamlit frontend
- ✅ RESTful API with FastAPI

## 🛠️ Technology Stack

- **Framework**: FastAPI (Backend), Streamlit (Frontend)
- **AI Orchestration**: LangChain, LangGraph
- **LLM**: Groq API (llama-3.3-70b-versatile)
- **Embeddings**: Sentence Transformers (all-MiniLM-L6-v2)
- **Database**: PostgreSQL 16 with pgvector extension
- **Caching**: Redis
- **PDF Processing**: PyMuPDF, pdfplumber
- **Containerization**: Docker, Docker Compose

## 📋 Prerequisites

- Python 3.11+
- Docker and Docker Compose
- Groq API Key ([Get it here](https://groq.com))
- 8GB RAM minimum (16GB recommended)
- 10GB disk space

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd intelligent-doc-qa-system
```

### 2. Set Up Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and add your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
POSTGRES_PASSWORD=your_secure_password
```

### 3. Start with Docker Compose (Recommended)

```bash
cd docker
docker-compose up -d
```

This will start:
- PostgreSQL with pgvector (port 5432)
- Redis (port 6379)
- Backend API (port 8000)
- Streamlit Frontend (port 8501)

### 4. Verify Installation

Check if all services are running:

```bash
docker-compose ps
```

Access the services:
- **Frontend**: http://localhost:8501
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

### 5. Initialize Database (First Time Only)

The database is automatically initialized on first startup. To verify:

```bash
docker-compose exec backend python -c "from backend.database.postgres import db_manager; db_manager.health_check()"
```

## 💻 Manual Installation (Without Docker)

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up PostgreSQL

Install PostgreSQL 16 and pgvector extension:

```bash
# On Ubuntu/Debian
sudo apt-get install postgresql-16 postgresql-16-pgvector

# On macOS with Homebrew
brew install postgresql@16
```

Create database:

```bash
psql -U postgres
CREATE DATABASE document_qa;
\c document_qa
CREATE EXTENSION vector;
\q
```

Run initialization script:

```bash
psql -U postgres -d document_qa -f scripts/init_db.sql
```

### 3. Start Redis

```bash
redis-server
```

### 4. Start Backend

```bash
cd backend
python main.py
```

### 5. Start Frontend

```bash
cd frontend
streamlit run app.py
```

## 📚 Usage Guide

### Uploading Documents

1. Navigate to the **Upload Documents** page
2. Select a PDF file
3. Click **Upload and Process**
4. Wait for processing to complete
5. Document will be automatically indexed with embeddings

### Asking Questions

1. Go to **Ask Questions** page
2. Type your question in the text area
3. Click **Ask Question**
4. The multi-agent workflow will:
   - Route and classify your query
   - Retrieve relevant document chunks
   - Synthesize a comprehensive answer
5. View sources and confidence scores

### Viewing Dashboard

1. Access **Dashboard** page
2. View system statistics
3. Browse indexed documents
4. Monitor query history

## 🔌 API Endpoints

### Query Endpoint

```bash
POST /api/v1/query
Content-Type: application/json

{
  "query": "What are the key findings in the financial report?",
  "user_id": "user123",
  "conversation_history": []
}
```

### Upload Document

```bash
POST /api/v1/upload
Content-Type: multipart/form-data

file=@document.pdf
```

### List Documents

```bash
GET /api/v1/documents?category=finance&page=1&page_size=20
```

### Get System Stats

```bash
GET /api/v1/stats
```

### Health Check

```bash
GET /api/v1/health
```

## 🏗️ Architecture

```
┌─────────────────┐
│   Streamlit UI  │
│   (Frontend)    │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│          FastAPI Backend                │
│                                          │
│  ┌────────────────────────────────────┐ │
│  │     LangGraph Workflow             │ │
│  │                                    │ │
│  │  ┌──────────┐  ┌──────────────┐  │ │
│  │  │  Router  │→ │  Retrieval   │  │ │
│  │  │  Agent   │  │    Agent     │  │ │
│  │  └──────────┘  └──────┬───────┘  │ │
│  │                       │           │ │
│  │                       ▼           │ │
│  │              ┌──────────────┐    │ │
│  │              │  Synthesis   │    │ │
│  │              │    Agent     │    │ │
│  │              └──────────────┘    │ │
│  └────────────────────────────────────┘ │
│                                          │
│  ┌─────────┐  ┌──────────┐             │
│  │  Groq   │  │Embeddings│             │
│  │   API   │  │ Service  │             │
│  └─────────┘  └──────────┘             │
└──────────────────┬──────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────┐
│    PostgreSQL + pgvector                 │
│    (Vector Store & Metadata)             │
└──────────────────────────────────────────┘
```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Groq API key | Required |
| `GROQ_MODEL` | Groq model name | llama-3.3-70b-versatile |
| `POSTGRES_HOST` | PostgreSQL host | localhost |
| `POSTGRES_PORT` | PostgreSQL port | 5432 |
| `POSTGRES_DB` | Database name | document_qa |
| `EMBEDDING_MODEL` | Sentence transformer model | all-MiniLM-L6-v2 |
| `CHUNK_SIZE` | Text chunk size | 1000 |
| `CHUNK_OVERLAP` | Chunk overlap | 200 |

### Adjusting Performance

**For faster processing:**
- Increase `API_WORKERS` in `.env`
- Use GPU for embeddings (install `sentence-transformers[gpu]`)
- Adjust `CHUNK_SIZE` (larger = fewer chunks, faster processing)

**For better accuracy:**
- Increase `MAX_RETRIEVAL_DOCS` in config
- Lower `SCORE_THRESHOLD` for more results
- Use larger embedding models

## 🧪 Testing

Run tests:

```bash
pytest tests/ -v
```

Run specific test:

```bash
pytest tests/test_agents.py::test_indexing_agent -v
```

## 📊 Monitoring

### View Logs

```bash
# Backend logs
docker-compose logs -f backend

# All logs
docker-compose logs -f
```

### Database Queries

```bash
docker-compose exec postgres psql -U postgres -d document_qa
```

Example queries:

```sql
-- View document stats
SELECT * FROM document_stats;

-- View query stats
SELECT * FROM query_stats;

-- Recent queries
SELECT query_text, confidence_score, created_at 
FROM queries 
ORDER BY created_at DESC 
LIMIT 10;
```

## 🐛 Troubleshooting

### Common Issues

**1. Database connection error**
```bash
# Check if PostgreSQL is running
docker-compose ps postgres
# Restart PostgreSQL
docker-compose restart postgres
```

**2. Out of memory error**
```bash
# Reduce chunk size in .env
CHUNK_SIZE=500
# Restart backend
docker-compose restart backend
```

**3. Groq API rate limiting**
- Implement exponential backoff
- Consider upgrading Groq plan
- Reduce concurrent requests

**4. Slow embedding generation**
- Enable GPU support
- Use smaller embedding model
- Process documents in batches

## 🔐 Security Considerations

- Store API keys in environment variables, never in code
- Use strong PostgreSQL passwords
- Implement rate limiting in production
- Enable HTTPS for production deployments
- Validate and sanitize all user inputs
- Implement user authentication and authorization

## 🚢 Production Deployment

### Scaling Recommendations

1. **Horizontal Scaling**:
   - Deploy multiple backend instances behind a load balancer
   - Use PostgreSQL read replicas for query operations
   - Implement Redis clustering

2. **Performance Optimization**:
   - Enable connection pooling
   - Implement caching strategies
   - Use CDN for static assets
   - Optimize database indexes

3. **Monitoring**:
   - Set up Prometheus + Grafana
   - Implement health checks
   - Monitor API response times
   - Track embedding generation times

## 📝 License

This project is licensed under the MIT License.

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📧 Support

For issues and questions:
- Open an issue on GitHub
- Check existing documentation
- Review troubleshooting guide

## 🙏 Acknowledgments

- Groq for ultra-fast LLM inference
- LangChain and LangGraph for AI orchestration
- pgvector for efficient vector storage
- Sentence Transformers for embeddings

---

Built with ❤️ for intelligent document understanding