from typing import List, Dict, BinaryIO
import logging
import fitz  # PyMuPDF
from io import BytesIO
import re

from backend.config import settings

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Handles PDF document processing and text extraction"""
    
    def __init__(self):
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
    
    def extract_text_from_pdf(self, pdf_bytes: bytes) -> Dict:
        """Extract text and metadata from PDF"""
        try:
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            
            # Extract metadata
            metadata = {
                'page_count': len(doc),
                'author': doc.metadata.get('author', ''),
                'title': doc.metadata.get('title', ''),
                'subject': doc.metadata.get('subject', ''),
                'creator': doc.metadata.get('creator', ''),
                'producer': doc.metadata.get('producer', ''),
                'creation_date': doc.metadata.get('creationDate', ''),
            }
            
            # Extract text from each page
            pages = []
            full_text = []
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text()
                
                # Clean the text
                text = self._clean_text(text)
                
                if text.strip():
                    pages.append({
                        'page_number': page_num + 1,
                        'text': text,
                        'char_count': len(text)
                    })
                    full_text.append(text)
            
            doc.close()
            
            result = {
                'metadata': metadata,
                'pages': pages,
                'full_text': '\n\n'.join(full_text),
                'total_chars': sum(p['char_count'] for p in pages)
            }
            
            logger.info(f"Extracted {len(pages)} pages, {result['total_chars']} characters")
            return result
            
        except Exception as e:
            logger.error(f"PDF extraction error: {e}")
            raise
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize extracted text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters but keep punctuation
        text = re.sub(r'[^\w\s.,!?;:()\-\'\"]+', '', text)
        
        # Remove multiple consecutive punctuation
        text = re.sub(r'([.,!?;:]){2,}', r'\1', text)
        
        return text.strip()
    
    def chunk_text(self, text: str, page_number: int = None) -> List[Dict]:
        """Split text into overlapping chunks"""
        chunks = []
        
        # Split into sentences for better chunking
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence_length = len(sentence)
            
            if current_length + sentence_length <= self.chunk_size:
                current_chunk.append(sentence)
                current_length += sentence_length
            else:
                if current_chunk:
                    chunk_text = ' '.join(current_chunk)
                    chunks.append({
                        'content': chunk_text,
                        'page_number': page_number,
                        'char_count': len(chunk_text)
                    })
                
                # Start new chunk with overlap
                overlap_sentences = current_chunk[-2:] if len(current_chunk) >= 2 else current_chunk
                current_chunk = overlap_sentences + [sentence]
                current_length = sum(len(s) for s in current_chunk)
        
        # Add final chunk
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            chunks.append({
                'content': chunk_text,
                'page_number': page_number,
                'char_count': len(chunk_text)
            })
        
        logger.info(f"Created {len(chunks)} chunks from text")
        return chunks
    
    def process_pdf_document(self, pdf_bytes: bytes) -> Dict:
        """Complete PDF processing pipeline"""
        try:
            # Extract text and metadata
            extraction_result = self.extract_text_from_pdf(pdf_bytes)
            
            # Create chunks from each page
            all_chunks = []
            for page in extraction_result['pages']:
                page_chunks = self.chunk_text(
                    page['text'],
                    page_number=page['page_number']
                )
                all_chunks.extend(page_chunks)
            
            result = {
                'metadata': extraction_result['metadata'],
                'chunks': all_chunks,
                'stats': {
                    'page_count': extraction_result['metadata']['page_count'],
                    'total_chars': extraction_result['total_chars'],
                    'chunk_count': len(all_chunks),
                    'avg_chunk_size': sum(c['char_count'] for c in all_chunks) / len(all_chunks) if all_chunks else 0
                }
            }
            
            logger.info(f"PDF processing completed: {result['stats']}")
            return result
            
        except Exception as e:
            logger.error(f"PDF processing error: {e}")
            raise
    
    def extract_tables(self, pdf_bytes: bytes) -> List[Dict]:
        """Extract tables from PDF (advanced feature)"""
        # This can be implemented using pdfplumber for table extraction
        # Placeholder for future enhancement
        pass
    
    def detect_category(self, text: str, metadata: Dict) -> str:
        """Detect document category using keywords"""
        text_lower = text.lower()
        title = metadata.get('title', '').lower()
        subject = metadata.get('subject', '').lower()
        
        # Category keywords
        categories = {
            'legal': ['contract', 'agreement', 'legal', 'law', 'court', 'litigation', 'clause', 'jurisdiction'],
            'finance': ['financial', 'revenue', 'profit', 'balance sheet', 'investment', 'accounting', 'fiscal'],
            'science': ['research', 'study', 'experiment', 'hypothesis', 'methodology', 'results', 'conclusion'],
            'medical': ['patient', 'diagnosis', 'treatment', 'medical', 'clinical', 'health', 'disease'],
            'technical': ['technical', 'specification', 'architecture', 'implementation', 'algorithm', 'system'],
            'business': ['business', 'strategy', 'market', 'customer', 'sales', 'management', 'operations']
        }
        
        # Score each category
        scores = {}
        for category, keywords in categories.items():
            score = sum(1 for kw in keywords if kw in text_lower or kw in title or kw in subject)
            scores[category] = score
        
        # Return category with highest score
        if scores:
            detected = max(scores.items(), key=lambda x: x[1])
            if detected[1] > 0:
                return detected[0]
        
        return 'general'