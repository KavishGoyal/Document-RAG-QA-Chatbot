#!/usr/bin/env python3
"""
Document Migration Utility
Migrates existing PDF documents from a directory or database to the system
"""

import os
import sys
import argparse
import logging
from pathlib import Path
from typing import List, Dict
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.config import settings
from backend.database.postgres import db_manager
from backend.agents.indexing_agent import IndexingAgent

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DocumentMigrator:
    """Handles document migration to the system"""
    
    def __init__(self):
        self.processed_count = 0
        self.failed_count = 0
        self.skipped_count = 0
        self.total_time = 0
    
    def migrate_from_directory(
        self,
        directory_path: str,
        recursive: bool = False,
        max_workers: int = 4
    ) -> Dict:
        """
        Migrate PDFs from a directory
        
        Args:
            directory_path: Path to directory containing PDFs
            recursive: Whether to search subdirectories
            max_workers: Number of parallel workers
            
        Returns:
            Migration statistics
        """
        logger.info(f"Starting migration from directory: {directory_path}")
        
        # Find all PDF files
        pdf_files = self._find_pdf_files(directory_path, recursive)
        
        if not pdf_files:
            logger.warning("No PDF files found")
            return self._get_stats()
        
        logger.info(f"Found {len(pdf_files)} PDF files")
        
        # Process files in parallel
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(self._process_file, pdf_path): pdf_path
                for pdf_path in pdf_files
            }
            
            for future in as_completed(futures):
                pdf_path = futures[future]
                try:
                    result = future.result()
                    if result['success']:
                        self.processed_count += 1
                        logger.info(f"Processed: {pdf_path.name}")
                    else:
                        self.failed_count += 1
                        logger.error(f"Failed: {pdf_path.name} - {result.get('error')}")
                except Exception as e:
                    self.failed_count += 1
                    logger.error(f"Error processing {pdf_path.name}: {e}")
        
        self.total_time = time.time() - start_time
        
        return self._get_stats()
    
    def migrate_from_database(
        self,
        source_db_url: str,
        query: str,
        batch_size: int = 10
    ) -> Dict:
        """
        Migrate documents from another database
        
        Args:
            source_db_url: Source database connection string
            query: SQL query to fetch documents
            batch_size: Number of documents to process at once
            
        Returns:
            Migration statistics
        """
        logger.info("Starting migration from database")
        
        try:
            from sqlalchemy import create_engine, text
            
            # Connect to source database
            engine = create_engine(source_db_url)
            
            with engine.connect() as conn:
                result = conn.execute(text(query))
                
                batch = []
                for row in result:
                    batch.append(row)
                    
                    if len(batch) >= batch_size:
                        self._process_batch(batch)
                        batch = []
                
                # Process remaining
                if batch:
                    self._process_batch(batch)
            
        except Exception as e:
            logger.error(f"Database migration error: {e}")
        
        return self._get_stats()
    
    def _find_pdf_files(self, directory: str, recursive: bool) -> List[Path]:
        """Find all PDF files in directory"""
        directory_path = Path(directory)
        
        if not directory_path.exists():
            logger.error(f"Directory does not exist: {directory}")
            return []
        
        if recursive:
            return list(directory_path.rglob("*.pdf"))
        else:
            return list(directory_path.glob("*.pdf"))
    
    def _process_file(self, pdf_path: Path) -> Dict:
        """Process a single PDF file"""
        try:
            # Read file
            with open(pdf_path, 'rb') as f:
                pdf_bytes = f.read()
            
            # Process with indexing agent
            with db_manager.get_session() as session:
                agent = IndexingAgent(session)
                result = agent.process_document(
                    pdf_bytes=pdf_bytes,
                    filename=pdf_path.name,
                    file_size=len(pdf_bytes)
                )
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing {pdf_path}: {e}")
            return {'success': False, 'error': str(e)}
    
    def _process_batch(self, batch: List) -> None:
        """Process a batch of documents"""
        for row in batch:
            try:
                # Assuming row has 'filename' and 'content' columns
                pdf_bytes = row['content'] if isinstance(row['content'], bytes) else row['content'].encode()
                
                with db_manager.get_session() as session:
                    agent = IndexingAgent(session)
                    result = agent.process_document(
                        pdf_bytes=pdf_bytes,
                        filename=row['filename'],
                        file_size=len(pdf_bytes)
                    )
                
                if result['success']:
                    self.processed_count += 1
                else:
                    self.failed_count += 1
                    
            except Exception as e:
                logger.error(f"Batch processing error: {e}")
                self.failed_count += 1
    
    def _get_stats(self) -> Dict:
        """Get migration statistics"""
        return {
            'processed': self.processed_count,
            'failed': self.failed_count,
            'skipped': self.skipped_count,
            'total': self.processed_count + self.failed_count + self.skipped_count,
            'success_rate': (
                self.processed_count / max(1, self.processed_count + self.failed_count)
            ) * 100,
            'total_time': self.total_time,
            'avg_time_per_doc': (
                self.total_time / max(1, self.processed_count)
            ) if self.processed_count > 0 else 0
        }
    
    def verify_migration(self) -> Dict:
        """Verify migrated documents"""
        logger.info("Verifying migration...")
        
        with db_manager.get_session() as session:
            from backend.database.models import Document, DocumentChunk
            
            total_docs = session.query(Document).count()
            completed_docs = session.query(Document).filter(
                Document.processed == 'completed'
            ).count()
            failed_docs = session.query(Document).filter(
                Document.processed == 'failed'
            ).count()
            pending_docs = session.query(Document).filter(
                Document.processed == 'pending'
            ).count()
            total_chunks = session.query(DocumentChunk).count()
        
        verification = {
            'total_documents': total_docs,
            'completed': completed_docs,
            'failed': failed_docs,
            'pending': pending_docs,
            'total_chunks': total_chunks,
            'avg_chunks_per_doc': total_chunks / max(1, completed_docs)
        }
        
        logger.info(f"Verification results: {verification}")
        return verification


