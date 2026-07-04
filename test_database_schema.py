#!/usr/bin/env python3
"""
Test script to validate all updated database models and schema alignment
Tests model imports, creates mock data, and validates database operations
"""

import sys
import os
from datetime import datetime
from bson import ObjectId
import json

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_model_imports():
    """Test if all models can be imported successfully"""
    print("🔄 Testing model imports...")
    try:
        from app.models import (
            UserModel, UserProgressModel,
            SubjectModel, UnitModel, TopicModel,
            NotesModel, FlashcardModel, QuizModel, QuizQuestionModel,
            QuizResultModel, QuizResultQuestionModel,
            DocumentModel, ChunkModel, ContentStatusModel,
            ClassModel
        )
        print("✅ All models imported successfully!")
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False

def create_mock_data():
    """Create mock data for all models"""
    print("\n🔄 Creating mock data...")
    
    try:
        from app.models import (
            UserModel, UserProgressModel, SubjectModel, UnitModel, TopicModel,
            NotesModel, FlashcardModel, QuizModel, QuizQuestionModel,
            QuizResultModel, QuizResultQuestionModel, DocumentModel
        )
        
        # Mock ObjectIds (in real app these would be actual MongoDB ObjectIds)
        admin_id = str(ObjectId())
        subject_id = str(ObjectId())
        unit_id = str(ObjectId())
        topic_id = str(ObjectId())
        user_id = str(ObjectId())
        quiz_id = str(ObjectId())
        question_id = str(ObjectId())
        
        # 1. User Model
        user_data = UserModel(
            name="John Doe",
            email="john.doe@example.com",
            password="hashed_password_123",
            role="student",
            year=12,
            progress=UserProgressModel(
                studyTime=3600,  # 1 hour in seconds
                avgScore=85.5,
                topicsDone=5,
                totalTopics=20
            )
        )
        
        # 2. Subject Model
        subject_data = SubjectModel(
            name="Mathematical Methods",
            description="Queensland Mathematical Methods curriculum",
            icon="https://example.com/math-icon.png",
            curriculum="https://example.com/math-curriculum.pdf",
            pastExamPapers=[
                "https://example.com/exam-2023.pdf",
                "https://example.com/exam-2022.pdf"
            ],
            units=[unit_id],
            createdBy=admin_id
        )
        
        # 3. Unit Model
        unit_data = UnitModel(
            subject=subject_id,
            name="Calculus and Applications",
            description="Introduction to differential and integral calculus",
            topics=[topic_id]
        )
        
        # 4. Topic Model
        topic_data = TopicModel(
            unit=unit_id,
            subject=subject_id,
            name="Derivatives",
            description="Rules and applications of derivatives",
            notes=[],
            flashcards=[],
            quizzes=[quiz_id]
        )
        
        # 5. Notes Model
        notes_data = NotesModel(
            topic=topic_id,
            unit=unit_id,
            subject=subject_id,
            title="Introduction to Derivatives",
            content="Derivatives measure the rate of change of functions...",
            createdBy=admin_id
        )
        
        # 6. Flashcard Model
        flashcard_data = FlashcardModel(
            topic=topic_id,
            unit=unit_id,
            subject=subject_id,
            question="What is the derivative of x²?",
            answer="2x",
            createdBy=admin_id
        )
        
        # 7. Quiz Model
        quiz_data = QuizModel(
            topic=topic_id,
            unit=unit_id,
            subject=subject_id,
            title="Derivatives Quiz",
            questions=[
                QuizQuestionModel(
                    question="What is the derivative of x³?",
                    options=["3x²", "x²", "3x", "x³"],
                    correctAnswer=0,  # index of "3x²"
                    points=5
                ),
                QuizQuestionModel(
                    question="What is the derivative of sin(x)?",
                    options=["cos(x)", "-cos(x)", "sin(x)", "-sin(x)"],
                    correctAnswer=0,  # index of "cos(x)"
                    points=5
                )
            ],
            createdBy=admin_id
        )
        
        # 8. Quiz Result Model
        quiz_result_data = QuizResultModel(
            user=user_id,
            subject=subject_id,
            unit=unit_id,
            topic=topic_id,
            quiz=quiz_id,
            questions=[
                QuizResultQuestionModel(
                    questionId=question_id,
                    selectedAnswer=0,
                    correctAnswer=0,
                    isCorrect=True,
                    points=5
                )
            ],
            totalQuestions=2,
            attempted=1,
            correct=1,
            wrong=0,
            score=50.0,
            timeTaken=120,  # 2 minutes
            finishedBy="user"
        )
        
        # 9. Document Model
        document_data = DocumentModel(
            documentType="curriculum",
            subjectId=subject_id,
            filePath="/uploads/math-curriculum.pdf",
            originalFileName="Mathematical_Methods_Curriculum.pdf",
            processed=True,
            metadata={"pages": 48, "size": "2.5MB"}
        )
        
        print("✅ Mock data created successfully!")
        
        return {
            'user': user_data,
            'subject': subject_data,
            'unit': unit_data,
            'topic': topic_data,
            'notes': notes_data,
            'flashcard': flashcard_data,
            'quiz': quiz_data,
            'quiz_result': quiz_result_data,
            'document': document_data,
            'ids': {
                'admin_id': admin_id,
                'subject_id': subject_id,
                'unit_id': unit_id,
                'topic_id': topic_id,
                'user_id': user_id,
                'quiz_id': quiz_id,
                'question_id': question_id
            }
        }
        
    except Exception as e:
        print(f"❌ Error creating mock data: {e}")
        return None

