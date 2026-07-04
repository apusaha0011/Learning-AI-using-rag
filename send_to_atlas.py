#!/usr/bin/env python3
"""
Send comprehensive data to your MongoDB Atlas database
"""

import sys
import os
from datetime import datetime
from bson import ObjectId
import requests
import time

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import db
from app.models import *

API_BASE = "http://localhost:8000"

def upload_document(file_path, metadata):
    files = {'file': open(file_path, 'rb')}
    response = requests.post(f"{API_BASE}/admin/upload", files=files, data=metadata)
    print("Upload response:", response.json())
    return response.json()

def check_vector_db_status(subject_id):
    response = requests.get(f"{API_BASE}/admin/vector-db-status/{subject_id}")
    print("Vector DB status:", response.json())
    return response.json()

def trigger_content_generation(subject_name, class_id, file_type="curriculum"):
    payload = {
        "subject_name": subject_name,
        "class_id": class_id,
        "file_type": file_type,
        "min_quiz_questions": 20,
        "min_flashcards": 15
    }
    response = requests.post(f"{API_BASE}/admin/generate-complete-content", json=payload)
    print("Content generation response:", response.json())
    return response.json()

def check_generation_status(subject_id):
    response = requests.get(f"{API_BASE}/admin/content-generation-status/{subject_id}")
    print("Generation status:", response.json())
    return response.json()

def get_all_content(subject_id):
    response = requests.get(f"{API_BASE}/admin/subject-complete-content/{subject_id}")
    print("All content response:", response.json())
    return response.json()

