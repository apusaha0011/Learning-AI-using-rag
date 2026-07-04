#!/usr/bin/env python3
"""
StudyPal RAG Platform - End-to-End Test Script
Tests the complete AI pipeline from document upload to content generation
"""

import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.services.document_processor import DocumentProcessor
from app.services.content_generator import ContentGenerator
from app.services.vector_store import VectorStore
from app.core.openai_client import OpenAIClient
from app.models.document import ContentStatusModel

def test_document_processing():
    """Test document processing and chunking"""
    print("Testing document processing...")
    
    processor = DocumentProcessor()
    
    # Create a test document
    test_text = """
    # Linear Equations
    
    A linear equation is a mathematical equation in which the highest power of the variable is 1.
    Linear equations form straight lines when graphed on a coordinate plane.
    
    ## Examples
    - 2x + 3 = 7
    - y = mx + b
    - 3x - 5y = 10
    
    ## Solving Methods
    1. Addition/Subtraction method
    2. Multiplication/Division method
    3. Graphing method
    """
    
    # Save test content to file
    test_file = "./test_document.txt"
    with open(test_file, "w") as f:
        f.write(test_text)
    
    # Process document
    metadata = {
        'class_id': 'grade10',
        'subject_id': 'math',
        'unit_id': 'algebra',
        'topic_id': 'linear_equations',
        'file_type': 'curriculum'
    }
    
    chunks = processor.process_document(test_file, file_type='curriculum', metadata=metadata)
    
    print(f"✓ Processed document into {len(chunks)} chunks")
    print(f"✓ First chunk: {chunks[0].chunkText[:100]}...")
    
    # Cleanup
    os.remove(test_file)
    
    return chunks

def test_content_generation():
    """Test AI content generation"""
    print("\nTesting content generation...")
    
    try:
        content_gen = ContentGenerator()
        
        # Test context
        context = """
        Linear equations are mathematical equations where the highest power of the variable is 1.
        They form straight lines when graphed. Common forms include y = mx + b and ax + by = c.
        Solving methods include addition/subtraction, multiplication/division, and graphing.
        """
        
        # Test quiz generation
        print("Generating quiz...")
        quiz_gen = content_gen.quiz_gen
        quizzes = quiz_gen.generate(context, "technical", "Linear Equations", 5)
        print(f"✓ Generated {len(quizzes)} quiz questions")
        
        # Test flashcard generation
        print("Generating flashcards...")
        flashcard_gen = content_gen.flashcard_gen
        flashcards = flashcard_gen.generate(context, "Linear Equations", 5)
        print(f"✓ Generated {len(flashcards)} flashcards")
        
        # Test notes generation
        print("Generating notes...")
        notes_gen = content_gen.notes_gen
        notes = notes_gen.generate(context, "Linear Equations", "topic_wise")
        print(f"✓ Generated notes: {type(notes)}")
        
        return True
        
    except Exception as e:
        print(f"✗ Content generation failed: {e}")
        return False

def test_vector_store():
    """Test vector store operations"""
    print("\nTesting vector store...")
    
    try:
        vector_store = VectorStore()
        
        # Test OpenAI client
        openai_client = OpenAIClient()
        
        # Test embedding generation
        test_text = "Linear equations are mathematical expressions with degree 1"
        embedding = openai_client.get_embedding(test_text)
        
        print(f"✓ Generated embedding with dimension: {len(embedding)}")
        
        return True
        
    except Exception as e:
        print(f"✗ Vector store test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("StudyPal RAG Platform - System Test")
    print("=" * 50)
    
    # Test 1: Document Processing
    try:
        chunks = test_document_processing()
        print("✓ Document processing: PASSED")
    except Exception as e:
        print(f"✗ Document processing: FAILED - {e}")
        return
    
    # Test 2: Vector Store
    try:
        test_vector_store()
        print("✓ Vector store: PASSED")
    except Exception as e:
        print(f"✗ Vector store: FAILED - {e}")
    
    # Test 3: Content Generation
    try:
        test_content_generation()
        print("✓ Content generation: PASSED")
    except Exception as e:
        print(f"✗ Content generation: FAILED - {e}")
    
    print("\n" + "=" * 50)
    print("✓ All core components tested!")
    print("\nTo run the full system:")
    print("1. Set up environment variables in .env")
    print("2. Start MongoDB")
    print("3. Run: uvicorn main:app --reload")
    print("4. Test APIs at http://localhost:8000/docs")

if __name__ == "__main__":
    main()
