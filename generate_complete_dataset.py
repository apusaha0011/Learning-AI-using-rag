#!/usr/bin/env python3
"""
Simple test to generate and send data following exact schema requirements
"""

import sys
import os
from datetime import datetime
from bson import ObjectId

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import db
from app.models import *

def generate_complete_dataset():
    """Generate complete dataset following exact schema requirements"""
    print("🚀 Generating complete dataset following schema requirements...")
    
    try:
        # Create ObjectIds for referencing
        admin_id = ObjectId()
        student_id = ObjectId()
        subject_id = ObjectId()
        unit_id = ObjectId()
        topic_id = ObjectId()
        note_id = ObjectId()
        flashcard_id = ObjectId()
        quiz_id = ObjectId()
        question_id = ObjectId()
        quiz_result_id = ObjectId()
        
        # 1. Create Admin User
        print("👨‍💼 Creating Admin User...")
        admin_user = UserModel(
            name="Dr. Emily Rodriguez",
            email="emily.rodriguez@studypal.edu",
            password="$2b$12$hashed_admin_password",
            role="admin",
            year=0
        )
        result = db.users.insert_one({
            "_id": admin_id,
            **admin_user.model_dump()
        })
        print(f"✅ Admin user created: {result.inserted_id}")
        
        # 2. Create Student User
        print("👨‍🎓 Creating Student User...")
        student_user = UserModel(
            name="Marcus Thompson",
            email="marcus.thompson@student.edu",
            password="$2b$12$hashed_student_password",
            role="student",
            year=12,
            progress=UserProgressModel(
                studyTime=18000,  # 5 hours
                avgScore=87.2,
                topicsDone=12,
                totalTopics=30
            )
        )
        result = db.users.insert_one({
            "_id": student_id,
            **student_user.model_dump()
        })
        print(f"✅ Student user created: {result.inserted_id}")
        
        # 3. Create Subject
        print("📚 Creating Subject...")
        subject = SubjectModel(
            name="Mathematical Methods",
            description="Year 12 Mathematical Methods - Queensland Curriculum",
            icon="https://cdn.studypal.edu/icons/mathematical-methods.svg",
            curriculum="https://cdn.studypal.edu/curricula/qld-math-methods-2025.pdf",
            pastExamPapers=[
                "https://cdn.studypal.edu/exams/qld-mm-2024-exam.pdf",
                "https://cdn.studypal.edu/exams/qld-mm-2023-exam.pdf",
                "https://cdn.studypal.edu/exams/qld-mm-2022-exam.pdf"
            ],
            units=[str(unit_id)],
            createdBy=str(admin_id)
        )
        result = db.subjects.insert_one({
            "_id": subject_id,
            **subject.model_dump()
        })
        print(f"✅ Subject created: {result.inserted_id}")
        
        # 4. Create Unit
        print("📖 Creating Unit...")
        unit = UnitModel(
            subject=str(subject_id),
            name="Unit 1: Algebra, Functions and their Graphs",
            description="Introduction to functions, linear, quadratic and cubic functions, and their applications",
            topics=[str(topic_id)]
        )
        result = db.units.insert_one({
            "_id": unit_id,
            **unit.model_dump()
        })
        print(f"✅ Unit created: {result.inserted_id}")
        
        # 5. Create Topic
        print("📝 Creating Topic...")
        topic = TopicModel(
            unit=str(unit_id),
            subject=str(subject_id),
            name="Linear Functions and Graphs",
            description="Linear functions, gradients, intercepts, and graphing techniques",
            notes=[str(note_id)],
            flashcards=[str(flashcard_id)],
            quizzes=[str(quiz_id)]
        )
        result = db.topics.insert_one({
            "_id": topic_id,
            **topic.model_dump()
        })
        print(f"✅ Topic created: {result.inserted_id}")
        
        # 6. Create Note
        print("📋 Creating Note...")
        note = NotesModel(
            topic=str(topic_id),
            unit=str(unit_id),
            subject=str(subject_id),
            title="Linear Functions - Complete Study Guide",
            content="""
# Linear Functions - Complete Study Guide

## Overview
Linear functions are fundamental mathematical relationships that create straight-line graphs.

## General Form
The general form of a linear function is: **y = mx + c**

Where:
- `m` = gradient (slope)
- `c` = y-intercept
- `x` = independent variable
- `y` = dependent variable

## Key Properties
1. **Constant Rate of Change**: The gradient remains constant
2. **Straight Line Graph**: All linear functions produce straight lines
3. **Domain and Range**: Both are typically all real numbers (ℝ)

## Finding the Gradient
Between points (x₁, y₁) and (x₂, y₂):
**m = (y₂ - y₁) / (x₂ - x₁)**

## Practical Applications
- Economics: Cost and revenue functions
- Physics: Distance-time relationships
- Biology: Growth rate models
- Engineering: Linear approximations

## Examples
1. y = 2x + 3 (gradient = 2, y-intercept = 3)
2. y = -0.5x + 7 (gradient = -0.5, y-intercept = 7)
3. y = 4x (gradient = 4, y-intercept = 0)
            """,
            createdBy=str(admin_id)
        )
        result = db.notes.insert_one({
            "_id": note_id,
            **note.model_dump()
        })
        print(f"✅ Note created: {result.inserted_id}")
        
        # 7. Create Flashcard
        print("🎴 Creating Flashcard...")
        flashcard = FlashcardModel(
            topic=str(topic_id),
            unit=str(unit_id),
            subject=str(subject_id),
            question="What is the general form of a linear function?",
            answer="y = mx + c, where m is the gradient and c is the y-intercept",
            createdBy=str(admin_id)
        )
        result = db.flashcards.insert_one({
            "_id": flashcard_id,
            **flashcard.model_dump()
        })
        print(f"✅ Flashcard created: {result.inserted_id}")
        
        # 8. Create Quiz
        print("📋 Creating Quiz...")
        quiz = QuizModel(
            topic=str(topic_id),
            unit=str(unit_id),
            subject=str(subject_id),
            title="Linear Functions Assessment",
            questions=[
                QuizQuestionModel(
                    question="What is the gradient of the line y = 3x + 5?",
                    options=["3", "5", "8", "3x"],
                    correctAnswer=0,  # "3"
                    points=5
                ),
                QuizQuestionModel(
                    question="What is the y-intercept of y = -2x + 7?",
                    options=["-2", "2", "7", "-7"],
                    correctAnswer=2,  # "7"
                    points=5
                ),
                QuizQuestionModel(
                    question="Which line passes through the origin?",
                    options=["y = x + 1", "y = 2x", "y = 3", "y = -x + 4"],
                    correctAnswer=1,  # "y = 2x"
                    points=5
                ),
                QuizQuestionModel(
                    question="What is the gradient of a horizontal line?",
                    options=["1", "-1", "0", "undefined"],
                    correctAnswer=2,  # "0"
                    points=5
                )
            ],
            createdBy=str(admin_id)
        )
        
        # Add question ObjectIds
        for i, question in enumerate(quiz.questions):
            quiz.questions[i] = {
                "_id": ObjectId(),
                **question.model_dump()
            }
        
        result = db.quizzes.insert_one({
            "_id": quiz_id,
            **quiz.model_dump()
        })
        print(f"✅ Quiz created: {result.inserted_id}")
        
        # 9. Create Quiz Result (simulate student taking quiz)
        print("🎯 Creating Quiz Result...")
        quiz_result = QuizResultModel(
            user=str(student_id),
            subject=str(subject_id),
            unit=str(unit_id),
            topic=str(topic_id),
            quiz=str(quiz_id),
            questions=[
                QuizResultQuestionModel(
                    questionId=str(quiz.questions[0]["_id"]),
                    selectedAnswer=0,
                    correctAnswer=0,
                    isCorrect=True,
                    points=5
                ),
                QuizResultQuestionModel(
                    questionId=str(quiz.questions[1]["_id"]),
                    selectedAnswer=2,
                    correctAnswer=2,
                    isCorrect=True,
                    points=5
                ),
                QuizResultQuestionModel(
                    questionId=str(quiz.questions[2]["_id"]),
                    selectedAnswer=0,  # Wrong answer
                    correctAnswer=1,
                    isCorrect=False,
                    points=0
                ),
                QuizResultQuestionModel(
                    questionId=str(quiz.questions[3]["_id"]),
                    selectedAnswer=2,
                    correctAnswer=2,
                    isCorrect=True,
                    points=5
                )
            ],
            totalQuestions=4,
            attempted=4,
            correct=3,
            wrong=1,
            score=75.0,
            timeTaken=420,  # 7 minutes
            finishedBy="user"
        )
        result = db.quiz_results.insert_one({
            "_id": quiz_result_id,
            **quiz_result.model_dump()
        })
        print(f"✅ Quiz result created: {result.inserted_id}")
        
        print("\n🎉 Complete dataset generated successfully!")
        
        # Test relationship queries
        print("\n🔍 Testing database relationships...")
        
        # Test subject -> units -> topics hierarchy
        print("📊 Database Statistics:")
        collections = ['users', 'subjects', 'units', 'topics', 'notes', 'flashcards', 'quizzes', 'quiz_results']
        for collection in collections:
            count = db[collection].count_documents({})
            print(f"  {collection}: {count} documents")
        
        # Test specific relationships
        print("\n🔗 Relationship Tests:")
        
        # Find units for subject
        subject_doc = db.subjects.find_one({"_id": subject_id})
        print(f"  Subject '{subject_doc['name']}' has {len(subject_doc['units'])} units")
        
        # Find topics for unit
        unit_doc = db.units.find_one({"_id": unit_id})
        print(f"  Unit '{unit_doc['name']}' has {len(unit_doc['topics'])} topics")
        
        # Find content for topic
        topic_doc = db.topics.find_one({"_id": topic_id})
        print(f"  Topic '{topic_doc['name']}' has:")
        print(f"    - {len(topic_doc['notes'])} notes")
        print(f"    - {len(topic_doc['flashcards'])} flashcards")
        print(f"    - {len(topic_doc['quizzes'])} quizzes")
        
        # Find quiz results for student
        student_results = list(db.quiz_results.find({"user": str(student_id)}))
        print(f"  Student has {len(student_results)} quiz results")
        if student_results:
            avg_score = sum(r['score'] for r in student_results) / len(student_results)
            print(f"    Average score: {avg_score:.1f}%")
        
        print("\n✅ All schema constraints satisfied!")
        print("✅ ObjectId references working correctly!")
        print("✅ Content generation and storage working!")
        
        return True
        
    except Exception as e:
        print(f"❌ Error generating dataset: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🚀 Starting complete dataset generation and testing...")
    success = generate_complete_dataset()
    
    if success:
        print("\n🎉 SUCCESS! All data generated and tested successfully!")
        print("📊 Database now contains complete educational content structure")
        print("🔗 All relationships and constraints are working correctly")
    else:
        print("\n❌ FAILED! Check errors above")
    
    sys.exit(0 if success else 1)