def main():
    """Main migration script"""
    parser = argparse.ArgumentParser(
        description="Migrate PDF documents to the Document Q&A system"
    )
    
    parser.add_argument(
        'source',
        help='Source directory or database URL'
    )
    
    parser.add_argument(
        '--type',
        choices=['directory', 'database'],
        default='directory',
        help='Source type (default: directory)'
    )
    
    parser.add_argument(
        '--recursive',
        action='store_true',
        help='Recursively search subdirectories (directory mode)'
    )
    
    parser.add_argument(
        '--workers',
        type=int,
        default=4,
        help='Number of parallel workers (default: 4)'
    )
    
    parser.add_argument(
        '--query',
        help='SQL query for database migration (database mode)'
    )
    
    parser.add_argument(
        '--batch-size',
        type=int,
        default=10,
        help='Batch size for database migration (default: 10)'
    )
    
    parser.add_argument(
        '--verify',
        action='store_true',
        help='Verify migration after completion'
    )
    
    args = parser.parse_args()
    
    # Initialize database
    logger.info("Initializing database...")
    db_manager.init_db()
    
    # Create migrator
    migrator = DocumentMigrator()
    
    # Perform migration
    if args.type == 'directory':
        logger.info(f"Migrating from directory: {args.source}")
        stats = migrator.migrate_from_directory(
            directory_path=args.source,
            recursive=args.recursive,
            max_workers=args.workers
        )
    
    elif args.type == 'database':
        if not args.query:
            logger.error("--query is required for database migration")
            sys.exit(1)
        
        logger.info(f"Migrating from database: {args.source}")
        stats = migrator.migrate_from_database(
            source_db_url=args.source,
            query=args.query,
            batch_size=args.batch_size
        )
    
    # Print statistics
    logger.info("\n" + "="*60)
    logger.info("Migration Statistics")
    logger.info("="*60)
    logger.info(f"Total documents: {stats['total']}")
    logger.info(f"Processed: {stats['processed']}")
    logger.info(f"Failed: {stats['failed']}")
    logger.info(f"Skipped: {stats['skipped']}")
    logger.info(f"Success rate: {stats['success_rate']:.2f}%")
    logger.info(f"Total time: {stats['total_time']:.2f}s")
    logger.info(f"Avg time per document: {stats['avg_time_per_doc']:.2f}s")
    logger.info("="*60 + "\n")
    
    # Verify if requested
    if args.verify:
        verification = migrator.verify_migration()
        logger.info("\n" + "="*60)
        logger.info("Verification Results")
        logger.info("="*60)
        for key, value in verification.items():
            logger.info(f"{key}: {value}")
        logger.info("="*60 + "\n")
    
    # Exit with appropriate code
    sys.exit(0 if stats['failed'] == 0 else 1)


if __name__ == "__main__":
    main()