#!/usr/bin/env python3
"""
StudyPal RAG Platform - Startup and Demo Script
Demonstrates the complete AI-powered educational content generation system
"""

import uvicorn
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def setup_environment():
    """Setup environment and create necessary directories"""
    print("Setting up StudyPal RAG Platform...")
    
    # Create required directories
    directories = [
        "./data/uploads/curriculum",
        "./data/uploads/exam_papers", 
        "./data/uploads/reference_books",
        "./data/processed/chunks",
        "./data/processed/metadata",
        "./vector_indexes",
        "./generated_content/quizzes",
        "./generated_content/flashcards",
        "./generated_content/notes",
        "./logs"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✓ Created directory: {directory}")
    
    # Check environment variables
    required_env_vars = [
        'OPENAI_API_KEY',
        'MONGODB_URL',
        'MONGODB_DATABASE'
    ]
    
    missing_vars = []
    for var in required_env_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"\n⚠️  Warning: Missing environment variables: {', '.join(missing_vars)}")
        print("Please set them in your .env file or environment")
        print("\nExample .env file:")
        print("OPENAI_API_KEY=your_openai_api_key")
        print("MONGODB_URL=mongodb://localhost:27017")
        print("MONGODB_DATABASE=studypal_db")
        print("AWS_ACCESS_KEY_ID=your_aws_key")
        print("AWS_SECRET_ACCESS_KEY=your_aws_secret")
    else:
        print("✓ Environment variables configured")

def print_api_endpoints():
    """Print available API endpoints"""
    print("\n" + "="*60)
    print("StudyPal RAG Platform - API Endpoints")
    print("="*60)
    
    print("\n🔧 ADMIN ENDPOINTS:")
    print("POST /admin/upload")
    print("  - Upload curriculum, exam papers, or reference books")
    print("  - Parameters: file, file_type, class_id, subject_id")
    
    print("\nPOST /admin/auto-generate/{subject_id}")
    print("  - Trigger auto-generation of all content types")
    print("  - Requires all 3 document types uploaded")
    
    print("\nGET /admin/content-status/{class_id}/{subject_id}")
    print("  - Check upload and generation status")
    
    print("\nGET /admin/generated-content/{subject_id}")
    print("  - Retrieve all generated content")
    
    print("\n👨‍🎓 STUDENT ENDPOINTS:")
    print("GET /student/subjects/{class_id}")
    print("  - Get all subjects for a class")
    
    print("\nGET /student/content/{subject_id}")
    print("  - Get quizzes, flashcards, and notes")
    
    print("\nGET /student/quiz/{quiz_id}")
    print("  - Get quiz for taking (without answers)")
    
    print("\nPOST /student/quiz/{quiz_id}/submit")
    print("  - Submit quiz answers and get results")
    
    print("\nGET /student/flashcards/{flashcard_set_id}")
    print("  - Get flashcard set for studying")
    
    print("\nGET /student/notes/{note_id}")
    print("  - Get detailed note content")

def print_system_features():
    """Print system features and capabilities"""
    print("\n" + "="*60)
    print("StudyPal RAG Platform - Features")
    print("="*60)
    
    print("\n🤖 AI & RAG CAPABILITIES:")
    print("✓ OpenAI GPT-4 content generation")
    print("✓ text-embedding-ada-002 embeddings")
    print("✓ FAISS vector similarity search")
    print("✓ LangChain advanced RAG pipeline")
    print("✓ Semantic chunking and metadata filtering")
    
    print("\n📚 DOCUMENT PROCESSING:")
    print("✓ PDF extraction (PyPDF2)")
    print("✓ Word document processing (python-docx)")
    print("✓ AWS Textract OCR for image-based PDFs")
    print("✓ Automatic text chunking with metadata")
    
    print("\n📝 CONTENT GENERATION:")
    print("✓ Topic-wise and comprehensive quizzes")
    print("✓ Multiple question types (MCQ, True/False, Short Answer)")
    print("✓ Difficulty-based point system")
    print("✓ Bloom's taxonomy alignment")
    print("✓ Interactive flashcards with explanations")
    print("✓ Comprehensive topic and unit notes")
    
    print("\n🎯 CURRICULUM COMPLIANCE:")
    print("✓ Hierarchical structure (Class → Subject → Unit → Topic)")
    print("✓ Learning objective alignment")
    print("✓ Subject-type aware generation")
    print("✓ Auto-generation trigger (all 3 doc types required)")
    
    print("\n💾 DATA MANAGEMENT:")
    print("✓ MongoDB document storage")
    print("✓ FAISS vector indexing")
    print("✓ Progress tracking and analytics")
    print("✓ Quality validation and checks")

def main():
    """Main startup function"""
    print("🎓 StudyPal RAG Platform")
    print("AI-Powered Educational Content Generation System")
    print("=" * 60)
    
    # Setup environment
    setup_environment()
    
    # Print features
    print_system_features()
    
    # Print API endpoints
    print_api_endpoints()
    
    print("\n" + "="*60)
    print("🚀 GETTING STARTED:")
    print("1. Install dependencies: pip install -r requirements.txt")
    print("2. Set up MongoDB (local or cloud)")
    print("3. Configure environment variables in .env")
    print("4. Start the server: python startup.py")
    print("5. Visit http://localhost:8000/docs for API documentation")
    print("6. Test with: python test_system.py")
    
    # Start the server
    print("\n🔥 Starting StudyPal RAG Platform...")
    print("Server will be available at: http://localhost:8000")
    print("API Documentation: http://localhost:8000/docs")
    print("Alternative docs: http://localhost:8000/redoc")
    
    try:
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 StudyPal RAG Platform stopped")

if __name__ == "__main__":
    main()
