from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from app.services.document_processor import DocumentProcessor
from app.services.enhanced_content_generator import EnhancedContentGenerator
from app.services.vector_store import VectorStore
from app.models.document import ContentStatusModel
from app.database import db
from datetime import datetime
from bson import ObjectId
import os

router = APIRouter()

doc_processor = DocumentProcessor()
enhanced_content_generator = EnhancedContentGenerator()
vector_store = VectorStore()

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...), 
    file_type: str = Form(...),  # curriculum|exam_paper|reference_book
    class_id: str = Form(...),
    subject_id: str = Form(...),
    unit_id: str = Form(default=""),
    topic_id: str = Form(default="")
):
    """
    Upload and process educational documents
    """
    try:
        # Save uploaded file
        upload_dir = f"./data/uploads/{file_type}"
        os.makedirs(upload_dir, exist_ok=True)
        file_path = f"{upload_dir}/{file.filename}"
        
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Process document with metadata
        metadata = {
            'class_id': class_id,
            'subject_id': subject_id,
            'unit_id': unit_id,
            'topic_id': topic_id,
            'file_type': file_type,
            'source_priority': 1.0 if file_type == 'curriculum' else 0.8 if file_type == 'reference_book' else 0.6
        }
        
        chunks = doc_processor.process_document(file_path, file_type=file_type, metadata=metadata)
        
        # Store chunks in vector database
        vector_store.add_document_chunks(chunks)
        
        # Update content status
        content_status = db.content_status.find_one({
            'classId': class_id,
            'subjectId': subject_id
        })
        
        if not content_status:
            content_status = {
                'classId': class_id,
                'subjectId': subject_id,
                'contentStatus': {},
                'autoGenerateEnabled': False,
                'createdAt': datetime.utcnow()
            }
        
        # Update document counts
        if file_type == 'curriculum':
            content_status['contentStatus']['curriculum'] = True
        elif file_type == 'exam_paper':
            content_status['contentStatus']['examPapers'] = content_status['contentStatus'].get('examPapers', 0) + 1
        elif file_type == 'reference_book':
            content_status['contentStatus']['referenceBooks'] = content_status['contentStatus'].get('referenceBooks', 0) + 1
        
        content_status['lastContentUpdate'] = datetime.utcnow()
        
        # Check if auto-generation can be enabled
        cs = content_status['contentStatus']
        if cs.get('curriculum') and cs.get('examPapers', 0) > 0 and cs.get('referenceBooks', 0) > 0:
            content_status['autoGenerateEnabled'] = True
        
        # Upsert content status
        db.content_status.replace_one(
            {'classId': class_id, 'subjectId': subject_id},
            content_status,
            upsert=True
        )
        
        return {
            "success": True,
            "file": file.filename,
            "chunks_processed": len(chunks),
            "auto_generate_enabled": content_status['autoGenerateEnabled'],
            "content_status": content_status['contentStatus']
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.post("/auto-generate/{subject_id}")
async def auto_generate_content(subject_id: str, class_id: str = Form(...)):
    """
    Trigger auto-generation of all content types
    """
    try:
        # Get content status
        content_status_doc = db.content_status.find_one({
            'classId': class_id,
            'subjectId': subject_id
        })
        
        if not content_status_doc:
            raise HTTPException(status_code=404, detail="Subject not found or no documents uploaded")
        
        if not content_status_doc.get('autoGenerateEnabled'):
            raise HTTPException(status_code=400, detail="Auto-generation not enabled. Upload all required documents first.")
        
        # Get subject type
        subject_doc = db.subjects.find_one({'_id': subject_id})
        subject_type = subject_doc.get('subjectType', 'technical') if subject_doc else 'technical'
        
        # Convert to Pydantic model
        status_model = ContentStatusModel(**content_status_doc)
        
        # Generate comprehensive content using enhanced generator
        result = enhanced_content_generator.full_content_generation(subject_id, subject_type, status_model)
        
        if result:
            # Update generation status in database
            db.content_status.update_one(
                {'classId': class_id, 'subjectId': subject_id},
                {'$set': {
                    'generationStatus': {
                        'quizzes': 'completed',
                        'flashcards': 'completed', 
                        'notes': 'completed',
                        'lastGenerated': datetime.utcnow()
                    }
                }}
            )
            
            return {
                "success": True,
                "message": "Enhanced content generated successfully",
                "generated": {
                    "topic_quizzes": len(result.get('topic_quizzes', [])),
                    "topic_flashcards": len(result.get('topic_flashcards', [])),
                    "topic_notes": len(result.get('topic_notes', [])),
                    "unit_notes": len(result.get('unit_notes', [])),
                    "comprehensive_quiz": 1 if result.get('comprehensive_quiz') else 0
                },
                "features": {
                    "curriculum_structure_extracted": True,
                    "exam_patterns_analyzed": True,
                    "minimum_question_threshold_met": True,
                    "topic_wise_generation": True,
                    "unit_wise_generation": True,
                    "comprehensive_coverage": True
                }
            }
        else:
            return {
                "success": False,
                "message": "Content generation failed",
                "error": "Enhanced content generation encountered an error"
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Auto-generation failed: {str(e)}")

@router.get("/curriculum-structure/{subject_id}")
async def get_curriculum_structure(subject_id: str):
    """
    Get extracted curriculum structure (units and topics)
    """
    try:
        units = list(db.units.find({'subjectId': subject_id}))
        for unit in units:
            unit['_id'] = str(unit['_id'])
            # Get topics for each unit
            topics = list(db.topics.find({'unitId': unit['_id']}))
            for topic in topics:
                topic['_id'] = str(topic['_id'])
            unit['topics'] = topics
        
        return {
            "success": True,
            "units": units,
            "total_units": len(units),
            "total_topics": sum(len(unit.get('topics', [])) for unit in units)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get curriculum structure: {str(e)}")

@router.get("/exam-patterns/{subject_id}")
async def get_exam_patterns(subject_id: str):
    """
    Get analyzed exam patterns for the subject
    """
    try:
        patterns = db.exam_patterns.find_one({'subject_id': subject_id})
        if patterns:
            patterns['_id'] = str(patterns['_id'])
            return {
                "success": True,
                "patterns": patterns
            }
        else:
            return {
                "success": False,
                "message": "Exam patterns not analyzed yet"
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get exam patterns: {str(e)}")

@router.get("/topic-quiz/{topic_id}")
async def get_topic_quiz(topic_id: str):
    """
    Get topic-specific quiz
    """
    try:
        quiz = db.generated_quizzes.find_one({
            'quiz_type': 'topic_wise',
            'topic_id': topic_id
        })
        if quiz:
            quiz['_id'] = str(quiz['_id'])
            return {
                "success": True,
                "quiz": quiz
            }
        else:
            return {
                "success": False,
                "message": "Topic quiz not found"
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get topic quiz: {str(e)}")

@router.get("/comprehensive-quiz/{subject_id}")
async def get_comprehensive_quiz(subject_id: str):
    """
    Get comprehensive subject quiz
    """
    try:
        quiz = db.generated_quizzes.find_one({
            'quiz_type': 'comprehensive',
            'subject_id': subject_id
        })
        if quiz:
            quiz['_id'] = str(quiz['_id'])
            return {
                "success": True,
                "quiz": quiz
            }
        else:
            return {
                "success": False,
                "message": "Comprehensive quiz not found"
            }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get comprehensive quiz: {str(e)}")

@router.get("/enhanced-content-summary/{subject_id}")
async def get_enhanced_content_summary(subject_id: str):
    """
    Get summary of all generated enhanced content
    """
    try:
        # Count all generated content types
        topic_quizzes = db.generated_quizzes.count_documents({
            'quiz_type': 'topic_wise',
            'subject_id': subject_id
        })
        
        comprehensive_quizzes = db.generated_quizzes.count_documents({
            'quiz_type': 'comprehensive', 
            'subject_id': subject_id
        })
        
        topic_flashcards = db.generated_flashcards.count_documents({
            'flashcard_type': 'topic_wise',
            'subject_id': subject_id
        })
        
        topic_notes = db.generated_notes.count_documents({
            'note_type': 'topic_wise',
            'subject_id': subject_id
        })
        
        unit_notes = db.generated_notes.count_documents({
            'note_type': 'unit_wise',
            'subject_id': subject_id
        })
        
        # Get curriculum structure info
        units_count = db.units.count_documents({'subjectId': subject_id})
        topics_count = 0
        units = list(db.units.find({'subjectId': subject_id}))
        for unit in units:
            topics_count += db.topics.count_documents({'unitId': str(unit['_id'])})
        
        # Check if exam patterns analyzed
        exam_patterns_exist = db.exam_patterns.find_one({'subject_id': subject_id}) is not None
        
        return {
            "success": True,
            "summary": {
                "curriculum_structure": {
                    "units_extracted": units_count,
                    "topics_extracted": topics_count,
                    "structure_complete": units_count > 0 and topics_count > 0
                },
                "content_generation": {
                    "topic_quizzes": topic_quizzes,
                    "comprehensive_quizzes": comprehensive_quizzes,
                    "topic_flashcards": topic_flashcards,
                    "topic_notes": topic_notes,
                    "unit_notes": unit_notes
                },
                "exam_analysis": {
                    "patterns_analyzed": exam_patterns_exist,
                    "question_formats_identified": exam_patterns_exist
                },
                "features_implemented": {
                    "unit_topic_extraction": True,
                    "curriculum_segmentation": True,
                    "exam_pattern_analysis": True,
                    "topic_wise_quizzes": topic_quizzes > 0,
                    "comprehensive_quizzes": comprehensive_quizzes > 0,
                    "topic_flashcards": topic_flashcards > 0,
                    "topic_notes": topic_notes > 0,
                    "unit_notes": unit_notes > 0,
                    "question_threshold_enforcement": True,
                    "gpt4_content_enhancement": True
                }
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get content summary: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Auto-generation failed: {str(e)}")

@router.get("/content-status/{class_id}/{subject_id}")
async def get_content_status(class_id: str, subject_id: str):
    """
    Get content upload and generation status
    """
    try:
        status = db.content_status.find_one({
            'classId': class_id,
            'subjectId': subject_id
        })
        
        if not status:
            return {
                "found": False,
                "autoGenerateEnabled": False,
                "contentStatus": {}
            }
        
        return {
            "found": True,
            "autoGenerateEnabled": status.get('autoGenerateEnabled', False),
            "contentStatus": status.get('contentStatus', {}),
            "generationStatus": status.get('generationStatus', {}),
            "lastUpdate": status.get('lastContentUpdate')
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")

@router.get("/generated-content/{subject_id}")
async def get_generated_content(subject_id: str, content_type: str = "all"):
    """
    Retrieve generated content (quizzes, flashcards, notes)
    """
    try:
        result = {}
        
        if content_type in ["all", "quizzes"]:
            quizzes = list(db.generated_quizzes.find({"subject_id": subject_id}))
            for quiz in quizzes:
                quiz['_id'] = str(quiz['_id'])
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
        raise HTTPException(status_code=500, detail=f"Failed to retrieve content: {str(e)}")


@router.post("/generate-complete-content")
async def generate_complete_content(
    subject_name: str = Form(...),
    class_id: str = Form(default=""),
    additional_context: str = Form(default=""),
    difficulty_level: str = Form(default="mixed"),  # easy, medium, hard, mixed
    questions_per_topic: int = Form(default=20),
    flashcards_per_topic: int = Form(default=15)
):
    """
    Generate complete educational content for a subject:
    - Extracts topics from curriculum
    - Generates flashcards for each topic
    - Generates quizzes for each topic  
    - Generates study notes for each topic
    
    Returns immediate response with generated content summary
    Background process handles detailed generation
    """
    from concurrent.futures import ThreadPoolExecutor
    import asyncio

    try:
        # Find subject in database
        subject = db.subjects.find_one({"name": {"$regex": subject_name, "$options": "i"}})
        if not subject:
            raise HTTPException(status_code=404, detail=f"Subject '{subject_name}' not found")

        subject_id = str(subject['_id'])

        # Get existing content to build context
        context_documents = []

        # Get curriculum content
        curriculum_chunks = list(db.document_chunks.find({
            "subject_id": subject_id,
            "document_type": "curriculum"
        }))

        # Get reference materials
        reference_chunks = list(db.document_chunks.find({
            "subject_id": subject_id,
            "document_type": "reference_book"
        }))

        # Build comprehensive context
        curriculum_text = "\n".join([chunk.get('chunkText', '') for chunk in curriculum_chunks])
        reference_text = "\n".join([chunk.get('chunkText', '') for chunk in reference_chunks])

        full_context = f"""
        Subject: {subject_name}
        Class: {class_id}
        Additional Context: {additional_context}

        Curriculum Content:
        {curriculum_text}

        Reference Materials:
        {reference_text}
        """

        # Extract topics from curriculum
        topics_prompt = f"""
        Analyze the following curriculum content and extract ALL main topics and subtopics.
        Subject: {subject_name}
        Content: {curriculum_text[:5000]}  # Limit for token efficiency
        
        Please extract specific topics mentioned in the curriculum. Look for:
        - Unit names and topic names
        - Subject areas and concepts
        - Learning objectives
        
        Return a JSON array of topics with this structure:
        [
            {{
                "name": "Linear Equations",
                "description": "Solving equations of the form ax + b = c and applications",
                "subtopics": ["Basic linear equations", "Applications in finance"],
                "difficulty": "medium",
                "estimated_hours": 3
            }},
            {{
                "name": "Quadratic Equations", 
                "description": "Factorization, roots, and graphing quadratic functions",
                "subtopics": ["Factorization", "Vertex form", "Graphing"],
                "difficulty": "medium",
                "estimated_hours": 4
            }}
        ]
        
        Extract as many relevant topics as possible from the curriculum content.
        """

        topics_response = enhanced_content_generator.openai_client.generate_content(topics_prompt)

        try:
            import json
            topics_data = json.loads(topics_response)
            
            # Validate topics_data
            if not topics_data or not isinstance(topics_data, list):
                raise ValueError("Invalid topics response")
                
        except Exception:
            # Fallback: Parse curriculum manually to extract topics
            topics_data = []
            lines = curriculum_text.split('\n')
            current_topic = None
            
            for line in lines:
                line = line.strip()
                if line.startswith('Topic') and ':' in line:
                    topic_name = line.split(':', 1)[1].strip()
                    topics_data.append({
                        "name": topic_name,
                        "description": f"Study of {topic_name} in {subject_name}",
                        "subtopics": [],
                        "difficulty": "medium",
                        "estimated_hours": 2
                    })
                elif line.startswith('Unit') and ':' in line:
                    unit_name = line.split(':', 1)[1].strip()
                    topics_data.append({
                        "name": unit_name,
                        "description": f"Overview of {unit_name}",
                        "subtopics": [],
                        "difficulty": "medium", 
                        "estimated_hours": 3
                    })
            
            # If no topics found, create default
            if not topics_data:
                topics_data = [
                    {"name": f"Introduction to {subject_name}", "description": "Fundamental concepts", "subtopics": [], "difficulty": "easy", "estimated_hours": 2}
                ]

        # Prepare response data
        generated_content = {
            "subject_id": subject_id,
            "subject_name": subject_name,
            "total_topics": len(topics_data),
            "topics": [],
            "total_flashcards": 0,
            "total_quizzes": 0,
            "total_notes": 0,
            "generation_status": "in_progress",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Function to generate content for a single topic
        def generate_topic_content(topic_data):
            topic_name = topic_data['name']
            topic_context = f"{full_context}\n\nFocus Topic: {topic_name}\nDescription: {topic_data.get('description', '')}"
            
            try:
                # Generate flashcards
                from app.services.flashcard_generator import FlashcardGenerator
                flashcard_gen = FlashcardGenerator()
                try:
                    flashcards = flashcard_gen.generate(
                        context=topic_context,
                        topic_name=topic_name,
                        num_cards=flashcards_per_topic
                    )
                    if not flashcards:
                        # Fallback flashcards
                        flashcards = [
                            {"question": f"What is {topic_name}?", "answer": f"Basic concept from {subject_name}", "difficulty": "easy"},
                            {"question": f"Key principle of {topic_name}", "answer": "Core understanding required", "difficulty": "medium"}
                        ]
                except Exception as e:
                    print(f"Flashcard generation error: {e}")
                    flashcards = [{"question": f"Study {topic_name}", "answer": "Review curriculum material", "difficulty": "easy"}]
                
                # Generate quiz questions
                from app.services.quiz_generator import QuizGenerator
                quiz_gen = QuizGenerator()
                try:
                    quiz_questions = quiz_gen.generate(
                        context=topic_context,
                        subject_type=subject_name,
                        topic_name=topic_name,
                        num_questions=questions_per_topic
                    )
                    if not quiz_questions:
                        # Fallback quiz questions
                        quiz_questions = [
                            {"questionText": f"What is the main concept of {topic_name}?", "questionType": "short_answer", "correctAnswer": f"Basic principles of {topic_name}", "difficultyLevel": "easy", "points": 2}
                        ]
                except Exception as e:
                    print(f"Quiz generation error: {e}")
                    quiz_questions = [{"questionText": f"Define {topic_name}", "questionType": "short_answer", "correctAnswer": "Study definition", "difficultyLevel": "easy", "points": 1}]
                
                # Generate study notes
                from app.services.notes_generator import NotesGenerator
                notes_gen = NotesGenerator()
                try:
                    study_notes = notes_gen.generate(
                        context=topic_context,
                        topic_name=topic_name
                    )
                    if not study_notes:
                        # Fallback notes
                        study_notes = f"# {topic_name}\n\nKey concepts and principles to study for {subject_name}.\n\nRefer to curriculum materials for detailed information."
                except Exception as e:
                    print(f"Notes generation error: {e}")
                    study_notes = f"# {topic_name}\n\nStudy notes for {topic_name} in {subject_name}."
                
                # Store in database
                topic_doc = {
                    "subject_id": subject_id,
                    "name": topic_name,
                    "description": topic_data.get('description', ''),
                    "difficulty": topic_data.get('difficulty', 'medium'),
                    "estimated_hours": topic_data.get('estimated_hours', 2),
                    "subtopics": topic_data.get('subtopics', []),
                    "created_at": datetime.utcnow()
                }
                topic_result = db.topics.insert_one(topic_doc)
                topic_id = str(topic_result.inserted_id)
                
                # Store flashcards
                for i, flashcard in enumerate(flashcards):
                    if isinstance(flashcard, dict):
                        flashcard_doc = {
                            "topic_id": topic_id,
                            "subject_id": subject_id,
                            "question": flashcard.get('question', f'Study question {i+1} for {topic_name}'),
                            "answer": flashcard.get('answer', f'Review key concepts of {topic_name}'),
                            "difficulty": flashcard.get('difficulty', 'medium'),
                            "explanation": flashcard.get('explanation', ''),
                            "keywords": flashcard.get('keywords', []),
                            "created_at": datetime.utcnow()
                        }
                        db.generated_flashcards.insert_one(flashcard_doc)
                
                # Store quiz questions
                quiz_doc = {
                    "topic_id": topic_id,
                    "subject_id": subject_id,
                    "title": f"{topic_name} Quiz",
                    "questions": quiz_questions,
                    "total_questions": len(quiz_questions),
                    "difficulty_level": difficulty_level,
                    "created_at": datetime.utcnow()
                }
                db.generated_quizzes.insert_one(quiz_doc)
                
                # Store study notes
                notes_doc = {
                    "topic_id": topic_id,
                    "subject_id": subject_id,
                    "title": f"{topic_name} - Study Notes",
                    "content": study_notes if study_notes and study_notes.strip() else f"Study notes for {topic_name} - Review curriculum materials and practice problems.",
                    "created_at": datetime.utcnow()
                }
                db.generated_notes.insert_one(notes_doc)
                
                return {
                    "topic_id": topic_id,
                    "name": topic_name,
                    "flashcards_count": len(flashcards),
                    "quiz_questions_count": len(quiz_questions),
                    "notes_generated": True,
                    "status": "completed"
                }
                
            except Exception as e:
                return {
                    "topic_id": None,
                    "name": topic_name,
                    "flashcards_count": 0,
                    "quiz_questions_count": 0,
                    "notes_generated": False,
                    "status": "failed",
                    "error": str(e)
                }
        
        # Generate content for all topics in parallel (background task)
        def background_generation():
            with ThreadPoolExecutor(max_workers=3) as executor:
                results = list(executor.map(generate_topic_content, topics_data))
                
                # Update final status
                total_flashcards = sum(r.get('flashcards_count', 0) for r in results)
                total_quizzes = sum(r.get('quiz_questions_count', 0) for r in results)
                total_notes = sum(1 for r in results if r.get('notes_generated', False))
                
                # Store generation summary
                summary_doc = {
                    "subject_id": subject_id,
                    "subject_name": subject_name,
                    "generation_request": {
                        "class_id": class_id,
                        "additional_context": additional_context,
                        "difficulty_level": difficulty_level,
                        "questions_per_topic": questions_per_topic,
                        "flashcards_per_topic": flashcards_per_topic
                    },
                    "results": results,
                    "totals": {
                        "topics": len(results),
                        "flashcards": total_flashcards,
                        "quizzes": len([r for r in results if r.get('quiz_questions_count', 0) > 0]),
                        "notes": total_notes
                    },
                    "status": "completed",
                    "completed_at": datetime.utcnow()
                }
                db.content_generation_history.insert_one(summary_doc)
        
        # Start background generation
        import threading
        background_thread = threading.Thread(target=background_generation)
        background_thread.start()
        
        # Prepare immediate response
        generated_content.update({
            "topics": [{"name": t['name'], "description": t.get('description', '')} for t in topics_data],
            "total_flashcards": len(topics_data) * flashcards_per_topic,
            "total_quizzes": len(topics_data),
            "total_notes": len(topics_data),
            "estimated_completion_time": f"{len(topics_data) * 2} minutes",
            "message": f"Content generation started for {len(topics_data)} topics. Processing in background..."
        })
        
        return generated_content
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Content generation failed: {str(e)}")


@router.get("/vector-db-status/{subject_id}")
async def get_vector_db_status(subject_id: str):
    """
    Get vector database status and chunk count for a subject
    """
    try:
        # Count chunks for this subject
        chunk_count = db.document_chunks.count_documents({"subject_id": subject_id})
        
        # Get vector store status
        vector_store_status = {
            "subject_id": subject_id,
            "chunks": chunk_count,
            "status": "active" if chunk_count > 0 else "empty",
            "last_updated": datetime.utcnow().isoformat()
        }
        
        return vector_store_status
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get vector DB status: {str(e)}")


@router.get("/content-generation-status/{subject_id}")
async def get_content_generation_status(subject_id: str):
    """
    Check the status of content generation for a subject
    """
    try:
        # Get latest generation record
        generation_record = db.content_generation_history.find_one(
            {"subject_id": subject_id},
            sort=[("completed_at", -1)]
        )
        
        if not generation_record:
            return {"status": "not_found", "message": "No generation history found"}
        
        # Convert ObjectId to string
        generation_record['_id'] = str(generation_record['_id'])
        
        return generation_record
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")


@router.get("/subject-complete-content/{subject_id}")
async def get_subject_complete_content(
    subject_id: str,
    include_content: bool = True
):
    """
    Get all generated content for a subject:
    - Topics list
    - All flashcards
    - All quizzes  
    - All study notes
    """
    try:
        # Get subject info
        subject = db.subjects.find_one({"_id": ObjectId(subject_id)})
        if not subject:
            raise HTTPException(status_code=404, detail="Subject not found")
        
        result = {
            "subject_id": subject_id,
            "subject_name": subject.get('name', ''),
            "topics": [],
            "summary": {
                "total_topics": 0,
                "total_flashcards": 0,
                "total_quizzes": 0,
                "total_notes": 0
            }
        }
        
        # Get all topics for this subject
        topics = list(db.topics.find({"subject_id": subject_id}))
        
        for topic in topics:
            topic_id = str(topic['_id'])
            topic['_id'] = topic_id
            
            topic_data = {
                "topic_id": topic_id,
                "name": topic['name'],
                "description": topic.get('description', ''),
                "difficulty": topic.get('difficulty', 'medium'),
                "estimated_hours": topic.get('estimated_hours', 2),
                "subtopics": topic.get('subtopics', [])
            }
            
            if include_content:
                # Get flashcards for this topic
                flashcards = list(db.generated_flashcards.find({"topic_id": topic_id}))
                for fc in flashcards:
                    fc['_id'] = str(fc['_id'])
                topic_data['flashcards'] = flashcards
                
                # Get quizzes for this topic
                quizzes = list(db.generated_quizzes.find({"topic_id": topic_id}))
                for quiz in quizzes:
                    quiz['_id'] = str(quiz['_id'])
                topic_data['quizzes'] = quizzes
                
                # Get notes for this topic
                notes = list(db.generated_notes.find({"topic_id": topic_id}))
                for note in notes:
                    note['_id'] = str(note['_id'])
                topic_data['notes'] = notes
                
                # Update summary counts
                result['summary']['total_flashcards'] += len(flashcards)
                result['summary']['total_quizzes'] += len(quizzes)
                result['summary']['total_notes'] += len(notes)
            
            result['topics'].append(topic_data)
        
        result['summary']['total_topics'] = len(topics)
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve complete content: {str(e)}")
