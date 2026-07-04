
from .quiz_generator import QuizGenerator
from .flashcard_generator import FlashcardGenerator
from .notes_generator import NotesGenerator
from .mathematical_quiz_generator import MathematicalQuizGenerator
from .mathematical_flashcard_generator import MathematicalFlashcardGenerator
from .mathematical_notes_generator import MathematicalNotesGenerator
from .vector_store import VectorStore
from app.models.document import ContentStatusModel
from app.database import db
from datetime import datetime
import re

class ContentGenerator:
    def __init__(self):
        # Original generators for fallback
        self.quiz_gen = QuizGenerator()
        self.flashcard_gen = FlashcardGenerator()
        self.notes_gen = NotesGenerator()
        
        # Mathematical generators for enhanced content
        self.math_quiz_gen = MathematicalQuizGenerator()
        self.math_flashcard_gen = MathematicalFlashcardGenerator()
        self.math_notes_gen = MathematicalNotesGenerator()
        
        self.vector_store = VectorStore()

    def auto_generate(self, subject_id, subject_type, status: ContentStatusModel):
        """
        Auto-generate all content types when all 3 document types are uploaded
        Uses mathematical generators for enhanced mathematical content
        """
        content_status = status.contentStatus
        if content_status.get('curriculum') and content_status.get('examPapers', 0) > 0 and content_status.get('referenceBooks', 0) > 0:
            
            # Retrieve relevant context from vector store
            context_query = f"Generate educational content for subject {subject_id}"
            chunks, _ = self.vector_store.search_similar(
                context_query, 
                top_k=20,
                metadata_filter={'subject_id': subject_id}
            )
            
            # Combine chunk texts for context
            context = " ".join([chunk.get('chunkText', '') for chunk in chunks])
            
            # Determine if this is mathematical content
            is_mathematical = self._is_mathematical_content(context, subject_type)
            
            # Generate content using appropriate generators
            if is_mathematical:
                quizzes = self.math_quiz_gen.generate(context, subject_type)
                flashcards = self.math_flashcard_gen.generate(context, subject_type)
                notes = self.math_notes_gen.generate(context, subject_type)
            else:
                # Fall back to original generators for non-mathematical content
                quizzes = self.quiz_gen.generate(context, subject_type)
                flashcards = self.flashcard_gen.generate(context)
                notes = self.notes_gen.generate(context)
            
            # Update generation status
            status.generationStatus = {
                'quizzes': 'completed',
                'flashcards': 'completed',
                'notes': 'completed',
                'lastGenerated': datetime.utcnow(),
                'generatorType': 'mathematical' if is_mathematical else 'general'
            }
            
            # Store generated content in database
            self._store_generated_content(subject_id, quizzes, flashcards, notes)
            
            return {
                'quizzes': quizzes,
                'flashcards': flashcards,
                'notes': notes,
                'status': status,
                'success': True
            }
        else:
            return {
                'error': 'All required documents not uploaded for this subject.',
                'success': False,
                'required': {
                    'curriculum': content_status.get('curriculum', False),
                    'examPapers': content_status.get('examPapers', 0),
                    'referenceBooks': content_status.get('referenceBooks', 0)
                }
            }
    
    def _is_mathematical_content(self, context: str, subject_type: str) -> bool:
        """
        Determine if the content is mathematical and should use mathematical generators
        """
        # Check subject type first
        mathematical_subjects = [
            'mathematics', 'math', 'calculus', 'algebra', 'geometry', 'trigonometry',
            'statistics', 'probability', 'mathematical methods', 'pure mathematics',
            'applied mathematics', 'analysis', 'linear algebra', 'differential equations'
        ]
        
        if any(subject.lower() in subject_type.lower() for subject in mathematical_subjects):
            return True
        
        # Check content for mathematical indicators
        mathematical_patterns = [
            r'd[a-zA-Z]/d[a-zA-Z]',  # derivatives
            r'∫.*?d[a-zA-Z]',         # integrals
            r'[a-zA-Z]\^[0-9\-\+]',   # exponents
            r'[a-zA-Z]\([a-zA-Z,\s]*\)',  # functions
            r'P\([^)]+\)',            # probability
            r'σ[²₂]?',                # standard deviation
            r'μ',                     # mean
            r'√\([^)]+\)',            # square roots
            r'sin\(|cos\(|tan\(',     # trigonometric functions
            r'log\(|ln\(',            # logarithms
            r'lim\s*\w+→',            # limits
            r'[a-zA-Z]\s*=\s*[^=\n]{1,50}',  # equations
        ]
        
        for pattern in mathematical_patterns:
            if re.search(pattern, context, re.IGNORECASE):
                return True
        
        # Check for mathematical keywords
        mathematical_keywords = [
            'derivative', 'integral', 'limit', 'function', 'equation', 'formula',
            'probability', 'statistics', 'mean', 'median', 'variance', 'distribution',
            'matrix', 'vector', 'determinant', 'logarithm', 'exponential', 'polynomial',
            'calculus', 'algebra', 'geometry', 'trigonometry', 'theorem', 'proof',
            'differential', 'integration', 'differentiation', 'optimization'
        ]
        
        keyword_count = sum(1 for keyword in mathematical_keywords 
                          if re.search(rf'\b{keyword}\b', context, re.IGNORECASE))
        
        # If more than 3 mathematical keywords found, consider it mathematical content
        return keyword_count >= 3
    
    def _store_generated_content(self, subject_id, quizzes, flashcards, notes):
        """
        Store generated content in MongoDB collections
        """
        # Store quizzes
        if quizzes:
            quiz_collection = db.generated_quizzes
            quiz_doc = {
                'subject_id': subject_id,
                'quiz_type': 'auto_generated',
                'questions': quizzes,
                'total_questions': len(quizzes),
                'generated_at': datetime.utcnow()
            }
            quiz_collection.insert_one(quiz_doc)
        
        # Store flashcards
        if flashcards:
            flashcard_collection = db.generated_flashcards
            flashcard_doc = {
                'subject_id': subject_id,
                'cards': flashcards,
                'total_cards': len(flashcards),
                'generated_at': datetime.utcnow()
            }
            flashcard_collection.insert_one(flashcard_doc)
        
        # Store notes
        if notes:
            notes_collection = db.generated_notes
            notes_doc = {
                'subject_id': subject_id,
                'content': notes,
                'generated_at': datetime.utcnow()
            }
            notes_collection.insert_one(notes_doc)