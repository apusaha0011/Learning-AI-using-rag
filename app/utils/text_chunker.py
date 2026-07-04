"""
Text chunking utility for handling large documents in RAG pipeline
"""
import re
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class TextChunker:
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        """
        Initialize text chunker
        
        Args:
            chunk_size: Target size for each chunk (in characters)
            overlap: Number of characters to overlap between chunks
        """
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    def chunk_text(self, text: str, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Split text into overlapping chunks
        
        Args:
            text: Text to chunk
            metadata: Additional metadata to include with each chunk
            
        Returns:
            List of chunks with metadata
        """
        if not text.strip():
            return []
        
        # Clean and normalize text
        text = self._clean_text(text)
        
        chunks = []
        start = 0
        chunk_id = 0
        
        while start < len(text):
            # Find end position
            end = start + self.chunk_size
            
            # If we're not at the end of the text, try to break at a sentence boundary
            if end < len(text):
                # Look for sentence endings within the chunk
                sentence_endings = ['.', '!', '?', '\n\n']
                best_break = -1
                
                # Search backwards from end position for a good break point
                for i in range(end, max(start + self.chunk_size // 2, start), -1):
                    if i < len(text) and text[i] in sentence_endings:
                        # Make sure it's actually a sentence ending (not just an abbreviation)
                        if text[i] == '.' and i > 0 and text[i-1].isupper():
                            continue  # Likely an abbreviation
                        best_break = i + 1
                        break
                
                if best_break > start:
                    end = best_break
            
            # Extract chunk
            chunk_text = text[start:end].strip()
            
            if chunk_text:
                chunk = {
                    "id": chunk_id,
                    "text": chunk_text,
                    "start_char": start,
                    "end_char": end,
                    "length": len(chunk_text),
                    **(metadata or {})
                }
                chunks.append(chunk)
                chunk_id += 1
            
            # Move start position with overlap
            start = max(start + 1, end - self.overlap)
            
            # Prevent infinite loop
            if start >= len(text):
                break
        
        logger.info(f"Created {len(chunks)} chunks from text of length {len(text)}")
        return chunks
    
    def chunk_by_topics(self, text: str, topic_keywords: List[str], metadata: Dict[str, Any] = None) -> Dict[str, List[Dict[str, Any]]]:
        """
        Chunk text and organize by topic relevance
        
        Args:
            text: Text to chunk
            topic_keywords: List of keywords to identify relevant sections
            metadata: Additional metadata
            
        Returns:
            Dictionary mapping topics to relevant chunks
        """
        chunks = self.chunk_text(text, metadata)
        topic_chunks = {topic: [] for topic in topic_keywords}
        topic_chunks["general"] = []
        
        for chunk in chunks:
            chunk_text_lower = chunk["text"].lower()
            assigned = False
            
            # Check which topics this chunk is relevant to
            for topic in topic_keywords:
                topic_lower = topic.lower()
                # Simple keyword matching - can be enhanced with semantic similarity
                if (topic_lower in chunk_text_lower or 
                    any(keyword.lower() in chunk_text_lower for keyword in topic.split())):
                    topic_chunks[topic].append(chunk)
                    assigned = True
            
            # If no specific topic match, add to general
            if not assigned:
                topic_chunks["general"].append(chunk)
        
        return topic_chunks
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove control characters but keep newlines
        text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)
        
        # Normalize line breaks
        text = re.sub(r'\n\s*\n', '\n\n', text)
        
        return text.strip()
    
    def get_relevant_chunks(self, chunks: List[Dict[str, Any]], query: str, max_chunks: int = 5) -> List[Dict[str, Any]]:
        """
        Get most relevant chunks for a query using simple keyword matching
        Can be enhanced with vector similarity in the future
        
        Args:
            chunks: List of text chunks
            query: Query string
            max_chunks: Maximum number of chunks to return
            
        Returns:
            List of most relevant chunks
        """
        query_words = set(query.lower().split())
        
        # Score chunks by keyword overlap
        scored_chunks = []
        for chunk in chunks:
            chunk_words = set(chunk["text"].lower().split())
            score = len(query_words.intersection(chunk_words))
            if score > 0:
                scored_chunks.append((score, chunk))
        
        # Sort by score and return top chunks
        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        return [chunk for score, chunk in scored_chunks[:max_chunks]]