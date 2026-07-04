from fastapi import APIRouter, HTTPException, Query
from app.database import db
from typing import Optional
from datetime import datetime

router = APIRouter()

@router.get("/subjects/{class_id}")
async def get_subjects(class_id: str):
    """
    Get all subjects for a class
    """
    try:
        subjects = list(db.subjects.find({"classId": class_id, "active": True}))
        for subject in subjects:
            subject['_id'] = str(subject['_id'])
        return {"subjects": subjects}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get subjects: {str(e)}")

@router.get("/content/{subject_id}")
async def get_content(subject_id: str, content_type: str = Query(default="all")):
    """
    Get generated content for a subject (quizzes, flashcards, notes)
    """
    try:
        result = {}
        
        if content_type in ["all", "quizzes"]:
            quizzes = list(db.generated_quizzes.find({"subject_id": subject_id}))
            for quiz in quizzes:
                quiz['_id'] = str(quiz['_id'])
                # Remove sensitive data for students
                if 'questions' in quiz:
                    for q in quiz['questions']:
                        if 'stepBySolution' in q:
                            del q['stepBySolution']  # Hide solutions initially
            result['quizzes'] = quizzes
        
        if content_type in ["all", "flashcards"]:
            flashcards = list(db.generated_flashcards.find({"subject_id": subject_id}))
            for fc in flashcards:
                fc['_id'] = str(fc['_id'])
            result['flashcards'] = flashcards
        
        if content_type in ["all", "notes"]:
            notes = list(db.generated_notes.find({"subject_id": subject_id}))
            for note in notes:
                note['_id'] = str(note['_id'])
            result['notes'] = notes
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get content: {str(e)}")

@router.get("/quiz/{quiz_id}")
async def get_quiz_details(quiz_id: str):
    """
    Get detailed quiz for taking
    """
    try:
        from bson import ObjectId
        quiz = db.generated_quizzes.find_one({"_id": ObjectId(quiz_id)})
        
        if not quiz:
            raise HTTPException(status_code=404, detail="Quiz not found")
        
        quiz['_id'] = str(quiz['_id'])
        
        # Remove solutions for quiz taking
        if 'questions' in quiz:
            for q in quiz['questions']:
                if 'correctAnswer' in q:
                    del q['correctAnswer']
                if 'stepBySolution' in q:
                    del q['stepBySolution']
                if 'explanation' in q:
                    del q['explanation']
        
        return quiz
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get quiz: {str(e)}")

@router.post("/quiz/{quiz_id}/submit")
async def submit_quiz(quiz_id: str, answers: dict):
    """
    Submit quiz answers and get results
    """
    try:
        from bson import ObjectId
        quiz = db.generated_quizzes.find_one({"_id": ObjectId(quiz_id)})
        
        if not quiz:
            raise HTTPException(status_code=404, detail="Quiz not found")
        
        # Calculate score
        total_questions = len(quiz.get('questions', []))
        correct_answers = 0
        total_points = 0
        earned_points = 0
        
        results = []
        
        for q in quiz.get('questions', []):
            question_id = q.get('questionId')
            student_answer = answers.get(question_id)
            correct_answer = q.get('correctAnswer')
            points = q.get('points', 1)
            
            is_correct = student_answer == correct_answer
            if is_correct:
                correct_answers += 1
                earned_points += points
            
            total_points += points
            
            results.append({
                'questionId': question_id,
                'studentAnswer': student_answer,
                'correctAnswer': correct_answer,
                'isCorrect': is_correct,
                'points': points if is_correct else 0,
                'explanation': q.get('explanation', ''),
                'stepBySolution': q.get('stepBySolution', '')
            })
        
        percentage = (correct_answers / total_questions) * 100 if total_questions > 0 else 0
        
        # Store student progress (you'd need student_id in real implementation)
        progress = {
            'quiz_id': quiz_id,
            'subject_id': quiz.get('subject_id'),
            'score': correct_answers,
            'total_questions': total_questions,
            'points_earned': earned_points,
            'total_points': total_points,
            'percentage': percentage,
            'answers': results,
            'completed_at': datetime.utcnow()
        }
        
        # db.student_progress.insert_one(progress)  # Uncomment when implementing student auth
        
        return {
            'score': correct_answers,
            'total_questions': total_questions,
            'points_earned': earned_points,
            'total_points': total_points,
            'percentage': percentage,
            'results': results
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to submit quiz: {str(e)}")

@router.get("/flashcards/{flashcard_set_id}")
async def get_flashcard_set(flashcard_set_id: str):
    """
    Get flashcard set for studying
    """
    try:
        from bson import ObjectId
        flashcard_set = db.generated_flashcards.find_one({"_id": ObjectId(flashcard_set_id)})
        
        if not flashcard_set:
            raise HTTPException(status_code=404, detail="Flashcard set not found")
        
        flashcard_set['_id'] = str(flashcard_set['_id'])
        return flashcard_set
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get flashcards: {str(e)}")

@router.get("/notes/{note_id}")
async def get_note(note_id: str):
    """
    Get detailed note content
    """
    try:
        from bson import ObjectId
        note = db.generated_notes.find_one({"_id": ObjectId(note_id)})
        
        if not note:
            raise HTTPException(status_code=404, detail="Note not found")
        
        note['_id'] = str(note['_id'])
        return note
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get note: {str(e)}")
