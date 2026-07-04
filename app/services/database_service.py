"""
Enhanced database service for ensuring complete subject data is saved
according to the proper schema structure
"""
import json
import logging
from datetime import datetime
from bson import ObjectId
from pymongo import MongoClient
from app.database import db

class DatabaseService:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def save_complete_subject_data(self, subject_data, class_id="grade12"):
        """
        Save complete subject data with proper hierarchical structure:
        Subject → Unit → Topic → Content (Flashcards, Quizzes, Notes)
        """
        try:
            # 1. Create/Update Subject
            subject_id = self._create_or_update_subject(subject_data, class_id)
            
            # 2. Create Units for the subject
            unit_ids = self._create_units(subject_id, subject_data.get('units', []))
            
            # 3. Create Topics for each unit
            topic_ids = []
            for unit_data in subject_data.get('units', []):
                topics = self._create_topics(subject_id, unit_data.get('unit_id'), unit_data.get('topics', []))
                topic_ids.extend(topics)
            
            # 4. Save Content for each topic
            content_summary = self._save_topic_content(subject_id, topic_ids, subject_data.get('content', {}))
            
            self.logger.info(f"Successfully saved complete subject data for {subject_id}")
            return {
                "success": True,
                "subject_id": str(subject_id),
                "units_created": len(unit_ids),
                "topics_created": len(topic_ids),
                "content_summary": content_summary
            }
            
        except Exception as e:
            self.logger.error(f"Error saving subject data: {e}")
            return {"success": False, "error": str(e)}
    
    def _create_or_update_subject(self, subject_data, class_id):
        """Create or update subject with proper schema"""
        subject_doc = {
            "name": subject_data.get('name', 'Mathematical Methods'),
            "description": subject_data.get('description', 'Comprehensive mathematical methods curriculum'),
            "icon": subject_data.get('icon', 'math-icon'),
            "classId": class_id,
            "curriculums": subject_data.get('curriculums', ''),
            "notes": subject_data.get('notes', []),
            "pastExamPapers": subject_data.get('pastExamPapers', []),
            "units": [],  # Will be populated after unit creation
            "createdBy": ObjectId("000000000000000000000001"),  # Default admin ID
            "createdAt": datetime.utcnow(),
            "updatedAt": datetime.utcnow()
        }
        
        # Check if subject exists
        existing = db.Subject.find_one({
            "name": subject_doc["name"], 
            "classId": class_id
        })
        
        if existing:
            db.Subject.update_one(
                {"_id": existing["_id"]},
                {"$set": {**subject_doc, "updatedAt": datetime.utcnow()}}
            )
            return existing["_id"]
        else:
            result = db.Subject.insert_one(subject_doc)
            return result.inserted_id
    
    def _create_units(self, subject_id, units_data):
        """Create units for the subject"""
        unit_ids = []
        
        for unit_data in units_data:
            unit_doc = {
                "subject": ObjectId(subject_id),
                "name": unit_data.get('name', f"Unit {len(unit_ids) + 1}"),
                "description": unit_data.get('description', 'Unit description'),
                "topics": [],  # Will be populated after topic creation
                "createdAt": datetime.utcnow(),
                "updatedAt": datetime.utcnow()
            }
            
            result = db.Unit.insert_one(unit_doc)
            unit_ids.append(result.inserted_id)
            unit_data['unit_id'] = result.inserted_id  # Store for topic creation
        
        # Update subject with unit references
        db.Subject.update_one(
            {"_id": ObjectId(subject_id)},
            {"$set": {"units": unit_ids}}
        )
        
        return unit_ids
    
    def _create_topics(self, subject_id, unit_id, topics_data):
        """Create topics for a unit"""
        topic_ids = []
        
        for topic_data in topics_data:
            topic_doc = {
                "unit": ObjectId(unit_id),
                "subject": ObjectId(subject_id),
                "name": topic_data.get('name', f"Topic {len(topic_ids) + 1}"),
                "description": topic_data.get('description', 'Topic description'),
                "notes": [],  # Will be populated with note references
                "flashcards": [],  # Will be populated with flashcard references
                "quizzes": [],  # Will be populated with quiz references
                "createdAt": datetime.utcnow(),
                "updatedAt": datetime.utcnow()
            }
            
            result = db.Topic.insert_one(topic_doc)
            topic_ids.append(result.inserted_id)
            topic_data['topic_id'] = result.inserted_id  # Store for content creation
        
        # Update unit with topic references
        db.Unit.update_one(
            {"_id": ObjectId(unit_id)},
            {"$set": {"topics": topic_ids}}
        )
        
        return topic_ids
    
    def _save_topic_content(self, subject_id, topic_ids, content_data):
        """Save flashcards, quizzes, and notes for topics"""
        content_summary = {
            "flashcards": 0,
            "quizzes": 0, 
            "notes": 0
        }
        
        # Get all content topics from the structure
        content_topics = content_data.get('topics', [])
        
        # Create a mapping of topic names to their generated content
        content_by_name = {}
        for topic_content in content_topics:
            content_by_name[topic_content.get('name')] = topic_content
        
        # Find units and their topics to get topic_ids
        for unit_data in content_data.get('units', []):
            unit_id = unit_data.get('unit_id')
            
            for topic_data in unit_data.get('topics', []):
                topic_id = topic_data.get('topic_id')
                topic_name = topic_data.get('name')
                
                # Get the generated content for this topic
                topic_content = content_by_name.get(topic_name, {})
                
                if topic_id:
                    # Debug logging
                    self.logger.info(f"Saving content for topic {topic_name} (ID: {topic_id})")
                    self.logger.info(f"Flashcards to save: {len(topic_content.get('flashcards', []))}")
                    self.logger.info(f"Quizzes to save: {len(topic_content.get('quizzes', []))}")
                    self.logger.info(f"Notes to save: {len(topic_content.get('notes', []))}")
                    
                    # Save flashcards
                    flashcard_ids = self._save_flashcards(
                        subject_id, unit_id, topic_id, 
                        topic_content.get('flashcards', [])
                    )
                    content_summary["flashcards"] += len(flashcard_ids)
                    self.logger.info(f"Saved {len(flashcard_ids)} flashcards")
                    
                    # Save quizzes
                    quiz_ids = self._save_quizzes(
                        subject_id, unit_id, topic_id, 
                        topic_content.get('quizzes', [])
                    )
                    content_summary["quizzes"] += len(quiz_ids)
                    self.logger.info(f"Saved {len(quiz_ids)} quizzes")
                    
                    # Save notes
                    note_ids = self._save_notes(
                        subject_id, unit_id, topic_id, 
                        topic_content.get('notes', [])
                    )
                    content_summary["notes"] += len(note_ids)
                    self.logger.info(f"Saved {len(note_ids)} notes")
                    
                    # Update topic with content references
                    db.Topic.update_one(
                        {"_id": ObjectId(topic_id)},
                        {"$set": {
                            "flashcards": flashcard_ids,
                            "quizzes": quiz_ids,
                            "notes": note_ids
                        }}
                    )
        
        return content_summary
    
    def _save_flashcards(self, subject_id, unit_id, topic_id, flashcards_data):
        """Save flashcards with proper schema"""
        flashcard_ids = []
        
        for flashcard in flashcards_data:
            # Handle both dict and direct string formats
            if isinstance(flashcard, dict):
                question = flashcard.get('question', flashcard.get('front', ''))
                answer = flashcard.get('answer', flashcard.get('back', ''))
            else:
                question = str(flashcard)
                answer = 'Generated flashcard content'
                
            flashcard_doc = {
                "topic": ObjectId(topic_id),
                "unit": ObjectId(unit_id),
                "subject": ObjectId(subject_id),
                "question": question,
                "answer": answer,
                "createdBy": ObjectId("000000000000000000000001"),  # Default admin ID
                "createdAt": datetime.utcnow(),
                "updatedAt": datetime.utcnow()
            }
            
            if question and answer:  # Only save if we have valid content
                result = db.Flashcard.insert_one(flashcard_doc)
                flashcard_ids.append(result.inserted_id)
        
        return flashcard_ids
    
    def _save_quizzes(self, subject_id, unit_id, topic_id, quizzes_data):
        """Save quizzes with proper schema - ensure 5 options for MCQ"""
        quiz_ids = []
        
        for quiz in quizzes_data:
            # Process questions to ensure proper format
            processed_questions = []
            questions = quiz.get('questions', [])
            
            for q in questions:
                # Handle different question formats
                if isinstance(q, dict):
                    question_text = q.get('question', q.get('questionText', ''))
                    question_type = q.get('questionType', q.get('type', 'mcq'))
                    options = q.get('options', [])
                    correct_answer = q.get('correctAnswer', '')
                    points = q.get('points', 2)
                else:
                    question_text = str(q)
                    question_type = 'short_answer'
                    options = []
                    correct_answer = 'Generated answer'
                    points = 2
                
                if question_text:  # Only process valid questions
                    question_doc = {
                        "question": question_text,
                        "options": self._ensure_proper_options(question_type, options),
                        "correctAnswer": self._get_correct_answer_index(options, correct_answer),
                        "points": points
                    }
                    processed_questions.append(question_doc)
            
            if processed_questions:  # Only save if we have valid questions
                quiz_doc = {
                    "topic": ObjectId(topic_id),
                    "unit": ObjectId(unit_id),
                    "subject": ObjectId(subject_id),
                    "title": quiz.get('title', f"Quiz for topic {topic_id}"),
                    "questions": processed_questions,
                    "createdBy": ObjectId("000000000000000000000001"),  # Default admin ID
                    "createdAt": datetime.utcnow(),
                    "updatedAt": datetime.utcnow()
                }
                
                result = db.Quiz.insert_one(quiz_doc)
                quiz_ids.append(result.inserted_id)
        
        return quiz_ids
    
    def _save_notes(self, subject_id, unit_id, topic_id, notes_data):
        """Save notes with proper schema"""
        note_ids = []
        
        for note in notes_data:
            # Handle different note formats
            if isinstance(note, dict):
                title = note.get('title', f"Notes for topic {topic_id}")
                content = note.get('content', '')
                
                # Handle nested content structure
                if isinstance(content, dict):
                    content = json.dumps(content, indent=2)
                elif not isinstance(content, str):
                    content = str(content)
            else:
                title = f"Notes for topic {topic_id}"
                content = str(note)
            
            if content:  # Only save if we have valid content
                note_doc = {
                    "topic": ObjectId(topic_id),
                    "unit": ObjectId(unit_id),
                    "subject": ObjectId(subject_id),
                    "title": title,
                    "content": content,
                    "createdBy": ObjectId("000000000000000000000001"),  # Default admin ID
                    "createdAt": datetime.utcnow(),
                    "updatedAt": datetime.utcnow()
                }
                
                result = db.Note.insert_one(note_doc)
                note_ids.append(result.inserted_id)
        
        return note_ids
    
    def _ensure_proper_options(self, question_type, options):
        """Ensure quiz options follow schema requirements"""
        if question_type == 'mcq':
            # Ensure exactly 5 options
            if not options or len(options) < 5:
                default_options = ["Option A", "Option B", "Option C", "Option D", "Option E"]
                if options:
                    for i, opt in enumerate(options[:5]):
                        default_options[i] = opt
                return default_options
            else:
                return options[:5]  # Take first 5 if more than 5
        elif question_type == 'true_false':
            return ["True", "False"]
        else:
            return options if options else []
    
    def _get_correct_answer_index(self, options, correct_answer):
        """Get the index of correct answer for quiz schema"""
        if not options or not correct_answer:
            return 0
        
        # Try to find exact match
        for i, option in enumerate(options):
            if str(option).lower().strip() == str(correct_answer).lower().strip():
                return i
        
        # If no exact match, return 0 (first option)
        return 0

# Global instance
database_service = DatabaseService()
