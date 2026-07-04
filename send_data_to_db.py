#!/usr/bin/env python3
"""
Simple script to generate and send data to database to test if everything works
"""

import sys
import os
from datetime import datetime
from bson import ObjectId

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import db
from app.models import *

def generate_and_send_data():
    """Generate realistic data and send to database"""
    print("🚀 Generating and sending data to database...")
    
    # Generate ObjectIds
    admin_id = str(ObjectId())
    user_id = str(ObjectId())
    subject_id = str(ObjectId())
    unit_id = str(ObjectId())
    topic_id = str(ObjectId())
    quiz_id = str(ObjectId())
    note_id = str(ObjectId())
    flashcard_id = str(ObjectId())
    
    try:
        # 1. Create Admin User
        admin_user = UserModel(
            name="Admin Teacher",
            email="admin@studypal.com",
            password="hashed_admin_pass",
            role="admin",
            year=0  # Not applicable for admin
        )
        result = db.users.insert_one(admin_user.model_dump())
        print(f"✅ Admin user created: {result.inserted_id}")
        
        # 2. Create Student User
        student_user = UserModel(
            name="Alice Smith",
            email="alice@student.com",
            password="hashed_student_pass",
            role="student",
            year=12,
            progress=UserProgressModel(
                studyTime=7200,  # 2 hours
                avgScore=78.5,
                topicsDone=3,
                totalTopics=15
            )
        )
        result = db.users.insert_one(student_user.model_dump())
        print(f"✅ Student user created: {result.inserted_id}")
        
        # 3. Create Subject
        subject = SubjectModel(
            name="Mathematical Methods",
            description="Year 12 Mathematical Methods - Queensland Curriculum",
            icon="https://example.com/math-icon.png",
            curriculum="https://example.com/math-curriculum.pdf",
            pastExamPapers=[
                "https://example.com/exam-2023.pdf",
                "https://example.com/exam-2022.pdf",
                "https://example.com/exam-2021.pdf"
            ],
            units=[unit_id],
            createdBy=admin_id
        )
        result = db.subjects.insert_one(subject.model_dump())
        print(f"✅ Subject created: {result.inserted_id}")
        
        # 4. Create Unit
        unit = UnitModel(
            subject=subject_id,
            name="Unit 1: Algebra, Functions and Graphs",
            description="Introduction to functions, transformations, and polynomial functions",
            topics=[topic_id]
        )
        result = db.units.insert_one(unit.model_dump())
        print(f"✅ Unit created: {result.inserted_id}")
        
        # 5. Create Topic
        topic = TopicModel(
            unit=unit_id,
            subject=subject_id,
            name="Topic 1.1: Linear Functions",
            description="Linear functions, gradients, and applications",
            notes=[note_id],
            flashcards=[flashcard_id],
            quizzes=[quiz_id]
        )
        result = db.topics.insert_one(topic.model_dump())
        print(f"✅ Topic created: {result.inserted_id}")
        
        # 6. Create Notes
        notes = NotesModel(
            topic=topic_id,
            unit=unit_id,
            subject=subject_id,
            title="Linear Functions - Complete Guide",
            content="""
# Linear Functions

## Definition
A linear function is a function of the form f(x) = mx + c, where:
- m is the gradient (slope)
- c is the y-intercept

## Key Properties
1. The graph is a straight line
2. Constant rate of change
3. Domain and range are all real numbers (unless restricted)

## Examples
- f(x) = 2x + 3 (gradient = 2, y-intercept = 3)
- g(x) = -x + 5 (gradient = -1, y-intercept = 5)
            """,
            createdBy=admin_id
        )
        result = db.notes.insert_one(notes.model_dump())
        print(f"✅ Notes created: {result.inserted_id}")
        
        # 7. Create Flashcards
        flashcard = FlashcardModel(
            topic=topic_id,
            unit=unit_id,
            subject=subject_id,
            question="What is the general form of a linear function?",
            answer="f(x) = mx + c, where m is the gradient and c is the y-intercept",
            createdBy=admin_id
        )
        result = db.flashcards.insert_one(flashcard.model_dump())
        print(f"✅ Flashcard created: {result.inserted_id}")
        
        # 8. Create Quiz
        quiz = QuizModel(
            topic=topic_id,
            unit=unit_id,
            subject=subject_id,
            title="Linear Functions Quiz",
            questions=[
                QuizQuestionModel(
                    question="What is the gradient of the line y = 3x + 2?",
                    options=["2", "3", "5", "3x"],
                    correctAnswer=1,  # "3"
                    points=5
                ),
                QuizQuestionModel(
                    question="What is the y-intercept of the line y = -2x + 7?",
                    options=["2", "-2", "7", "-7"],
                    correctAnswer=2,  # "7"
                    points=5
                ),
                QuizQuestionModel(
                    question="Which line has a negative gradient?",
                    options=["y = 2x + 1", "y = x - 3", "y = -x + 5", "y = 3"],
                    correctAnswer=2,  # "y = -x + 5"
                    points=5
                )
            ],
            createdBy=admin_id
        )
        result = db.quizzes.insert_one(quiz.model_dump())
        print(f"✅ Quiz created: {result.inserted_id}")
        
        # 9. Create Quiz Result
        quiz_result = QuizResultModel(
            user=user_id,
            subject=subject_id,
            unit=unit_id,
            topic=topic_id,
            quiz=quiz_id,
            questions=[
                QuizResultQuestionModel(
                    questionId=str(ObjectId()),
                    selectedAnswer=1,
                    correctAnswer=1,
                    isCorrect=True,
                    points=5
                ),
                QuizResultQuestionModel(
                    questionId=str(ObjectId()),
                    selectedAnswer=2,
                    correctAnswer=2,
                    isCorrect=True,
                    points=5
                ),
                QuizResultQuestionModel(
                    questionId=str(ObjectId()),
                    selectedAnswer=1,
                    correctAnswer=2,
                    isCorrect=False,
                    points=0
                )
            ],
            totalQuestions=3,
            attempted=3,
            correct=2,
            wrong=1,
            score=66.7,
            timeTaken=180,  # 3 minutes
            finishedBy="user"
        )
        result = db.quiz_results.insert_one(quiz_result.model_dump())
        print(f"✅ Quiz result created: {result.inserted_id}")
        
        # 10. Create Document
        document = DocumentModel(
            documentType="curriculum",
            subjectId=subject_id,
            filePath="/uploads/math-methods-curriculum.pdf",
            originalFileName="Mathematical_Methods_Syllabus_2024.pdf",
            processed=True,
            metadata={
                "pages": 48,
                "size": "2.5MB",
                "upload_time": datetime.utcnow().isoformat()
            }
        )
        result = db.documents.insert_one(document.model_dump())
        print(f"✅ Document created: {result.inserted_id}")
        
        print("\n🎉 All data successfully created and sent to database!")
        
        # Test some queries to verify relationships
        print("\n🔍 Testing database queries...")
        
        # Count documents in each collection
        collections = ['users', 'subjects', 'units', 'topics', 'notes', 'flashcards', 'quizzes', 'quiz_results', 'documents']
        for collection in collections:
            count = db[collection].count_documents({})
            print(f"📊 {collection}: {count} documents")
        
        # Test relationship queries
        print("\n🔗 Testing relationships...")
        
        # Find units for subject
        units_for_subject = list(db.units.find({'subject': subject_id}))
        print(f"✅ Units for subject: {len(units_for_subject)}")
        
        # Find topics for unit  
        topics_for_unit = list(db.topics.find({'unit': unit_id}))
        print(f"✅ Topics for unit: {len(topics_for_unit)}")
        
        # Find content for topic
        notes_for_topic = list(db.notes.find({'topic': topic_id}))
        flashcards_for_topic = list(db.flashcards.find({'topic': topic_id}))
        quizzes_for_topic = list(db.quizzes.find({'topic': topic_id}))
        print(f"✅ Content for topic - Notes: {len(notes_for_topic)}, Flashcards: {len(flashcards_for_topic)}, Quizzes: {len(quizzes_for_topic)}")
        
        # Find quiz results for user
        results_for_user = list(db.quiz_results.find({'user': user_id}))
        print(f"✅ Quiz results for user: {len(results_for_user)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    success = generate_and_send_data()
    if success:
        print("\n✅ Database test completed successfully!")
    else:
        print("\n❌ Database test failed!")
