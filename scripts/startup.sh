#!/bin/bash

# Intelligent Document Q&A System - Startup Script
# This script helps you get the system up and running quickly

set -e

echo "🚀 Intelligent Document Q&A System - Startup"
echo "=============================================="
echo ""

# Color codes
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if .env file exists
if [ ! -f .env ]; then
    echo -e "${YELLOW}⚠️  .env file not found. Creating from template...${NC}"
    cp .env.example .env
    echo -e "${RED}⚠️  IMPORTANT: Please edit .env and add your GROQ_API_KEY${NC}"
    echo ""
    read -p "Press enter to continue after setting up .env file..."
fi

# Check if GROQ_API_KEY is set
if ! grep -q "GROQ_API_KEY=gsk_" .env; then
    echo -e "${RED}❌ GROQ_API_KEY not configured in .env file${NC}"
    echo "Please get your API key from: https://console.groq.com/keys"
    echo "Then add it to .env file: GROQ_API_KEY=your_key_here"
    exit 1
fi

echo -e "${GREEN}✅ Configuration file found${NC}"
echo ""

# Check Docker installation
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker is not installed${NC}"
    echo "Please install Docker: https://docs.docker.com/get-docker/"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ Docker Compose is not installed${NC}"
    echo "Please install Docker Compose: https://docs.docker.com/compose/install/"
    exit 1
fi

echo -e "${GREEN}✅ Docker and Docker Compose are installed${NC}"
echo ""

# Ask user for deployment mode
echo "Select deployment mode:"
echo "1) Docker Compose (Recommended - includes all services)"
echo "2) Manual (Run services locally)"
read -p "Enter choice (1 or 2): " choice

case $choice in
    1)
        echo ""
        echo "🐳 Starting services with Docker Compose..."
        cd docker
        
        # Build and start services
        docker-compose up -d --build
        
        echo ""
        echo "⏳ Waiting for services to be ready..."
        sleep 10
        
        # Check service health
        echo ""
        echo "📊 Service Status:"
        docker-compose ps
        
        echo ""
        echo -e "${GREEN}✅ System is starting up!${NC}"
        echo ""
        echo "Access points:"
        echo "  📱 Frontend (Streamlit): http://localhost:8501"
        echo "  🔌 Backend API: http://localhost:8000"
        echo "  📚 API Documentation: http://localhost:8000/docs"
        echo "  🗄️  PostgreSQL: localhost:5432"
        echo ""
        echo "Useful commands:"
        echo "  View logs: docker-compose logs -f"
        echo "  Stop system: docker-compose down"
        echo "  Restart: docker-compose restart"
        echo ""
        echo "Opening frontend in browser..."
        sleep 5
        
        # Try to open browser (works on macOS and Linux)
        if command -v open &> /dev/null; then
            open http://localhost:8501
        elif command -v xdg-open &> /dev/null; then
            xdg-open http://localhost:8501
        else
            echo "Please open http://localhost:8501 in your browser"
        fi
        ;;
        
    2)
        echo ""
        echo "🔧 Manual Setup Mode"
        echo ""
        
        # Check Python
        if ! command -v python3 &> /dev/null; then
            echo -e "${RED}❌ Python 3 is not installed${NC}"
            exit 1
        fi
        
        echo -e "${GREEN}✅ Python 3 is installed${NC}"
        
        # Install dependencies
        echo "📦 Installing Python dependencies..."
        pip install -r requirements.txt
        
        # Start PostgreSQL (assuming it's already installed)
        echo ""
        echo "⚠️  Make sure PostgreSQL is running with pgvector extension"
        echo "⚠️  Make sure Redis is running"
        echo ""
        read -p "Press enter when PostgreSQL and Redis are ready..."
        
        # Initialize database
        echo "🗄️  Initializing database..."
        python3 << END
from backend.database.postgres import db_manager
db_manager.init_db()
print("Database initialized successfully!")
END
        
        # Start backend in background
        echo "🚀 Starting backend server..."
        cd backend
        python main.py &
        BACKEND_PID=$!
        cd ..
        
        sleep 5
        
        # Start frontend
        echo "🎨 Starting frontend..."
        cd frontend
        streamlit run app.py &
        FRONTEND_PID=$!
        cd ..
        
        echo ""
        echo -e "${GREEN}✅ Services started!${NC}"
        echo ""
        echo "Process IDs:"
        echo "  Backend: $BACKEND_PID"
        echo "  Frontend: $FRONTEND_PID"
        echo ""
        echo "To stop services:"
        echo "  kill $BACKEND_PID $FRONTEND_PID"
        ;;
        
    *)
        echo "Invalid choice"
        exit 1
        ;;
esac

echo ""
echo -e "${GREEN}🎉 Setup complete!${NC}"
echo ""
echo "Next steps:"
echo "  1. Open http://localhost:8501 in your browser"
echo "  2. Upload some PDF documents"
echo "  3. Start asking questions!"
echo ""
echo "For help and documentation, see README.md"