def send_data_to_mongodb_atlas():
    """Send comprehensive data to MongoDB Atlas database"""
    print(f"🚀 Sending data to MongoDB Atlas database: {db.name}")
    
    try:
        # Create ObjectIds for referencing
        admin_id = ObjectId()
        student1_id = ObjectId()
        student2_id = ObjectId()
        subject_id = ObjectId()
        unit1_id = ObjectId()
        unit2_id = ObjectId()
        topic1_id = ObjectId()
        topic2_id = ObjectId()
        topic3_id = ObjectId()
        
        # 1. Create Users
        print("\n👥 Creating Users...")
        
        # Admin User
        admin_user = UserModel(
            name="Prof. Sarah Mitchell",
            email="sarah.mitchell@studypal.edu",
            password="$2b$12$hashed_admin_password_secure",
            role="admin",
            year=0
        )
        result = db.users.insert_one({
            "_id": admin_id,
            **admin_user.model_dump()
        })
        print(f"✅ Admin user created: {result.inserted_id}")
        
        # Student 1
        student1 = UserModel(
            name="Emma Wilson",
            email="emma.wilson@student.edu",
            password="$2b$12$hashed_student_password_1",
            role="student",
            year=12,
            progress=UserProgressModel(
                studyTime=25200,  # 7 hours
                avgScore=89.5,
                topicsDone=15,
                totalTopics=40
            )
        )
        result = db.users.insert_one({
            "_id": student1_id,
            **student1.model_dump()
        })
        print(f"✅ Student 1 created: {result.inserted_id}")
        
        # Student 2
        student2 = UserModel(
            name="James Chen",
            email="james.chen@student.edu",
            password="$2b$12$hashed_student_password_2",
            role="student",
            year=11,
            progress=UserProgressModel(
                studyTime=18900,  # 5.25 hours
                avgScore=76.8,
                topicsDone=8,
                totalTopics=30
            )
        )
        result = db.users.insert_one({
            "_id": student2_id,
            **student2.model_dump()
        })
        print(f"✅ Student 2 created: {result.inserted_id}")
        
        # 2. Create Subject
        print("\n📚 Creating Subject...")
        subject = SubjectModel(
            name="Physics - Motion and Forces",
            description="Year 11-12 Physics covering kinematics, dynamics, and forces",
            icon="https://cdn.studypal.edu/icons/physics.svg",
            curriculum="https://cdn.studypal.edu/curricula/qld-physics-2025.pdf",
            pastExamPapers=[
                "https://cdn.studypal.edu/exams/physics-2024-exam.pdf",
                "https://cdn.studypal.edu/exams/physics-2023-exam.pdf",
                "https://cdn.studypal.edu/exams/physics-2022-exam.pdf",
                "https://cdn.studypal.edu/exams/physics-2021-exam.pdf"
            ],
            units=[str(unit1_id), str(unit2_id)],
            createdBy=str(admin_id)
        )
        result = db.subjects.insert_one({
            "_id": subject_id,
            **subject.model_dump()
        })
        print(f"✅ Subject created: {result.inserted_id}")
        
        # 3. Create Units
        print("\n📖 Creating Units...")
        
        # Unit 1
        unit1 = UnitModel(
            subject=str(subject_id),
            name="Unit 1: Linear Motion and Forces",
            description="Kinematics in one dimension, Newton's laws, and force analysis",
            topics=[str(topic1_id), str(topic2_id)]
        )
        result = db.units.insert_one({
            "_id": unit1_id,
            **unit1.model_dump()
        })
        print(f"✅ Unit 1 created: {result.inserted_id}")
        
        # Unit 2
        unit2 = UnitModel(
            subject=str(subject_id),
            name="Unit 2: Energy and Momentum",
            description="Work, energy, power, and conservation laws",
            topics=[str(topic3_id)]
        )
        result = db.units.insert_one({
            "_id": unit2_id,
            **unit2.model_dump()
        })
        print(f"✅ Unit 2 created: {result.inserted_id}")
        
        # 4. Create Topics with Content
        print("\n📝 Creating Topics with Educational Content...")
        
        # Topic 1: Kinematics
        topic1_content = {
            "note_id": ObjectId(),
            "flashcard_ids": [ObjectId(), ObjectId(), ObjectId()],
            "quiz_id": ObjectId()
        }
        
        topic1 = TopicModel(
            unit=str(unit1_id),
            subject=str(subject_id),
            name="Kinematics - Motion in a Straight Line",
            description="Position, velocity, acceleration, and equations of motion",
            notes=[str(topic1_content["note_id"])],
            flashcards=[str(fid) for fid in topic1_content["flashcard_ids"]],
            quizzes=[str(topic1_content["quiz_id"])]
        )
        result = db.topics.insert_one({
            "_id": topic1_id,
            **topic1.model_dump()
        })
        print(f"✅ Topic 1 created: {result.inserted_id}")
        
        # Create content for Topic 1
        # Note
        note1 = NotesModel(
            topic=str(topic1_id),
            unit=str(unit1_id),
            subject=str(subject_id),
            title="Kinematics - Complete Study Guide",
            content="""
# Kinematics - Motion in a Straight Line

## Key Concepts

### Position and Displacement
- **Position (x)**: Location of an object at a specific time
- **Displacement (Δx)**: Change in position = x₂ - x₁
- Displacement is a vector quantity (has direction)

### Velocity
- **Average velocity**: v̄ = Δx/Δt
- **Instantaneous velocity**: v = dx/dt
- Velocity is the slope of position-time graph

### Acceleration
- **Average acceleration**: ā = Δv/Δt
- **Instantaneous acceleration**: a = dv/dt
- Acceleration is the slope of velocity-time graph

## Key Equations for Constant Acceleration

1. **v = v₀ + at**
2. **x = x₀ + v₀t + ½at²**
3. **v² = v₀² + 2a(x - x₀)**
4. **x = x₀ + ½(v₀ + v)t**

## Problem-Solving Strategy
1. Identify given information
2. Choose appropriate equation
3. Solve algebraically
4. Check units and reasonableness

## Real-World Applications
- Free fall motion
- Vehicle acceleration
- Projectile motion (vertical component)
            """,
            createdBy=str(admin_id)
        )
        result = db.notes.insert_one({
            "_id": topic1_content["note_id"],
            **note1.model_dump()
        })
        print(f"  📋 Note created: {result.inserted_id}")
        
        # Flashcards
        flashcards_data = [
            ("What is the equation for average velocity?", "v̄ = Δx/Δt (displacement over time)"),
            ("What is acceleration?", "The rate of change of velocity with respect to time (a = Δv/Δt)"),
            ("What does the slope of a position-time graph represent?", "Velocity")
        ]
        
        for i, (question, answer) in enumerate(flashcards_data):
            flashcard = FlashcardModel(
                topic=str(topic1_id),
                unit=str(unit1_id),
                subject=str(subject_id),
                question=question,
                answer=answer,
                createdBy=str(admin_id)
            )
            result = db.flashcards.insert_one({
                "_id": topic1_content["flashcard_ids"][i],
                **flashcard.model_dump()
            })
            print(f"  🎴 Flashcard {i+1} created: {result.inserted_id}")
        
        # Quiz
        quiz1 = QuizModel(
            topic=str(topic1_id),
            unit=str(unit1_id),
            subject=str(subject_id),
            title="Kinematics Assessment Quiz",
            questions=[
                QuizQuestionModel(
                    question="A car accelerates from rest at 2 m/s² for 5 seconds. What is its final velocity?",
                    options=["8 m/s", "10 m/s", "12 m/s", "15 m/s"],
                    correctAnswer=1,  # 10 m/s
                    points=10
                ),
                QuizQuestionModel(
                    question="What is the acceleration due to gravity on Earth?",
                    options=["9.8 m/s²", "10 m/s²", "8.9 m/s²", "11 m/s²"],
                    correctAnswer=0,  # 9.8 m/s²
                    points=5
                ),
                QuizQuestionModel(
                    question="If an object is thrown upward, at the highest point its velocity is:",
                    options=["Maximum", "Zero", "Negative", "Cannot determine"],
                    correctAnswer=1,  # Zero
                    points=5
                )
            ],
            createdBy=str(admin_id)
        )
        
        # Add question ObjectIds
        for i, question in enumerate(quiz1.questions):
            quiz1.questions[i] = {
                "_id": ObjectId(),
                **question.model_dump()
            }
        
        result = db.quizzes.insert_one({
            "_id": topic1_content["quiz_id"],
            **quiz1.model_dump()
        })
        print(f"  📋 Quiz created: {result.inserted_id}")
        
        # Topic 2: Forces
        topic2_content = {
            "note_id": ObjectId(),
            "flashcard_ids": [ObjectId(), ObjectId()],
            "quiz_id": ObjectId()
        }
        
        topic2 = TopicModel(
            unit=str(unit1_id),
            subject=str(subject_id),
            name="Newton's Laws and Forces",
            description="Force analysis, Newton's three laws, and applications",
            notes=[str(topic2_content["note_id"])],
            flashcards=[str(fid) for fid in topic2_content["flashcard_ids"]],
            quizzes=[str(topic2_content["quiz_id"])]
        )
        result = db.topics.insert_one({
            "_id": topic2_id,
            **topic2.model_dump()
        })
        print(f"✅ Topic 2 created: {result.inserted_id}")
        
        # Create content for Topic 2 (abbreviated for space)
        note2 = NotesModel(
            topic=str(topic2_id),
            unit=str(unit1_id),
            subject=str(subject_id),
            title="Newton's Laws and Forces - Study Guide",
            content="""
# Newton's Laws and Forces

## Newton's First Law (Law of Inertia)
An object at rest stays at rest, and an object in motion stays in motion at constant velocity, unless acted upon by a net external force.

## Newton's Second Law
F = ma
The acceleration of an object is directly proportional to the net force acting on it and inversely proportional to its mass.

## Newton's Third Law
For every action, there is an equal and opposite reaction.

## Common Forces
- **Weight**: W = mg
- **Normal Force**: Perpendicular contact force
- **Friction**: f = μN
- **Tension**: Force in strings/ropes
            """,
            createdBy=str(admin_id)
        )
        result = db.notes.insert_one({
            "_id": topic2_content["note_id"],
            **note2.model_dump()
        })
        print(f"  📋 Note 2 created: {result.inserted_id}")
        
        # Create Quiz Results (simulate students taking quizzes)
        print("\n🎯 Creating Quiz Results...")
        
        # Student 1 takes Quiz 1
        quiz_result1 = QuizResultModel(
            user=str(student1_id),
            subject=str(subject_id),
            unit=str(unit1_id),
            topic=str(topic1_id),
            quiz=str(topic1_content["quiz_id"]),
            questions=[
                QuizResultQuestionModel(
                    questionId=str(quiz1.questions[0]["_id"]),
                    selectedAnswer=1,
                    correctAnswer=1,
                    isCorrect=True,
                    points=10
                ),
                QuizResultQuestionModel(
                    questionId=str(quiz1.questions[1]["_id"]),
                    selectedAnswer=0,
                    correctAnswer=0,
                    isCorrect=True,
                    points=5
                ),
                QuizResultQuestionModel(
                    questionId=str(quiz1.questions[2]["_id"]),
                    selectedAnswer=1,
                    correctAnswer=1,
                    isCorrect=True,
                    points=5
                )
            ],
            totalQuestions=3,
            attempted=3,
            correct=3,
            wrong=0,
            score=100.0,
            timeTaken=480,  # 8 minutes
            finishedBy="user"
        )
        result = db.quiz_results.insert_one({
            "_id": ObjectId(),
            **quiz_result1.model_dump()
        })
        print(f"✅ Quiz result 1 created: {result.inserted_id}")
        
        # Student 2 takes Quiz 1
        quiz_result2 = QuizResultModel(
            user=str(student2_id),
            subject=str(subject_id),
            unit=str(unit1_id),
            topic=str(topic1_id),
            quiz=str(topic1_content["quiz_id"]),
            questions=[
                QuizResultQuestionModel(
                    questionId=str(quiz1.questions[0]["_id"]),
                    selectedAnswer=2,  # Wrong answer
                    correctAnswer=1,
                    isCorrect=False,
                    points=0
                ),
                QuizResultQuestionModel(
                    questionId=str(quiz1.questions[1]["_id"]),
                    selectedAnswer=0,
                    correctAnswer=0,
                    isCorrect=True,
                    points=5
                ),
                QuizResultQuestionModel(
                    questionId=str(quiz1.questions[2]["_id"]),
                    selectedAnswer=1,
                    correctAnswer=1,
                    isCorrect=True,
                    points=5
                )
            ],
            totalQuestions=3,
            attempted=3,
            correct=2,
            wrong=1,
            score=50.0,
            timeTaken=720,  # 12 minutes
            finishedBy="user"
        )
        result = db.quiz_results.insert_one({
            "_id": ObjectId(),
            **quiz_result2.model_dump()
        })
        print(f"✅ Quiz result 2 created: {result.inserted_id}")
        
        print("\n🎉 All data successfully sent to MongoDB Atlas!")
        
        # Show final database statistics
        print("\n📊 Final Database Statistics:")
        collections = ['users', 'subjects', 'units', 'topics', 'notes', 'flashcards', 'quizzes', 'quiz_results']
        for collection in collections:
            count = db[collection].count_documents({})
            print(f"  {collection}: {count} documents")
        
        print(f"\n✅ Database: {db.name}")
        print("✅ All data is now persistent in your MongoDB Atlas!")
        
        return True
        
    except Exception as e:
        print(f"❌ Error sending data to MongoDB Atlas: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🚀 Sending comprehensive data to MongoDB Atlas...")
    success = send_data_to_mongodb_atlas()
    
    if success:
        print("\n🎉 SUCCESS! Data sent to your MongoDB Atlas database!")
        print("🔗 You can now see the data in your MongoDB Atlas dashboard")
    else:
        print("\n❌ FAILED! Check errors above")
    
    sys.exit(0 if success else 1)

    # Step 1: Upload document
    metadata = {
        "class_id": "grade12",
        "subject_id": "math_methods",
        "file_type": "curriculum"
    }
    upload_result = upload_document("snr_maths_methods_25_syll.pdf", metadata)
    subject_id = upload_result.get("subject_id") or metadata["subject_id"]

    # Step 2: Confirm chunking/embedding in vector DB
    print("\nChecking vector DB status...")
    vector_status = check_vector_db_status(subject_id)

    # Step 3: Trigger RAG content generation
    gen_result = trigger_content_generation("Mathematical Methods", "grade12")

    # Step 4: Poll for generation status
    print("\nWaiting for content generation to complete...")
    for _ in range(10):
        status = check_generation_status(subject_id)
        if status.get("status") == "completed":
            print("Content generation completed!")
            break
        time.sleep(5)
    else:
        print("Content generation not completed after waiting.")

    # Step 5: Retrieve all generated content
    all_content = get_all_content(subject_id)

    # Step 6: Print summary
    print("\nSummary:")
    print("Topics:", len(all_content.get("topics", [])))
    print("Flashcards:", len(all_content.get("flashcards", [])))
    print("Quizzes:", len(all_content.get("quizzes", [])))
    print("Notes:", len(all_content.get("notes", [])))
    print("Vector DB chunks:", vector_status.get("chunks", 0))
