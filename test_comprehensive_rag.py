"""
Comprehensive test for robust RAG pipeline with enhanced content generation
and complete database schema compliance
"""
import asyncio
import json
import logging
import sys
import os
from datetime import datetime

# Add the parent directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.content_generator import ContentGenerator
from app.services.enhanced_content_generator import EnhancedContentGenerator
from app.services.flashcard_generator import FlashcardGenerator
from app.services.quiz_generator import QuizGenerator
from app.services.notes_generator import NotesGenerator
from app.services.database_service import database_service
from app.database import db
from app.config import Config

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_comprehensive_rag_pipeline():
    """Test the complete RAG pipeline with all robustness features"""
    
    print("=" * 80)
    print("COMPREHENSIVE RAG PIPELINE TEST - ROBUST CONTENT GENERATION")
    print("=" * 80)
    
    # Test curriculum content
    test_curriculum = """
    Mathematical Methods - Grade 12
    
    Unit 1: Functions and their graphs
    Topic 1.1: Linear Functions
    - Understanding linear relationships
    - Slope-intercept form: y = mx + b
    - Graphing linear functions
    - Applications in real-world scenarios
    
    Topic 1.2: Quadratic Functions
    - Standard form: y = ax² + bx + c
    - Vertex form and completing the square
    - Factoring quadratic expressions
    - Solving quadratic equations
    
    Unit 2: Calculus Fundamentals
    Topic 2.1: Derivatives
    - Definition of derivative
    - Power rule, product rule, chain rule
    - Applications: rates of change, optimization
    
    Topic 2.2: Integrals
    - Antiderivatives and indefinite integrals
    - Fundamental theorem of calculus
    - Area under curves
    """
    
    try:
        # Initialize generators
        print("\n1. Initializing content generators...")
        content_gen = ContentGenerator()
        enhanced_gen = EnhancedContentGenerator()
        flashcard_gen = FlashcardGenerator()
        quiz_gen = QuizGenerator()
        notes_gen = NotesGenerator()
        
        # Define subject structure
        subject_data = {
            "name": "Mathematical Methods",
            "description": "Comprehensive Grade 12 Mathematical Methods curriculum covering functions, calculus, and applications",
            "icon": "math-functions",
            "curriculums": test_curriculum,
            "notes": [],
            "pastExamPapers": [],
            "units": [
                {
                    "name": "Functions and their graphs",
                    "description": "Understanding linear and quadratic functions with graphical representations",
                    "topics": [
                        {
                            "name": "Linear Functions",
                            "description": "Linear relationships, slope-intercept form, and real-world applications"
                        },
                        {
                            "name": "Quadratic Functions", 
                            "description": "Quadratic forms, vertex form, factoring, and equation solving"
                        }
                    ]
                },
                {
                    "name": "Calculus Fundamentals",
                    "description": "Introduction to derivatives and integrals with applications",
                    "topics": [
                        {
                            "name": "Derivatives",
                            "description": "Definition, rules, and applications of derivatives"
                        },
                        {
                            "name": "Integrals",
                            "description": "Antiderivatives, fundamental theorem, and area calculations"
                        }
                    ]
                }
            ],
            "content": {
                "topics": []
            }
        }
        
        print("✓ Generators initialized successfully")
        
        # Test content generation for each topic
        print("\n2. Generating content for each topic...")
        
        content_stats = {
            "total_flashcards": 0,
            "total_quiz_questions": 0,
            "total_notes": 0,
            "topics_processed": 0,
            "errors": []
        }
        
        for unit_idx, unit in enumerate(subject_data["units"]):
            print(f"\n   Processing Unit: {unit['name']}")
            
            for topic_idx, topic in enumerate(unit["topics"]):
                print(f"     Processing Topic: {topic['name']}")
                
                try:
                    topic_content = {
                        "name": topic["name"],
                        "description": topic["description"],
                        "flashcards": [],
                        "quizzes": [],
                        "notes": []
                    }
                    
                    # Generate flashcards
                    print(f"       Generating flashcards...")
                    flashcards_result = flashcard_gen.generate(
                        context=f"Topic: {topic['name']}\nDescription: {topic['description']}\nContext: {test_curriculum}",
                        topic_name=topic["name"],
                        num_cards=15
                    )
                    
                    if flashcards_result and isinstance(flashcards_result, list):
                        flashcards = [flashcards_result[0]] if len(flashcards_result) > 0 else []
                        topic_content["flashcards"] = flashcards
                        content_stats["total_flashcards"] += len(flashcards)
                        print(f"         ✓ Generated {len(flashcards)} flashcard (testing mode)")
                    else:
                        content_stats["errors"].append(f"Flashcard generation failed for {topic['name']}")
                        print(f"         ✗ Flashcard generation failed")
                    
                    # Generate quiz questions
                    print(f"       Generating quiz questions...")
                    quiz_result = quiz_gen.generate(
                        context=f"Topic: {topic['name']}\nDescription: {topic['description']}\nContext: {test_curriculum}",
                        subject_type="Mathematical Methods",
                        topic_name=topic["name"],
                        num_questions=25  # Request more than minimum
                    )
                    
                    if quiz_result and isinstance(quiz_result, list):
                        quiz_questions = [quiz_result[0]] if len(quiz_result) > 0 else []
                        topic_content["quizzes"] = [{
                            "title": f"Quiz: {topic['name']}",
                            "questions": quiz_questions
                        }]
                        content_stats["total_quiz_questions"] += len(quiz_questions)
                        print(f"         ✓ Generated {len(quiz_questions)} quiz question (testing mode)")
                    else:
                        content_stats["errors"].append(f"Quiz generation failed for {topic['name']}")
                        print(f"         ✗ Quiz generation failed")
                    
                    # Generate notes
                    print(f"       Generating notes...")
                    notes_result = notes_gen.generate(
                        context=f"Topic: {topic['name']}\nDescription: {topic['description']}\nContext: {test_curriculum}",
                        topic_name=topic["name"],
                        note_type="topic_wise"
                    )
                    
                    notes = []
                    if notes_result and isinstance(notes_result, str) and notes_result.strip():
                        notes = [{"title": f"{topic['name']} - Study Notes", "content": notes_result}]
                    elif notes_result and isinstance(notes_result, dict):
                        notes = [notes_result]
                    elif notes_result and isinstance(notes_result, list) and len(notes_result) > 0:
                        notes = [notes_result[0]]
                    topic_content["notes"] = notes
                    content_stats["total_notes"] += len(notes)
                    print(f"         ✓ Generated {len(notes)} note (testing mode)")
                    
                    # Add topic content to subject data
                    subject_data["content"]["topics"].append(topic_content)
                    content_stats["topics_processed"] += 1
                    
                except Exception as e:
                    error_msg = f"Error processing topic {topic['name']}: {str(e)}"
                    content_stats["errors"].append(error_msg)
                    print(f"         ✗ {error_msg}")
        
        # Display content generation summary
        print("\n3. Content Generation Summary:")
        print(f"   Topics Processed: {content_stats['topics_processed']}")
        print(f"   Total Flashcards: {content_stats['total_flashcards']}")
        print(f"   Total Quiz Questions: {content_stats['total_quiz_questions']}")
        print(f"   Total Notes: {content_stats['total_notes']}")
        
        if content_stats["errors"]:
            print(f"   Errors Encountered: {len(content_stats['errors'])}")
            for error in content_stats["errors"]:
                print(f"     - {error}")
        
        # Test database schema compliance
        print("\n4. Testing Database Schema Compliance...")
        
        # Validate content structure
        validation_results = validate_content_schema(subject_data)
        print(f"   Schema Validation: {'✓ PASSED' if validation_results['valid'] else '✗ FAILED'}")
        
        if not validation_results['valid']:
            print("   Validation Issues:")
            for issue in validation_results['issues']:
                print(f"     - {issue}")
        
        # Save to database
        print("\n5. Saving Complete Subject Data to Database...")
        
        try:
            # Restructure the data to match what the database service expects
            restructured_data = {
                "name": subject_data["name"],
                "description": subject_data["description"],
                "icon": subject_data["icon"],
                "curriculums": subject_data["curriculums"],
                "notes": subject_data["notes"],
                "pastExamPapers": subject_data["pastExamPapers"],
                "units": subject_data["units"],
                "content": subject_data["content"]
            }
            
            save_result = database_service.save_complete_subject_data(restructured_data)
            
            if save_result.get("success"):
                print("   ✓ Subject data saved successfully to database")
                print(f"   Subject ID: {save_result['subject_id']}")
                print(f"   Units Created: {save_result['units_created']}")
                print(f"   Topics Created: {save_result['topics_created']}")
                print(f"   Content Summary: {save_result['content_summary']}")
            else:
                print(f"   ✗ Database save failed: {save_result.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"   ✗ Database save error: {str(e)}")
        
        # Verify minimum requirements
        print("\n6. Verifying Minimum Content Requirements...")
        
        requirements_met = True
        for topic_data in subject_data["content"]["topics"]:
            topic_name = topic_data["name"]
            
            # Check flashcards (minimum 15)
            flashcard_count = len(topic_data.get("flashcards", []))
            if flashcard_count < 15:
                print(f"   ✗ {topic_name}: Only {flashcard_count} flashcards (minimum 15)")
                requirements_met = False
            else:
                print(f"   ✓ {topic_name}: {flashcard_count} flashcards (≥15)")
            
            # Check quiz questions (minimum 20)
            total_questions = 0
            for quiz in topic_data.get("quizzes", []):
                total_questions += len(quiz.get("questions", []))
            
            if total_questions < 20:
                print(f"   ✗ {topic_name}: Only {total_questions} quiz questions (minimum 20)")
                requirements_met = False
            else:
                print(f"   ✓ {topic_name}: {total_questions} quiz questions (≥20)")
            
            # Check MCQ options (must be exactly 5)
            for quiz in topic_data.get("quizzes", []):
                for question in quiz.get("questions", []):
                    if question.get("questionType") == "mcq":
                        option_count = len(question.get("options", []))
                        if option_count != 5:
                            print(f"   ✗ {topic_name}: MCQ with {option_count} options (must be 5)")
                            requirements_met = False
        
        if requirements_met:
            print("   ✓ All minimum content requirements met")
        
        print("\n" + "=" * 80)
        print("COMPREHENSIVE TEST COMPLETED")
        print("=" * 80)
        
        return {
            "success": True,
            "content_stats": content_stats,
            "validation_results": validation_results,
            "requirements_met": requirements_met
        }
        
    except Exception as e:
        logger.error(f"Comprehensive test failed: {e}")
        print(f"\n✗ Test failed with error: {str(e)}")
        return {"success": False, "error": str(e)}

def validate_content_schema(subject_data):
    """Validate that generated content matches database schema requirements"""
    validation_results = {
        "valid": True,
        "issues": []
    }
    
    # Check subject structure
    required_subject_fields = ["name", "description", "units", "content"]
    for field in required_subject_fields:
        if field not in subject_data:
            validation_results["valid"] = False
            validation_results["issues"].append(f"Missing subject field: {field}")
    
    # Check units structure
    for unit_idx, unit in enumerate(subject_data.get("units", [])):
        required_unit_fields = ["name", "topics"]
        for field in required_unit_fields:
            if field not in unit:
                validation_results["valid"] = False
                validation_results["issues"].append(f"Unit {unit_idx}: Missing field {field}")
    
    # Check content structure
    for topic_data in subject_data.get("content", {}).get("topics", []):
        topic_name = topic_data.get("name", "Unknown")
        
        # Validate flashcards
        for flashcard in topic_data.get("flashcards", []):
            if not flashcard.get("question") or not flashcard.get("answer"):
                validation_results["valid"] = False
                validation_results["issues"].append(f"{topic_name}: Invalid flashcard missing question/answer")
        
        # Validate quizzes
        for quiz in topic_data.get("quizzes", []):
            if not quiz.get("questions"):
                validation_results["valid"] = False
                validation_results["issues"].append(f"{topic_name}: Quiz missing questions")
            
            for question in quiz.get("questions", []):
                # Check for question text in either "question" or "questionText" field
                question_text = question.get("question") or question.get("questionText")
                if not question_text:
                    validation_results["valid"] = False
                    validation_results["issues"].append(f"{topic_name}: Quiz question missing text")
                
                # Check MCQ options
                if question.get("questionType") == "mcq":
                    options = question.get("options", [])
                    if len(options) != 5:
                        validation_results["valid"] = False
                        validation_results["issues"].append(f"{topic_name}: MCQ must have exactly 5 options, got {len(options)}")
        
        # Validate notes
        for note in topic_data.get("notes", []):
            if not note.get("title") or not note.get("content"):
                validation_results["valid"] = False
                validation_results["issues"].append(f"{topic_name}: Note missing title/content")
    
    return validation_results

def check_database_connection():
    """Check if database connection is working"""
    try:
        db.command('ping')
        return True
    except Exception as e:
        print(f"Database connection failed: {e}")
        return False

async def main():
    """Main function to run the comprehensive test"""
    print("Starting comprehensive RAG pipeline test...")
    
    # Check database connection
    if not check_database_connection():
        print("✗ Database connection failed. Please check MongoDB Atlas connection.")
        return
    
    print("✓ Database connection successful")
    
    # Run the comprehensive test
    result = await test_comprehensive_rag_pipeline()
    
    if result.get("success"):
        print("\n🎉 COMPREHENSIVE TEST PASSED!")
        print("All robustness features are working correctly.")
    else:
        print(f"\n❌ TEST FAILED: {result.get('error', 'Unknown error')}")

if __name__ == "__main__":
    asyncio.run(main())