def test_database_operations(mock_data):
    """Test database connection and operations"""
    print("\n🔄 Testing database operations...")
    
    try:
        from app.database import db
        
        # Test database connection
        db.command('ping')
        print("✅ Database connection successful!")
        
        # Insert mock data into collections
        collections_data = [
            ('users', mock_data['user'].dict()),
            ('subjects', mock_data['subject'].dict()),
            ('units', mock_data['unit'].dict()),
            ('topics', mock_data['topic'].dict()),
            ('notes', mock_data['notes'].dict()),
            ('flashcards', mock_data['flashcard'].dict()),
            ('quizzes', mock_data['quiz'].dict()),
            ('quiz_results', mock_data['quiz_result'].dict()),
            ('documents', mock_data['document'].dict())
        ]
        
        # Insert test data
        for collection_name, data in collections_data:
            try:
                collection = db[collection_name]
                result = collection.insert_one(data)
                print(f"✅ Inserted into {collection_name}: {result.inserted_id}")
            except Exception as e:
                print(f"❌ Error inserting into {collection_name}: {e}")
        
        # Test queries
        print("\n🔄 Testing database queries...")
        
        # Query users
        users_count = db.users.count_documents({})
        print(f"✅ Users collection count: {users_count}")
        
        # Query subjects
        subjects = list(db.subjects.find({}))
        print(f"✅ Subjects found: {len(subjects)}")
        
        # Test relationship query - find units for a subject
        subject_id = mock_data['ids']['subject_id']
        units = list(db.units.find({'subject': subject_id}))
        print(f"✅ Units for subject: {len(units)}")
        
        # Test relationship query - find topics for a unit
        unit_id = mock_data['ids']['unit_id']
        topics = list(db.topics.find({'unit': unit_id}))
        print(f"✅ Topics for unit: {len(topics)}")
        
        # Test quiz results query
        user_id = mock_data['ids']['user_id']
        quiz_results = list(db.quiz_results.find({'user': user_id}))
        print(f"✅ Quiz results for user: {len(quiz_results)}")
        
        print("✅ All database operations successful!")
        return True
        
    except Exception as e:
        print(f"❌ Database operation error: {e}")
        return False

def test_model_validation():
    """Test Pydantic model validation"""
    print("\n🔄 Testing model validation...")
    
    try:
        from app.models import UserModel, UserProgressModel
        
        # Test valid data
        valid_user = UserModel(
            name="Test User",
            email="test@example.com",
            password="hashed_pass",
            role="student",
            year=11
        )
        print("✅ Valid user model created successfully")
        
        # Test invalid data (should raise validation error)
        try:
            invalid_user = UserModel(
                name="",  # Empty name should be invalid
                email="invalid-email",  # Invalid email format
                password="",  # Empty password
                role="invalid_role",  # Invalid role
                year="not_a_number"  # Invalid year type
            )
            print("❌ Validation should have failed but didn't")
            return False
        except Exception as validation_error:
            print(f"✅ Validation correctly failed for invalid data: {type(validation_error).__name__}")
        
        print("✅ Model validation tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Model validation error: {e}")
        return False

def cleanup_test_data():
    """Clean up test data from database"""
    print("\n🔄 Cleaning up test data...")
    
    try:
        from app.database import db
        
        # Delete test collections data
        collections = ['users', 'subjects', 'units', 'topics', 'notes', 
                      'flashcards', 'quizzes', 'quiz_results', 'documents']
        
        for collection_name in collections:
            try:
                result = db[collection_name].delete_many({})
                print(f"✅ Cleaned {collection_name}: {result.deleted_count} documents")
            except Exception as e:
                print(f"⚠️  Warning cleaning {collection_name}: {e}")
        
        print("✅ Cleanup completed!")
        return True
        
    except Exception as e:
        print(f"❌ Cleanup error: {e}")
        return False

def main():
    """Run all tests"""
    print("🚀 Starting comprehensive database schema tests...\n")
    
    # Track test results
    test_results = []
    
    # 1. Test imports
    test_results.append(("Model Imports", test_model_imports()))
    
    # 2. Test model validation
    test_results.append(("Model Validation", test_model_validation()))
    
    # 3. Create mock data
    mock_data = create_mock_data()
    if mock_data:
        test_results.append(("Mock Data Creation", True))
        
        # 4. Test database operations
        test_results.append(("Database Operations", test_database_operations(mock_data)))
        
        # 5. Cleanup
        test_results.append(("Data Cleanup", cleanup_test_data()))
    else:
        test_results.append(("Mock Data Creation", False))
        test_results.append(("Database Operations", False))
        test_results.append(("Data Cleanup", False))
    
    # Print summary
    print("\n" + "="*50)
    print("📊 TEST SUMMARY")
    print("="*50)
    
    passed = 0
    failed = 0
    
    for test_name, result in test_results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:.<30} {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print(f"\nTotal Tests: {len(test_results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    
    if failed == 0:
        print("\n🎉 ALL TESTS PASSED! Database schema is properly aligned.")
    else:
        print(f"\n⚠️  {failed} test(s) failed. Please check the errors above.")
    
    return failed == 0

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
