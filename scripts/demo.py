#!/usr/bin/env python3
"""
Interactive Demo Script for Document Q&A System
Demonstrates all major features of the system
"""

import sys
import time
from pathlib import Path
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.config import settings
from backend.database.postgres import db_manager
from backend.agents.indexing_agent import IndexingAgent
from backend.graph.workflow import DocumentQAWorkflow


class Colors:
    """Terminal colors"""
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'


def print_header(text):
    """Print styled header"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(60)}{Colors.END}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.END}\n")


def print_success(text):
    """Print success message"""
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")


def print_info(text):
    """Print info message"""
    print(f"{Colors.CYAN}ℹ {text}{Colors.END}")


def print_warning(text):
    """Print warning message"""
    print(f"{Colors.YELLOW}⚠ {text}{Colors.END}")


def print_error(text):
    """Print error message"""
    print(f"{Colors.RED}✗ {text}{Colors.END}")


def demo_system_info():
    """Demo 1: Display system information"""
    print_header("Demo 1: System Information")
    
    print_info("System Configuration:")
    print(f"  • Groq Model: {settings.groq_model}")
    print(f"  • Embedding Model: {settings.embedding_model}")
    print(f"  • Vector Dimension: {settings.vector_dimension}")
    print(f"  • Chunk Size: {settings.chunk_size}")
    print(f"  • Database: {settings.postgres_db}")
    
    # Test database connection
    if db_manager.health_check():
        print_success("Database connection: OK")
    else:
        print_error("Database connection: FAILED")
        return False
    
    # Test services
    try:
        from backend.services.embeddings import embedding_service
        info = embedding_service.get_model_info()
        print_success(f"Embedding service: {info['model_name']}")
    except Exception as e:
        print_error(f"Embedding service: {e}")
        return False
    
    try:
        from backend.services.groq_client import groq_client
        print_success(f"Groq client: {groq_client.model_name}")
    except Exception as e:
        print_error(f"Groq client: {e}")
        return False
    
    return True


def demo_document_processing():
    """Demo 2: Document processing"""
    print_header("Demo 2: Document Processing")
    
    # Create a sample text document
    sample_content = """
    Sample Document: Financial Report Q4 2024
    
    Executive Summary:
    Our company achieved record revenue of $10 million in Q4 2024, representing
    a 25% increase year-over-year. The strong performance was driven by
    expansion in the technology sector and successful product launches.
    
    Key Metrics:
    - Revenue: $10M (+25% YoY)
    - Profit Margin: 18% (+3% YoY)
    - Customer Growth: 1,200 new customers
    - Market Share: 15% (+2% YoY)
    
    Strategic Initiatives:
    We continue to invest in AI and machine learning capabilities to enhance
    our product offerings and improve customer experience.
    """
    
    print_info("Processing sample document...")
    
    # Create a simple PDF-like bytes object for demo
    # In production, this would be actual PDF bytes
    print_warning("Note: Using text content for demo. In production, use actual PDFs.")
    
    try:
        with db_manager.get_session() as session:
            agent = IndexingAgent(session)
            
            # Simulate processing (normally would process PDF)
            print_info("Indexing agent initialized")
            print_info("In production: Would extract text from PDF")
            print_info("In production: Would generate embeddings")
            print_info("In production: Would store in vector database")
            
        print_success("Document processing demo completed")
        return True
        
    except Exception as e:
        print_error(f"Document processing failed: {e}")
        return False


def demo_query_routing():
    """Demo 3: Query routing and classification"""
    print_header("Demo 3: Query Router Agent")
    
    sample_queries = [
        "What was the company revenue in Q4?",
        "Summarize the legal terms of the contract",
        "Explain the technical architecture",
        "Compare the financial performance year over year"
    ]
    
    try:
        with db_manager.get_session() as session:
            from backend.agents.router_agent import RouterAgent
            agent = RouterAgent(session)
            
            for query in sample_queries:
                print_info(f"\nQuery: {query}")
                
                result = agent.analyze_query(query)
                
                if result['success']:
                    classification = result['classification']
                    print(f"  Category: {classification['category']}")
                    print(f"  Intent: {classification['intent']}")
                    print(f"  Confidence: {classification['confidence']:.2%}")
                    
                    search_params = result['search_params']
                    print(f"  Search Strategy: top_k={search_params['top_k']}, "
                          f"threshold={search_params['score_threshold']}")
                else:
                    print_error(f"  Failed: {result.get('error')}")
        
        print_success("\nQuery routing demo completed")
        return True
        
    except Exception as e:
        print_error(f"Query routing failed: {e}")
        return False


def demo_embeddings():
    """Demo 4: Embedding generation"""
    print_header("Demo 4: Embedding Service")
    
    sample_texts = [
        "Financial performance report",
        "Legal contract agreement",
        "Technical system documentation"
    ]
    
    try:
        from backend.services.embeddings import embedding_service
        
        print_info("Generating embeddings for sample texts...")
        
        embeddings = embedding_service.encode_text(sample_texts)
        
        print_success(f"Generated {len(embeddings)} embeddings")
        print(f"  Embedding shape: {embeddings.shape}")
        print(f"  Vector dimension: {embeddings.shape[1]}")
        
        # Calculate similarity
        if len(embeddings) >= 2:
            similarity = embedding_service.compute_similarity(
                embeddings[0],
                embeddings[1]
            )
            print(f"  Similarity between text 1 and 2: {similarity:.2%}")
        
        print_success("Embedding demo completed")
        return True
        
    except Exception as e:
        print_error(f"Embedding generation failed: {e}")
        return False


def demo_complete_workflow():
    """Demo 5: Complete multi-agent workflow"""
    print_header("Demo 5: Multi-Agent Workflow")
    
    print_info("This demonstrates the complete question-answering workflow")
    print_warning("Note: Requires documents in the database for full functionality")
    
    sample_query = "What are the key financial metrics?"
    
    try:
        with db_manager.get_session() as session:
            # Check if we have documents
            from backend.database.models import Document
            doc_count = session.query(Document).filter(
                Document.processed == 'completed'
            ).count()
            
            if doc_count == 0:
                print_warning("No documents in database. Upload documents first!")
                print_info("Run: python scripts/migrate_docs.py /path/to/pdfs")
                return True
            
            print_success(f"Found {doc_count} documents in database")
            
            # Create workflow
            workflow = DocumentQAWorkflow(session)
            
            print_info(f"\nProcessing query: {sample_query}")
            print_info("Step 1: Router Agent - Analyzing query...")
            time.sleep(0.5)
            
            print_info("Step 2: Retrieval Agent - Searching documents...")
            time.sleep(0.5)
            
            print_info("Step 3: Synthesis Agent - Generating answer...")
            time.sleep(0.5)
            
            # Run workflow
            result = workflow.run(
                query_text=sample_query,
                user_id="demo_user"
            )
            
            if result['success']:
                print_success("\n✓ Answer generated successfully!")
                print(f"\n{Colors.BOLD}Answer:{Colors.END}")
                print(f"{result['answer'][:200]}...")
                print(f"\n{Colors.BOLD}Metadata:{Colors.END}")
                print(f"  Confidence: {result['confidence_score']:.2%}")
                print(f"  Sources: {result['metadata']['num_sources']}")
                print(f"  Category: {result['metadata']['classification']['category']}")
            else:
                print_error(f"Workflow failed: {result.get('error')}")
        
        print_success("\nComplete workflow demo finished")
        return True
        
    except Exception as e:
        print_error(f"Workflow demo failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def demo_statistics():
    """Demo 6: System statistics"""
    print_header("Demo 6: System Statistics")
    
    try:
        with db_manager.get_session() as session:
            from backend.database.models import Document, DocumentChunk, Query
            from backend.database.vector_store import VectorStore
            
            vector_store = VectorStore(session)
            stats = vector_store.get_statistics()
            
            print_info("Database Statistics:")
            print(f"  • Total Documents: {stats['total_documents']}")
            print(f"  • Total Chunks: {stats['total_chunks']}")
            
            if stats['categories']:
                print(f"\n  Categories:")
                for cat, count in stats['categories'].items():
                    print(f"    - {cat}: {count} documents")
            
            query_count = session.query(Query).count()
            print(f"\n  • Total Queries: {query_count}")
            
        print_success("Statistics demo completed")
        return True
        
    except Exception as e:
        print_error(f"Statistics demo failed: {e}")
        return False


def run_all_demos():
    """Run all demos"""
    print_header("Intelligent Document Q&A System - Interactive Demo")
    
    print(f"{Colors.BOLD}This demo will showcase all major features of the system{Colors.END}")
    print("Press Enter to continue...")
    input()
    
    demos = [
        ("System Information", demo_system_info),
        ("Document Processing", demo_document_processing),
        ("Query Routing", demo_query_routing),
        ("Embedding Generation", demo_embeddings),
        ("Statistics", demo_statistics),
        ("Complete Workflow", demo_complete_workflow),
    ]
    
    results = []
    
    for name, demo_func in demos:
        try:
            success = demo_func()
            results.append((name, success))
            
            if success:
                print_success(f"{name} demo: PASSED")
            else:
                print_warning(f"{name} demo: SKIPPED or FAILED")
            
            print("\nPress Enter for next demo...")
            input()
            
        except KeyboardInterrupt:
            print("\n\nDemo interrupted by user")
            break
        except Exception as e:
            print_error(f"{name} demo error: {e}")
            results.append((name, False))
    
    # Summary
    print_header("Demo Summary")
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    print(f"Results: {passed}/{total} demos passed\n")
    
    for name, success in results:
        status = "✓ PASSED" if success else "✗ FAILED"
        color = Colors.GREEN if success else Colors.RED
        print(f"{color}{status}{Colors.END} - {name}")
    
    print("\n" + "="*60)
    print(f"\n{Colors.BOLD}Next Steps:{Colors.END}")
    print("1. Upload documents: http://localhost:8501")
    print("2. Ask questions about your documents")
    print("3. Explore the API: http://localhost:8000/docs")
    print("4. Check system dashboard")
    print("\nFor more information, see README.md")


if __name__ == "__main__":
    try:
        run_all_demos()
    except Exception as e:
        print_error(f"Demo failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)