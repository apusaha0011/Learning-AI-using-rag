"""
Robust Content Generation API
Generates educational content (flashcards, quizzes, notes) from uploaded files
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import asyncio
from dotenv import load_dotenv
import os

# Load environment variables from .env file so the app always uses the env file as the single source of truth
load_dotenv()
import logging
from datetime import datetime
import json
import tempfile
import shutil
from urllib.parse import urlparse
import requests


def _download_url_to_temp(url: str, timeout: int = 15, max_size_bytes: int = 50 * 1024 * 1024) -> str:
    """Download a URL to a temporary file and return the local path.

    - Streams the download to avoid memory blowups
    - Validates common content types for PDFs/DOCX/TXT heuristically by extension or content-type
    - Raises exceptions on network errors or unsupported types
    """
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https'):
        raise ValueError('Only http(s) URLs are supported')

    # Create a temp file
    tmp_dir = tempfile.mkdtemp(prefix='studypal_dl_')
    filename = os.path.basename(parsed.path) or 'downloaded_file'
    local_path = os.path.join(tmp_dir, filename)

    headers = {
        'User-Agent': 'StudyPal/1.0 (+https://example.local)'
    }

    try:
        with requests.get(url, stream=True, timeout=timeout, headers=headers) as r:
            r.raise_for_status()
            content_type = r.headers.get('Content-Type', '').lower()
            # Basic allow-list for common document types
            if content_type and not any(ct in content_type for ct in ('pdf', 'msword', 'officedocument', 'text')):
                # allow by extension as a fallback
                if not any(local_path.lower().endswith(ext) for ext in ('.pdf', '.docx', '.txt')):
                    raise ValueError(f'Unsupported content-type: {content_type}')

            total = 0
            with open(local_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if not chunk:
                        continue
                    f.write(chunk)
                    total += len(chunk)
                    if total > max_size_bytes:
                        raise ValueError('Downloaded file exceeds maximum allowed size')

    except Exception:
        # cleanup on error
        try:
            if os.path.exists(local_path):
                os.remove(local_path)
        except Exception:
            pass
        try:
            shutil.rmtree(tmp_dir)
        except Exception:
            pass
        raise

    return local_path

# Load .env so that scripts importing this module pick up environment variables
load_dotenv()

# Import enhanced generators for better subject-aware content generation
from app.services.enhanced_quiz_generator import EnhancedQuizGenerator
from app.services.enhanced_flashcard_generator import EnhancedFlashcardGenerator
from app.services.enhanced_notes_generator import EnhancedNotesGenerator

# Keep original generators as fallback
from app.services.flashcard_generator import FlashcardGenerator
from app.services.quiz_generator import QuizGenerator
from app.services.notes_generator import NotesGenerator
from app.services.database_service import database_service
from app.services.vector_store import VectorStore
from app.utils.text_extractor import TextExtractor
from app.utils.file_handler import FileHandler
from app.utils.text_chunker import TextChunker

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Request Models
class ContentGenerationRequest(BaseModel):
    subject_name: str = Field(..., description="Name of the subject")
    subject_description: Optional[str] = Field(None, description="Description of the subject")
    curriculum: Optional[str] = Field(None, description="Single curriculum file path")
    notes: List[str] = Field(default=[], description="Array of notes/book file paths")
    exam_papers: List[str] = Field(default=[], description="Array of exam paper file paths")
    units: List[Dict[str, Any]] = Field(default=[], description="Units and topics structure (optional - will auto-generate if empty)")
    generation_config: Optional[Dict[str, Any]] = Field(
        default={
            "flashcards_per_topic": 10,  # Reduced from 15 to 10
            "quiz_questions_per_topic": 15,  # Reduced from 20 to 15
            "generate_notes": True,
            "generate_flashcards": True,
            "generate_quizzes": True
        },
        description="Content generation configuration (optimized for cost efficiency)"
    )

class ContentGenerationResponse(BaseModel):
    success: bool
    message: str
    subject_id: Optional[str] = None
    content_summary: Optional[Dict[str, Any]] = None
    processing_stats: Optional[Dict[str, Any]] = None
    generated_content: Optional[Dict[str, Any]] = None  # Include actual generated content
    errors: Optional[List[str]] = None

# Initialize FastAPI app
app = FastAPI(
    title="StudyPal Content Generation API",
    description="Robust API for generating educational content from file paths",
    version="1.0.0"
)

# Initialize async job manager
from app.services.async_job_manager import job_manager

@app.on_event("startup")
async def startup_event():
    """Start background job processor on server startup"""
    await job_manager.start()
    logger.info("🚀 StudyPal API server started with async job processing")

@app.on_event("shutdown")
async def shutdown_event():
    """Stop background job processor on server shutdown"""
    await job_manager.stop()
    logger.info("⏹️ StudyPal API server shutdown")

# Initialize services
text_extractor = TextExtractor()
file_handler = FileHandler()
text_chunker = TextChunker(chunk_size=800, overlap=150)  # Smaller chunks for cost efficiency

def _detect_mathematical_content(subject_name: str, subject_description: str, content_text: str = "") -> bool:
    """
    Detect if ANY subject contains mathematical/scientific content requiring formula support
    Works for all subjects: math, physics, chemistry, economics, engineering, etc.
    """
    import re
    
    # Combine all text for analysis
    combined_text = f"{subject_name} {subject_description} {content_text[:1000]}".lower()
    
    # Mathematical subjects
    math_subjects = [
        'mathematics', 'math', 'calculus', 'algebra', 'geometry', 'trigonometry',
        'statistics', 'probability', 'mathematical methods', 'pure mathematics',
        'applied mathematics', 'analysis', 'linear algebra', 'differential equations',
        'numerical analysis', 'discrete mathematics', 'mathematical modeling'
    ]
    
    # Physics subjects (heavy formula usage)
    physics_subjects = [
        'physics', 'mechanics', 'thermodynamics', 'electromagnetism', 'quantum',
        'relativity', 'optics', 'waves', 'classical mechanics', 'modern physics',
        'astrophysics', 'biophysics', 'nuclear physics', 'particle physics'
    ]
    
    # Chemistry subjects (equations and formulas)
    chemistry_subjects = [
        'chemistry', 'chemical', 'biochemistry', 'organic chemistry', 'inorganic chemistry',
        'physical chemistry', 'analytical chemistry', 'stoichiometry', 'thermochemistry'
    ]
    
    # Engineering subjects (heavy mathematical content)
    engineering_subjects = [
        'engineering', 'mechanical engineering', 'electrical engineering', 'civil engineering',
        'chemical engineering', 'aerospace engineering', 'control systems', 'signal processing',
        'circuit analysis', 'structural analysis', 'fluid mechanics', 'heat transfer'
    ]
    
    # Economics/Finance (mathematical models and formulas)
    economics_subjects = [
        'economics', 'econometrics', 'finance', 'financial mathematics', 'actuarial',
        'business analytics', 'quantitative methods', 'operations research'
    ]
    
    # Computer Science (algorithms and mathematical foundations)
    cs_subjects = [
        'computer science', 'algorithms', 'data structures', 'machine learning',
        'artificial intelligence', 'computational complexity', 'discrete structures'
    ]
    
    # Check for subject matches
    all_formula_subjects = (math_subjects + physics_subjects + chemistry_subjects + 
                           engineering_subjects + economics_subjects + cs_subjects)
    
    for subject in all_formula_subjects:
        if subject in combined_text:
            return True
    
    # Check for mathematical/scientific terminology and symbols
    formula_indicators = [
        # Mathematical operators and symbols
        'equation', 'formula', 'derivative', 'integral', 'function', 'variable',
        'coefficient', 'polynomial', 'matrix', 'vector', 'logarithm', 'exponential',
        
        # Physics terms
        'force', 'energy', 'momentum', 'velocity', 'acceleration', 'frequency',
        'wavelength', 'amplitude', 'voltage', 'current', 'resistance', 'capacitance',
        'magnetic field', 'electric field', 'potential', 'kinetic', 'thermal',
        
        # Chemistry terms
        'molarity', 'concentration', 'equilibrium', 'reaction rate', 'enthalpy',
        'entropy', 'gibbs', 'ph', 'acid', 'base', 'oxidation', 'reduction',
        'stoichiometric', 'molecular', 'atomic', 'bond energy',
        
        # General scientific/mathematical terms
        'calculate', 'solve', 'derive', 'prove', 'theorem', 'law', 'principle',
        'coefficient', 'constant', 'parameter', 'optimization', 'maximum', 'minimum'
    ]
    
    # Count mathematical/scientific indicators
    indicator_count = sum(1 for indicator in formula_indicators if indicator in combined_text)
    
    # Check for mathematical symbols and notation patterns
    math_symbols = [
        r'\d+\s*[+\-*/=]\s*\d+',  # Basic arithmetic patterns
        r'[xyz]\s*[=+\-]\s*\d+',   # Variable equations
        r'sin|cos|tan|log|ln',      # Mathematical functions
        r'\^\s*\d+',                # Exponents
        r'√|∑|∆|π|α|β|γ|θ|λ|μ|σ',  # Mathematical symbols
        r'[A-Z]+\s*=\s*[A-Z\d]+',  # Formula patterns like F=ma
    ]
    
    symbol_matches = sum(1 for pattern in math_symbols if re.search(pattern, combined_text))
    
    # Decision logic: consider mathematical if sufficient indicators found
    return indicator_count >= 3 or symbol_matches >= 2

def extract_and_chunk_files(file_paths: List[str], source_type: str = "documents") -> Dict[str, Any]:
    """Extract text from files and create chunks for RAG processing"""
    all_chunks = []
    extraction_errors = []
    
    for file_path in file_paths:
        try:
            local_path = None
            original_path = file_path

            # Handle HTTP/HTTPS URLs by downloading to a temp file
            if isinstance(file_path, str) and file_path.lower().startswith(('http://', 'https://')):
                try:
                    local_path = _download_url_to_temp(file_path)
                    file_path = local_path
                except Exception as e:
                    extraction_errors.append(f"Failed to download URL {original_path}: {e}")
                    continue

            if not os.path.exists(file_path):
                extraction_errors.append(f"File not found: {file_path}")
                # cleanup any downloaded temp
                if local_path and os.path.exists(local_path):
                    try:
                        os.remove(local_path)
                    except Exception:
                        pass
                continue

            # Extract text
            extracted_text = text_extractor.extract_text(file_path)
            if not extracted_text:
                extraction_errors.append(f"Could not extract text from: {file_path}")
                if local_path and os.path.exists(local_path):
                    try:
                        os.remove(local_path)
                    except Exception:
                        pass
                continue
            
            # Create chunks with metadata
            # Use original_path (URL) as source_file when applicable
            source_file_meta = original_path if local_path else file_path
            file_chunks = text_chunker.chunk_text(
                extracted_text,
                metadata={
                    "source_file": source_file_meta,
                    "source_type": source_type,
                    "file_name": os.path.basename(source_file_meta)
                }
            )
            
            all_chunks.extend(file_chunks)
            logger.info(f"Processed {source_file_meta}: {len(file_chunks)} chunks")
            # cleanup downloaded temp file if present
            if local_path and os.path.exists(local_path):
                try:
                    os.remove(local_path)
                except Exception:
                    pass
            
        except Exception as e:
            error_msg = f"Error processing {file_path}: {str(e)}"
            extraction_errors.append(error_msg)
            logger.error(error_msg)
    
    return {
        "chunks": all_chunks,
        "total_chunks": len(all_chunks),
        "errors": extraction_errors,
        "total_files_processed": len(file_paths) - len(extraction_errors)
    }

def extract_text_from_file(file_path: str) -> str:
    """Extract text content from a file path"""
    try:
        local_path = None
        original_path = file_path

        # Support HTTP/HTTPS URLs by downloading to a temp file first
        if isinstance(file_path, str) and file_path.lower().startswith(('http://', 'https://')):
            try:
                local_path = _download_url_to_temp(file_path)
                file_path = local_path
            except Exception as e:
                logger.warning(f"Failed to download URL {original_path}: {e}")
                return ""

        if not os.path.exists(file_path):
            logger.warning(f"File not found: {file_path}")
            if local_path and os.path.exists(local_path):
                try:
                    os.remove(local_path)
                except Exception:
                    pass
            return ""

        # Use appropriate text extraction based on file type
        if file_path.lower().endswith(('.pdf', '.docx', '.txt')):
            result = text_extractor.extract_text(file_path)
            # cleanup temp
            if local_path and os.path.exists(local_path):
                try:
                    os.remove(local_path)
                except Exception:
                    pass
            return result or ""
        else:
            logger.warning(f"Unsupported file type: {file_path}")
            if local_path and os.path.exists(local_path):
                try:
                    os.remove(local_path)
                except Exception:
                    pass
            return ""
    except Exception as e:
        logger.error(f"Error extracting text from {file_path}: {str(e)}")
        return ""


def _extract_units_from_pdf_like_test(file_path: str) -> List[Dict[str, Any]]:
    """Replicate the test_final_extraction.py logic: read PDF with PyPDF2 and parse Unit/Topic lines.

    This ensures the `/generate-units-topics` endpoint behaves the same as the test harness.
    """
    import re
    units = []
    try:
        if not file_path or not os.path.exists(file_path):
            return []
        # Use PyPDF2 to extract raw text for parity with the test script
        try:
            import PyPDF2
        except Exception:
            logger.warning("PyPDF2 not installed; falling back to generic text extractor")
            text = extract_text_from_file(file_path)
        else:
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                pages = []
                for p in reader.pages:
                    try:
                        pages.append(p.extract_text() or '')
                    except Exception:
                        pages.append('')
                text = '\n'.join(pages)

        if not text:
            return []

        heading_re = re.compile(r'^\s*(?:Unit|UNIT|Chapter|CHAPTER)\s+([0-9]+|[IVXLCivxlc]+)\s*[:\.\-\)]?\s*(.*)$', re.IGNORECASE)
        topic_re = re.compile(r'^(?:[\u2022•\-\*\s]*)Topic\s*\d+\s*[:\-\)]?\s*(.+)$', re.IGNORECASE)

        lines = text.splitlines()
        seen_units = set()
        i = 0
        while i < len(lines):
            ln = lines[i].strip()
            m = heading_re.match(ln)
            if m:
                num = m.group(1)
                title = m.group(2).strip()

                # Skip TOC entries and duplicates similar to test script
                if '.....' in ln or re.search(r'\s+\d+\s*$', ln) or num in seen_units:
                    i += 1
                    continue

                seen_units.add(num)

                # Collect topics
                j = i + 1
                topics = []
                seen_topics = set()
                count = 0
                while j < len(lines) and count < 150:
                    nxt = lines[j].strip()
                    m2 = heading_re.match(nxt)
                    if m2 and m2.group(1) != num:
                        break

                    tm = topic_re.match(nxt)
                    if tm:
                        topic_name = tm.group(1).strip()
                        # Clean topic name
                        topic_name = re.sub(r'\.{2,}.*$', '', topic_name)
                        topic_name = re.sub(r'\s+\d+\s*$', '', topic_name)
                        topic_name = re.sub(r'\s*\.\s*$', '', topic_name)
                        topic_name = re.sub(r'\s+', ' ', topic_name).strip()
                        topic_name = _canonicalize_name(topic_name)
                        if len(topic_name) > 3 and len(topic_name) < 400:
                            key = re.sub(r'[^\w]', '', topic_name.lower())
                            if key not in seen_topics:
                                seen_topics.add(key)
                                topics.append({'name': topic_name, 'description': f'Learn about {topic_name.lower()}'} )
                    j += 1
                    count += 1

                unit_obj = {
                    'name': f'Unit {num}: {_canonicalize_name(title)}',
                    'description': f'Auto-extracted: Unit {num}: {_canonicalize_name(title)}',
                    'topics': topics
                }
                units.append(unit_obj)
                i = j
                continue
            i += 1

        return units
    except Exception as e:
        logger.exception(f"_extract_units_from_pdf_like_test failed: {e}")
        return []

def combine_file_contents(file_paths: List[str], content_type: str) -> str:
    """Combine text content from multiple files"""
    combined_content = f"\n\n=== {content_type.upper()} CONTENT ===\n\n"
    
    for file_path in file_paths:
        if file_path.strip():
            content = extract_text_from_file(file_path.strip())
            if content:
                filename = os.path.basename(file_path)
                combined_content += f"\n--- {filename} ---\n{content}\n"
    
    return combined_content

def search_vector_db_for_topic(topic_name: str, subject_name: str, top_k: int = 10) -> List[Dict]:
    """
    Search vector database for relevant book content matching the topic
    
    This is the TRUE RAG SYSTEM - it searches Pinecone/FAISS for chunks from textbooks,
    notes, and exam papers that match the current topic.
    
    Args:
        topic_name: The topic to search for (e.g., "Exponential functions")
        subject_name: The subject (e.g., "Mathematical Methods")
        top_k: Number of relevant chunks to retrieve
        
    Returns:
        List of relevant chunks from books/notes with their text content
    """
    try:
        logger.info(f"🔍 RAG SEARCH: Searching vector DB for topic='{topic_name}', subject='{subject_name}'")
        
        # Initialize vector store
        vector_store = VectorStore()
        
        # Create search query combining topic and subject
        search_query = f"{subject_name} {topic_name}"
        
        # Search for similar chunks in vector database
        # This searches the embeddings of all book chunks that were previously indexed
        similar_chunks, distances = vector_store.search_similar(
            query_text=search_query,
            top_k=top_k,
            metadata_filter=None  # Could filter by subject if metadata includes it
        )
        
        logger.info(f"✅ Found {len(similar_chunks)} relevant chunks from vector DB")
        
        # Convert MongoDB documents to dict format expected by generators
        formatted_chunks = []
        for i, chunk in enumerate(similar_chunks):
            # Extract relevant fields from MongoDB chunk document
            chunk_text = chunk.get('chunkText', chunk.get('text', ''))
            file_name = chunk.get('fileName', chunk.get('file_name', 'unknown'))
            source_type = chunk.get('sourceType', chunk.get('source_type', 'notes'))
            
            formatted_chunks.append({
                'text': chunk_text,
                'file_name': file_name,
                'source_type': source_type,
                'metadata': {
                    'source_type': source_type,
                    'similarity_score': float(distances[i]) if i < len(distances) else 0.0
                },
                'chunk_order': chunk.get('chunk_order', i),
                'rag_retrieved': True  # Mark that this came from RAG system
            })
        
        logger.info(f"📚 RAG chunks sources: {[c['file_name'] for c in formatted_chunks[:3]]}")
        return formatted_chunks
        
    except Exception as e:
        logger.error(f"❌ RAG search failed: {e}")
        logger.warning("Falling back to basic text chunking")
        return []

async def generate_content_for_topic(
    topic: Dict[str, Any],
    relevant_chunks: List[Dict[str, Any]],
    config: Dict[str, Any],
    generators: Dict[str, Any],
    subject_id: str = "",
    unit_id: str = ""
) -> Dict[str, Any]:
    """Generate content for a single topic using relevant chunks"""
    topic_name = topic.get("name", "Unknown Topic")
    topic_description = topic.get("description", "")
    
    logger.info(f"Generating content for topic: {topic_name}")
    
    # Combine relevant chunks into context (limit size for cost)
    # Redact exam paper chunks to avoid verbatim copying. Include short previews and explicit
    # instructions to the model so it uses exam papers only as stylistic/difficulty references.
    context_content = ""
    exam_chunks_present = False
    for chunk in relevant_chunks[:6]:  # allow one more for mixed context
        src = None
        try:
            src = chunk.get('metadata', {}).get('source_type') or chunk.get('source_type') or chunk.get('file_name')
        except Exception:
            src = chunk.get('file_name') if isinstance(chunk, dict) else None
        filename = chunk.get('file_name', 'document') if isinstance(chunk, dict) else 'document'
        # If chunk came from an exam paper, do NOT include full text; include a short preview only
        if isinstance(src, str) and src and src.lower() in ('exam_papers', 'exam_paper', 'exam'):
            exam_chunks_present = True
            preview = (chunk.get('text', '') or '')[:400].strip().replace('\n', ' ')
            if preview:
                context_content += f"[Source: {filename} (exam paper - REDACTED)]\nThemes/preview: {preview}...\n\n"
            else:
                context_content += f"[Source: {filename} (exam paper - REDACTED)]\nThemes/preview: (no preview)\n\n"
            continue

        # Otherwise include the chunk text (shortened to avoid long context)
        text_snip = chunk.get('text', '') if isinstance(chunk, dict) else ''
        if not text_snip:
            continue
        if len(text_snip) > 3000:
            text_snip = text_snip[:3000] + "... [truncated]"
        context_content += f"[Source: {filename}]\n{text_snip}\n\n"

    # Truncate if too long (approx 2000 tokens = 8000 chars for cost efficiency)
    if len(context_content) > 8000:
        context_content = context_content[:8000] + "...\n[Content truncated for cost efficiency]"

    topic_content = {
        "name": topic_name,
        "description": topic_description,
        "flashcards": [],
        "quizzes": [],
        "notes": [],
        "generation_errors": [],
        "chunks_used": len(relevant_chunks),
        "context_length": len(context_content),
        # Diagnostic markers appended when requested via generation_config
        "_diagnostic_preview": {
            "exam_chunks_present": exam_chunks_present,
            "used_model_knowledge": False
        }
    }

    # Add an explicit guardrail: use curriculum/notes as primary factual sources. If curriculum
    # coverage is insufficient, the model is allowed to use its subject-matter knowledge to
    # generate exam-relevant items; however, it must never reproduce exam paper content verbatim.
    guardrail = (
        "IMPORTANT: Use the curriculum and notes as the primary factual source. "
        "If curriculum information for this topic is insufficient, use your general subject-matter knowledge to generate exam-relevant questions, flashcards, and notes. "
        "Do NOT reproduce or paraphrase exact text from any exam papers; treat exam papers only as style/difficulty references. "
        "Prefer original wording and ensure items are exam-appropriate and non-derivative."
    )

    generation_context = f"""
    Topic: {topic_name}
    Description: {topic_description}

    {guardrail}

    Context Material:
    {context_content}
    """
    
    try:
        # Generate flashcards
        if config.get("generate_flashcards", True):
            try:
                flashcards = generators["flashcard"].generate(
                    context=generation_context,
                    topic_name=topic_name,
                    num_cards=config.get("flashcards_per_topic", 15)
                )
                if flashcards and isinstance(flashcards, list):
                    topic_content["flashcards"] = flashcards
                    logger.info(f"Generated {len(flashcards)} flashcards for {topic_name}")
                else:
                    topic_content["generation_errors"].append(f"Flashcard generation failed for {topic_name}")
            except Exception as e:
                error_msg = f"Flashcard generation error for {topic_name}: {str(e)}"
                topic_content["generation_errors"].append(error_msg)
                logger.error(error_msg)
        
        # Generate quiz questions
        if config.get("generate_quizzes", True):
            try:
                quiz_questions = generators["quiz"].generate(
                    context=generation_context,
                    subject_type="academic",
                    topic_name=topic_name,
                    num_questions=config.get("quiz_questions_per_topic", 20),
                    subject_id=subject_id,
                    unit_id=unit_id
                )
                if quiz_questions and isinstance(quiz_questions, list):
                    topic_content["quizzes"] = [{
                        "title": f"Quiz: {topic_name}",
                        "questions": quiz_questions
                    }]
                    logger.info(f"Generated {len(quiz_questions)} quiz questions for {topic_name}")
                else:
                    topic_content["generation_errors"].append(f"Quiz generation failed for {topic_name}")
            except Exception as e:
                error_msg = f"Quiz generation error for {topic_name}: {str(e)}"
                topic_content["generation_errors"].append(error_msg)
                logger.error(error_msg)
        
        # Generate notes
        if config.get("generate_notes", True):
            try:
                notes_content = generators["notes"].generate(
                    context=generation_context,
                    topic_name=topic_name,
                    note_type="topic_wise"
                )
                if notes_content:
                    if isinstance(notes_content, str):
                        topic_content["notes"] = [{
                            "title": f"{topic_name} - Study Notes",
                            "content": notes_content,
                            "noteType": "topic_wise"
                        }]
                    elif isinstance(notes_content, dict):
                        topic_content["notes"] = [notes_content]
                    elif isinstance(notes_content, list):
                        topic_content["notes"] = notes_content
                    
                    logger.info(f"Generated notes for {topic_name}")
                else:
                    topic_content["generation_errors"].append(f"Notes generation failed for {topic_name}")
            except Exception as e:
                error_msg = f"Notes generation error for {topic_name}: {str(e)}"
                topic_content["generation_errors"].append(error_msg)
                logger.error(error_msg)
        
    except Exception as e:
        error_msg = f"General content generation error for {topic_name}: {str(e)}"
        topic_content["generation_errors"].append(error_msg)
        logger.error(error_msg)
    
    return topic_content

def _extract_structure_with_regex(content: str) -> List[Dict[str, Any]]:
    """Extract units and topics using improved regex patterns.

    This implementation is conservative: it tries to detect Unit/Chapter/Module
    headings when they appear at the start of a line, and also handles cases
    where the heading number appears on its own line followed by the title on
    the next non-empty line (common in OCR/TOC outputs). It returns up to 6
    units with light cleaning applied.
    """
    import re

    units: List[Dict[str, Any]] = []

    # Keep original lines to allow title-on-next-line heuristics
    raw_lines = content.splitlines()
    stripped_lines = [l.strip() for l in raw_lines]

    # Pattern to match headings like 'Unit 1: Title' or 'Chapter I - Title'
    # Allow optional separators (spaces, colon, dot, dash, closing parenthesis) after the number
    heading_re = re.compile(r'^(?:Unit|Chapter|Module)\s+([0-9]+|[IVXLCivxlc]+)[\s:\.\-\)]*(.*)$', re.IGNORECASE)

    for i, line in enumerate(stripped_lines):
        if not line or len(line) < 2:
            continue

        # Remove common TOC/markdown markers like '###' or leading punctuation before matching
        clean_for_match = re.sub(r'^[#\W]+', '', line)
        m = heading_re.match(clean_for_match)
        if m:
            num = m.group(1)
            title = m.group(2).strip()

            # If the title is empty or looks like a page number, try the next non-empty line
            if (not title or re.fullmatch(r'\d{1,4}', title)) and i + 1 < len(stripped_lines):
                j = i + 1
                while j < len(stripped_lines) and not stripped_lines[j]:
                    j += 1
                if j < len(stripped_lines):
                    cand = stripped_lines[j]
                    # avoid using a line that itself is a heading
                    if not heading_re.match(cand):
                        title = cand

            # Clean title
            title = re.sub(r'\.{2,}.*$', '', title)
            title = re.sub(r'\s+\d+\s*$', '', title)
            title = re.sub(r'\s+', ' ', title).strip()
            # Remove TOC artifacts like trailing hashes or [TERM] markers
            try:
                title = _strip_toc_artifacts(title)
            except Exception:
                pass

            display = 'Unit' if re.search(r'unit', line, re.IGNORECASE) else 'Chapter'
            unit_name = f"{display} {num}: {title}" if title else f"{display} {num}"
            # Attempt to capture the block of text belonging to this unit (until the next heading)
            block_lines = []
            k = i + 1
            # collect up to a reasonable limit to avoid runaway reads
            max_block_lines = 300
            while k < len(stripped_lines) and len(block_lines) < max_block_lines:
                # stop if next line looks like a heading (Unit/Chapter/Module)
                next_clean = re.sub(r'^[#\W]+', '', stripped_lines[k])
                if heading_re.match(next_clean):
                    break
                block_lines.append(stripped_lines[k])
                k += 1

            unit_block = '\n'.join(block_lines).strip()
            # DON'T extract topics here - let the syllabus extractor handle it
            # This avoids premature topic extraction that might miss the proper format
            units.append({
                "name": unit_name,
                "description": f"Auto-extracted: {unit_name}",
                "topics": []  # Will be filled by _extract_units_topics_from_syllabus or post-processing
            })

    # Secondary pass: if nothing found, try to find 'Unit X: Title' anywhere in the content
    if not units:
        for m in re.finditer(r'(?:Unit|Chapter)\s+([0-9]+|[IVXLCivxlc]+)\s*[:\-\.]?\s*([^\n]{3,120})', content, re.IGNORECASE):
            num = m.group(1)
            title = m.group(2).strip()
            title = re.sub(r'\.{2,}.*$', '', title)
            title = re.sub(r'\s+\d+\s*$', '', title)
            title = re.sub(r'\s+', ' ', title).strip()
            title = _strip_toc_artifacts(title)
            if not title:
                continue
            unit_name = f"Unit {num}: {title}"
            if not any(u.get('name','').lower() == unit_name.lower() for u in units):
                units.append({"name": unit_name, "description": f"Auto-extracted: {unit_name}", "topics": []})

    # Conservative fallback: try to use long numbered lines as units
    if not units:
        for line in stripped_lines:
            if not line:
                continue
            fb = re.match(r'^(\d+)[\.\s:]*(.+)$', line)
            if fb and len(fb.group(2).strip()) > 10:
                title = fb.group(2).strip()
                title = re.sub(r'\.{2,}.*$', '', title)
                title = re.sub(r'\s+\d+\s*$', '', title)
                title = re.sub(r'\s+', ' ', title).strip()
                units.append({"name": title, "description": f"Auto-extracted: {title}", "topics": []})
            if len(units) >= 6:
                break

    return units[:6]


def _extract_units_topics_from_syllabus(text: str) -> List[Dict[str, Any]]:
    """Targeted extractor for syllabus-style documents.

    Looks for 'Unit N' headings and captures following lines until the next unit.
    Inside each unit block, searches for explicit 'Topic N:' and 'Sub-topic' markers
    (also handles bullets like '• Topic 1: ...'). Returns a list of unit dicts.
    
    Handles real PDF content with noise (headers, footers, page numbers, descriptions).
    """
    if not text or not isinstance(text, str):
        return []

    import re

    lines = text.splitlines()
    units = []
    # Heading like 'Unit 1: Title' or 'Chapter 1: Title' (allow uppercase/lowercase)
    # More flexible to catch variations in PDF extraction
    heading_re = re.compile(r'^\s*(?:Unit|UNIT|Chapter|CHAPTER)\s+([0-9]+|[IVXLCivxlc]+)\s*[:\.\-\)]?\s*(.*)$', re.IGNORECASE)
    # Capture explicit Topic lines like "Topic 1: Name" or "• Topic 1: Name" (with bullet)
    topic_line_re = re.compile(r'^(?:[\u2022•\-\*\s]*)Topic\s*\d+\s*[:\-\)]?\s*(.+)$', re.IGNORECASE)
    # Capture numbered sections like "1.1 Name" or "2.3 Name"
    numbered_section_re = re.compile(r'^\s*(\d+)\.(\d+)\s+(.+)$')
    # Capture Sub-topic lines
    subtopic_line_re = re.compile(r'^(?:[\u2022•\-\*\s]*)Sub[- ]?topic\s*[:\-\)]?\s*(.+)$', re.IGNORECASE)

    # Track seen unit numbers to avoid processing duplicates (PDF repeats headers)
    seen_unit_nums = set()
    
    i = 0
    while i < len(lines):
        ln = lines[i].strip()
        m = heading_re.match(ln)
        if m:
            num = m.group(1)
            title = m.group(2).strip()
            
            # Skip if we've already processed this unit number
            # (PDFs often repeat unit headers on multiple pages)
            if num in seen_unit_nums:
                i += 1
                continue
            
            # Only process units with meaningful titles (skip table of contents entries)
            # TOC entries usually have dots/page numbers
            if '.....' in ln or re.search(r'\s+\d+\s*$', ln):
                i += 1
                continue
            
            seen_unit_nums.add(num)
            
            # Collect block until next Unit/Chapter heading
            # Include lines that contain topic information even with PDF noise
            j = i + 1
            block = []
            
            while j < len(lines):
                nxt = lines[j].strip()
                
                # Stop if we hit another Unit/Chapter heading
                if heading_re.match(nxt):
                    # But only if it's a different unit number
                    m2 = heading_re.match(nxt)
                    if m2 and m2.group(1) != num:
                        break
                
                # Stop if we hit Assessment section (comes after all units)
                if re.match(r'^Assessment\s*$', nxt, re.IGNORECASE):
                    break
                
                # Keep collecting lines - we'll extract topics from this block
                block.append(lines[j])
                j += 1
                
                # If we've collected enough lines (e.g., 150), we likely have all topics
                # This prevents collecting the entire PDF
                if len(block) > 150:
                    break

            block_text = '\n'.join(block)
            # Find topic lines inside block
            topics = []
            seen = set()
            current_chapter_num = num  # Track which chapter/unit we're in for numbered sections
            
            for k, bline in enumerate(block_text.splitlines()):
                bl = bline.strip()
                if not bl:
                    continue
                
                # Check for "• Topic N: Name" or "Topic N: Name" pattern
                tb = topic_line_re.match(bl)
                if tb:
                    t_raw = tb.group(1).strip()
                    
                    # Clean up the topic name - remove any trailing dots, page references, etc.
                    # Keep it reasonably short (topics are usually 2-8 words)
                    if len(t_raw) <= 120 and len(t_raw.split()) <= 15:
                        # Basic cleanup first
                        t = re.sub(r'\.{2,}.*$', '', t_raw)  # Remove dot leaders
                        t = re.sub(r'\s+\d+\s*$', '', t)  # Remove trailing page numbers
                        t = re.sub(r'\s*\.\s*$', '', t)  # Remove trailing period with spaces
                        t = re.sub(r'\s+', ' ', t)  # Normalize spaces (fixes OCR issues like "Trigonometr y")
                        t = t.strip()
                        
                        # Try TOC stripping for more thorough cleaning
                        t_clean = _strip_toc_artifacts(t)
                        if t_clean:
                            t = t_clean
                        
                        if t and len(t) >= 3:
                            # Canonicalize and check for duplicates
                            t_canon = _canonicalize_name(t)
                            
                            # Create a normalized key for duplicate detection
                            # Remove all punctuation and spaces for comparison
                            key = re.sub(r'[^\w]', '', t_canon.lower())
                            
                            if key not in seen:
                                seen.add(key)
                                topics.append({
                                    'name': t_canon,
                                    'description': f'Learn about {t_canon.lower()}'
                                })
                    continue
                
                # Check for numbered sections like "1.1 Name" or "2.2 Name"
                ns = numbered_section_re.match(bl)
                if ns:
                    section_chapter = ns.group(1)
                    section_num = ns.group(2)
                    section_name = ns.group(3).strip()
                    
                    # Only include if it belongs to current unit/chapter
                    if section_chapter == str(num) or (num.isdigit() and section_chapter == num):
                        if len(section_name) <= 100 and len(section_name.split()) <= 12:
                            t = _strip_toc_artifacts(section_name)
                            if t:
                                key = _canonicalize_name(t).lower()
                                if key not in seen:
                                    seen.add(key)
                                    topics.append({'name': _canonicalize_name(t), 'description': f'Learn about {t.lower()}'})
                    continue
                
                # Check for Sub-topic pattern
                sb = subtopic_line_re.match(bl)
                if sb:
                    t_raw = sb.group(1).strip()
                    if len(t_raw) <= 100 and len(t_raw.split()) <= 12:
                        t = _strip_toc_artifacts(t_raw)
                        if t:
                            key = _canonicalize_name(t).lower()
                            if key not in seen:
                                seen.add(key)
                                topics.append({'name': _canonicalize_name(t), 'description': f'Learn about {t.lower()}'} )
                    continue
                
                # Also handle bullets like '• Topic 1: Name' where 'Topic' may be after bullet
                if re.search(r'\bTopic\s*\d+\b', bl, re.IGNORECASE):
                    # attempt to extract after 'Topic N:' pattern anywhere in the line
                    mm = re.search(r'Topic\s*\d+\s*[:\-\)]?\s*(.+)', bl, re.IGNORECASE)
                    if mm:
                        t_raw = mm.group(1).strip()
                        if len(t_raw) <= 100 and len(t_raw.split()) <= 12:
                            t = _strip_toc_artifacts(t_raw)
                            if t:
                                key = _canonicalize_name(t).lower()
                                if key not in seen:
                                    seen.add(key)
                                    topics.append({'name': _canonicalize_name(t), 'description': f'Learn about {t.lower()}'} )

            # if no explicit topics found, attempt to split title into topics by commas/and
            if not topics and title:
                parts = [p.strip() for p in re.split(r',|;|\band\b|&', title, flags=re.IGNORECASE) if p.strip()]
                for p in parts:
                    cp = _canonicalize_name(_strip_unit_prefix(p))
                    if cp and cp.lower() not in seen:
                        seen.add(cp.lower())
                        topics.append({'name': cp, 'description': f'Learn about {cp.lower()}'} )

            unit_name = f"Unit {num}: {title}" if title else f"Unit {num}"
            units.append({'name': unit_name, 'description': f'Auto-extracted: {unit_name}', 'topics': topics})
            i = j
            continue
        i += 1

    # Debug logging to track extracted units
    logger.info(f"_extract_units_topics_from_syllabus: extracted {len(units)} units")
    for idx, u in enumerate(units):
        logger.info(f"  Unit {idx+1}: {u.get('name')} with {len(u.get('topics', []))} topics")
    
    # FIX: Renumber units to start from 1 if PDF starts at Unit 2 or higher
    # Many curricula skip Unit 1 (it's often in a separate document or assumed prerequisite)
    if units:
        # Check if first unit starts at 2 or higher
        import re
        first_unit_name = units[0].get('name', '')
        match = re.search(r'Unit\s+(\d+)', first_unit_name, re.IGNORECASE)
        if match:
            first_num = int(match.group(1))
            if first_num > 1:
                logger.info(f"PDF starts at Unit {first_num}, renumbering to start from Unit 1 for consistency")
                for idx, unit in enumerate(units):
                    # Renumber: Unit 2 → Unit 1, Unit 3 → Unit 2, etc.
                    new_num = idx + 1
                    old_name = unit.get('name', '')
                    # Replace "Unit X:" with "Unit Y:" where Y is the new sequential number
                    new_name = re.sub(r'Unit\s+\d+', f'Unit {new_num}', old_name, flags=re.IGNORECASE)
                    unit['name'] = new_name
                    unit['description'] = f'Auto-extracted: {new_name}'
                logger.info(f"Renumbered {len(units)} units to start from Unit 1")
    
    return units

def _extract_fallback_topics(content: str, unit_context: str) -> List[Dict[str, Any]]:
    """Extract topics when numbered patterns fail"""
    import re
    
    topics = []
    
    # First, conservative line-by-line pass: handle bullets and explicit 'Topic N:' or 'Sub-topic' headings
    try:
        line_topic_re = re.compile(r'^(?:Topic)\s*\d+\s*[:\-\)]\s*(.+)$', re.IGNORECASE)
        line_subtopic_re = re.compile(r'^(?:Sub[- ]?topic)\s*[:\-\)]?\s*(.+)$', re.IGNORECASE)
        found_lines = []
        for line in content.splitlines():
            ln = line.strip()
            if not ln:
                continue
            # remove common leading bullets/markers
            ln_clean = re.sub(r'^[\u2022•\-\*\.\s]+', '', ln)

            m = line_topic_re.match(ln_clean)
            if m:
                t = m.group(1).strip()
                t = _strip_toc_artifacts(t)
                if not t:
                    continue
                tl = t.lower()
                if 'page' in tl or 'assessment' in tl:
                    continue
                if len(t.split()) < 2 and t.isupper() and not re.search(r'[a-z]', t):
                    continue
                found_lines.append(t)
                continue

            ms = line_subtopic_re.match(ln_clean)
            if ms:
                t = ms.group(1).strip()
                t = _strip_toc_artifacts(t)
                if not t:
                    continue
                tl = t.lower()
                if 'page' in tl or 'assessment' in tl:
                    continue
                if len(t.split()) < 2 and t.isupper() and not re.search(r'[a-z]', t):
                    continue
                found_lines.append(t)

        if found_lines:
            seen = set()
            for t in found_lines:
                key = _canonicalize_name(t).lower()
                if not key or key in seen:
                    continue
                seen.add(key)
                topics.append({"name": _canonicalize_name(t), "description": f"Learn about {t.lower()}"})
            if topics:
                return topics[:6]
    except Exception:
        pass

    # First, look for explicit 'Topic N:' or 'Topic N -' headings inside the content
    try:
        # Find topic headings anywhere in the block (multi-line) to handle wrapping and bullets
        topic_heading_re = re.compile(r"\bTopic\s*\d+\s*[:\-\)]\s*([^\n\r]+)", re.IGNORECASE)
        subtopic_re = re.compile(r"\bSub[- ]?topic\b\s*[:\-\)]?\s*([^\n\r]+)", re.IGNORECASE)

        # find all Topic N headings (same-line titles)
        found_topics = [t.strip() for t in topic_heading_re.findall(content) if t and t.strip()]
        # find Topic N where title is on the next non-empty line (conservative)
        nextline_re = re.compile(r"\bTopic\s*\d+\s*[:\-\)]?\s*$", re.IGNORECASE | re.MULTILINE)
        for m in nextline_re.finditer(content):
            tail = content[m.end():]
            for nl in tail.splitlines():
                nl_clean = nl.strip()
                if not nl_clean:
                    continue
                # skip if looks like a heading or very long paragraph
                if re.search(r'\bTopic\s*\d+\b|\bSub[- ]?topic\b', nl_clean, re.IGNORECASE):
                    break
                # accept only short heading-like lines (<=100 chars and <=12 words)
                if len(nl_clean) <= 100 and len(nl_clean.split()) <= 12:
                    found_topics.append(nl_clean)
                break

        # find all Sub-topic headings
        found_subtopics = [t.strip() for t in subtopic_re.findall(content) if t and t.strip()]

        # normalize and filter noise
        def clean_and_filter(name: str) -> Optional[str]:
            n = _strip_toc_artifacts(name)
            if not n:
                return None
            nl = n.lower()
            # filter obvious page/header noises
            if re.search(r'\bpage\b|\bpage\s*\d+|^page\s*\d+|page\s*\d+\s*of', nl):
                return None
            if re.search(r'\binternal assessment\b', nl) or 'assessment' in nl:
                return None
            # drop other common header/footer remnants
            blacklist = ['table of contents', 'contents', 'mathematical methods', 'general senior syllabus']
            if any(b in nl for b in blacklist):
                return None
            # avoid single short uppercase tokens like 'PAGE'
            if len(n.split()) < 2 and n.isupper() and not re.search(r'[a-z]', n):
                return None
            if len(n) < 3:
                return None
            return _canonicalize_name(n)

        cleaned = []
        seen = set()

        # Prefer explicit Topic headings first
        for t in found_topics:
            c = clean_and_filter(t)
            if not c:
                continue
            key = c.lower()
            if key in seen:
                continue
            seen.add(key)
            cleaned.append({"name": c, "description": f"Learn about {c.lower()}"})

        # If no Topic headings, consider Sub-topic headings as fallback
        if not cleaned and found_subtopics:
            for t in found_subtopics:
                c = clean_and_filter(t)
                if not c:
                    continue
                key = c.lower()
                if key in seen:
                    continue
                seen.add(key)
                cleaned.append({"name": c, "description": f"Learn about {c.lower()}"})

        if cleaned:
            # limit to reasonable count
            return cleaned[:6]
    except Exception:
        # fall back to existing heuristics on error
        pass

    # NOTE: we avoid permissive bullet/dash parsing here because syllabus text
    # often contains page headers/footers and unrelated markers (e.g. 'PAGE').
    # Prefer explicit 'Topic N:' or 'Sub-topic:' headings (handled above). If
    # none are found, the higher-level postprocessing will split unit titles
    # into sensible topics. If needed, dynamic chunk-derived topics are used
    # as a last resort below.
    
    # If still no topics, attempt to create dynamic topics from the provided unit_context
    # and persist chunks to the project's VectorStore so future runs can reuse embeddings.
    if not topics:
        try:
            # Lazy import to avoid startup cost when not used
            from app.services.vector_store import VectorStore
            from app.models.document import ChunkModel
            import uuid
            import math

            # Create a simple chunking of the unit_context: split by paragraphs, then by fixed window
            raw = unit_context.strip()
            if not raw:
                raise ValueError("empty unit context")

            paras = [p.strip() for p in re.split(r'\n{2,}', raw) if p.strip()]
            chunk_texts = []
            window = 600
            for p in paras:
                if len(p) <= window:
                    chunk_texts.append(p)
                else:
                    # split long paragraph into windows
                    for i in range(0, len(p), window):
                        chunk_texts.append(p[i:i+window].strip())

            # Limit the number of chunks we persist to avoid heavy writes
            chunk_texts = chunk_texts[:12]

            # Build ChunkModel objects
            chunks_to_save = []
            for idx, txt in enumerate(chunk_texts):
                cm = ChunkModel(
                    chunk_id=str(uuid.uuid4()),
                    mongodb_id="",
                    chunkText=txt,
                    document_type="curriculum",
                    class_id="",
                    subject_id="",
                    unit_id="",
                    topic_id="",
                    content_type="unit_fallback",
                    page_number=0,
                    chunk_order=idx,
                    source_priority=1.0,
                    importance_score=0.5,
                    vector_dimension=1536,
                    vectorEmbedding=[],
                    indexedInFaiss=False,
                    metadata={"unit_context_preview": txt[:120]}
                )
                chunks_to_save.append(cm)

            vs = VectorStore()
            saved = vs.add_document_chunks(chunks_to_save)

            # Create topics derived from saved chunks (use short preview as topic name)

            topics = []
            # Use same cleaning/blacklist rules as explicit headings
            def valid_preview(text: str) -> Optional[str]:
                p = text.strip()
                if not p:
                    return None
                # take a short preview for topic title
                p_short = p[:120]
                p_clean = _strip_toc_artifacts(p_short)
                if not p_clean:
                    return None
                pl = p_clean.lower()
                if re.search(r'\bpage\b|\bpage\s*\d+|page\s*\d+\s*of', pl):
                    return None
                if 'assessment' in pl or 'internal assessment' in pl:
                    return None
                blacklist = ['table of contents', 'contents', 'mathematical methods', 'general senior syllabus']
                if any(b in pl for b in blacklist):
                    return None
                # skip single uppercase tokens and very short fragments
                # reject fragments that look like mid-sentence pieces (start lower-case)
                if p_clean and p_clean[0].islower():
                    return None
                # require reasonably short, heading-like previews: <=8 words and <=80 chars
                words = p_clean.split()
                if len(words) > 8 or len(p_clean) > 80:
                    return None
                if len(p_clean.split()) < 2 and p_clean.isupper() and not re.search(r'[a-z]', p_clean):
                    return None
                if len(p_clean) < 4:
                    return None
                # final canonicalization
                return _canonicalize_name(p_clean)

            for c in saved[:12]:
                pv = valid_preview(c.chunkText)
                if not pv:
                    continue
                if pv.lower() in {t['name'].lower() for t in topics}:
                    continue
                topics.append({
                    "name": pv,
                    "description": f"Auto-generated topic from curriculum chunk (stored in vector DB)"
                })

            # If all previews were noisy, leave topics empty so later splitting of unit title will run
            if not topics:
                raise RuntimeError("no dynamic topics constructed from meaningful previews")

            # If no topics constructed, fall back to short static defaults
            if not topics:
                raise RuntimeError("no dynamic topics constructed")

        except Exception as e:
            logger.info(f"Dynamic topic creation failed, using conservative defaults: {e}")
            # Conservative static fallbacks (legacy behaviour)
            if "algebra" in unit_context.lower():
                topics = [
                    {"name": "Basic Operations", "description": "Learn fundamental algebraic operations"},
                    {"name": "Solving Equations", "description": "Master equation solving techniques"},
                    {"name": "Functions and Graphs", "description": "Understand function concepts and graphing"}
                ]
            elif "calculus" in unit_context.lower():
                topics = [
                    {"name": "Limits", "description": "Understand limit concepts"},
                    {"name": "Derivatives", "description": "Learn differentiation techniques"},
                    {"name": "Applications", "description": "Apply calculus to real problems"}
                ]
            elif "probability" in unit_context.lower() or "statistics" in unit_context.lower():
                topics = [
                    {"name": "Basic Probability", "description": "Understand probability fundamentals"},
                    {"name": "Statistical Analysis", "description": "Learn statistical methods"},
                    {"name": "Data Interpretation", "description": "Analyze and interpret data"}
                ]
    
    return topics[:3]

def _strip_toc_artifacts(s: str) -> str:
    """Strip common Table-of-Contents artifacts from a line.

    Removes dot-leaders, trailing page numbers, excessive punctuation, and
    rejects or truncates overly long sentence-fragments that look like TOC entries.
    Returns an empty string when the input looks like a pure TOC/page entry that
    should be dropped.
    """
    import re

    if not s or not isinstance(s, str):
        return ""

    orig = s
    s = s.strip()

    # Drop obvious TOC headings
    if re.search(r'^(table of contents|contents)\b', s, re.IGNORECASE):
        return ""

    # Remove trailing dot-leaders followed by page numbers, e.g. "Topic name ...... 12"
    s = re.sub(r'[\.\s]{2,}\s*\d+\s*$', '', s)
    s = re.sub(r'\.{2,}.*$', ' ', s)  # collapse long dot sequences
    # Remove trailing standalone page numbers or bracketed page refs
    s = re.sub(r'\s+\d+\s*$', '', s)
    s = re.sub(r'\s*[\[\(]?\d+[\]\)]?\s*$', '', s)
    # Remove any [TERM] or similar markup tags left from older extractors
    s = re.sub(r'\[/?TERM\]', '', s, flags=re.IGNORECASE)
    # Normalize punctuation and spaces
    s = re.sub(r'[\u2013\u2014_]{2,}', ' ', s)  # long dashes/underscores
    s = re.sub(r'\s+', ' ', s).strip()

    # Remove trailing hashes or sequences like '###' and trailing repeated punctuation
    s = re.sub(r'[#]{2,}$', '', s).strip()
    s = re.sub(r'[^\w\s]{2,}$', '', s).strip()

    # If it's now too short or numeric, drop
    if not s or s.isdigit() or len(s) < 3:
        return ""

    # If the line is extremely long (likely a wrapped TOC sentence), try to trim
    if len(s) > 120 or len(s.split()) > 20:
        # Try chopping at common separators
        m = re.match(r'^(.*?)[,:;\-–—]\s', s)
        if m and len(m.group(1)) >= 3:
            s = m.group(1).strip()
        else:
            # As a safe fallback, take the first 12 words
            s = ' '.join(s.split()[:12]).strip()

    # Final sanity: if too generic or obviously content-free, drop it
    if len(s) < 3 or s.lower() in ('introduction', 'contents'):
        return ""

    return s


def _strip_unit_prefix(s: str) -> str:
    """Remove leading 'Unit <n>:' prefixes for canonical comparisons but preserve display elsewhere."""
    import re
    if not s or not isinstance(s, str):
        return ""
    return re.sub(r'^\s*Unit\s*\d+\s*:?\s*', '', s, flags=re.IGNORECASE).strip()


def _canonicalize_name(s: str) -> str:
    """Apply lightweight canonicalization and OCR fixes to a name.

    - Collapse obvious OCR-split single-letter prefixes (e.g. 'a lgebra' -> 'algebra')
    - Fix spacing issues in words (e.g. 'Logarithm s' -> 'Logarithms')
    - Normalize whitespace and punctuation
    - Remove hour indicators like "(5 hours)" or "(7 hours)"
    """
    import re
    if not s or not isinstance(s, str):
        return ""
    s = s.strip()
    
    # Remove hour indicators: "(X hours)", "(X hour)", etc.
    s = re.sub(r'\s*\(\s*\d+\s*hours?\s*\)\s*', '', s, flags=re.IGNORECASE)
    
    # First, normalize multiple spaces to single spaces
    s = re.sub(r'\s+', ' ', s)
    
    # Fix cases where the last letter of a word is split by OCR - apply multiple times
    # Pattern: word of 3+ letters followed by space and single letter
    # Examples: 'trigonometr y' -> 'trigonometry', 'Logarithm s' -> 'Logarithms', 'Exponentia l' -> 'Exponential'
    # Run 3 times to catch multiple occurrences: 'Logarithm s and function s' -> 'Logarithms and functions'
    for _ in range(3):
        s = re.sub(r"\b([a-zA-Z]{3,})\s+([a-z])\b", r"\1\2", s)
    
    # Remove accidental spaces inside all-uppercase acronyms (e.g. 'U N I T' -> 'UNIT')
    s = re.sub(r"\b([A-Z])\s+(?=[A-Z])", r"\1", s)
    
    # Collapse any remaining multiple spaces (from fixes above)
    s = re.sub(r'\s+', ' ', s)
    
    # Trim punctuation on ends
    s = s.strip(' .-–—')
    
    # Remove stray bracket tags left embedded in names
    s = re.sub(r'\[/?TERM\]', '', s, flags=re.IGNORECASE)
    
    return s

def _clean_and_validate_units(units_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Clean and validate extracted units data while preserving proper unit naming"""
    import re
    
    cleaned_units = []
    seen_names = set()
    
    for unit in units_data:
        if not isinstance(unit, dict) or 'name' not in unit:
            continue
        # Clean unit name
        unit_name = str(unit['name']).strip()

        # Remove common formatting artifacts but preserve proper unit naming
        unit_name = re.sub(r'\.{2,}.*$', '', unit_name)  # Remove dots and trailing content
        unit_name = re.sub(r'\s+\d+\s*$', '', unit_name)  # Remove trailing numbers
        unit_name = re.sub(r'\s+', ' ', unit_name).strip()  # Normalize spaces

        # Strip TOC-like artifacts (dot-leaders, page numbers, overly long fragments)
        unit_name = _strip_toc_artifacts(unit_name)

        # Don't remove "Unit X:" prefix as users want proper unit names

        # Skip if name is too short or already seen
        if len(unit_name) < 3 or unit_name.lower() in seen_names:
            continue

        # Clean topics
        topics = []
        if 'topics' in unit and isinstance(unit['topics'], list):
            seen_topic_names = set()

            for topic in unit['topics']:
                if not isinstance(topic, dict) or 'name' not in topic:
                    continue

                # Clean topic name
                topic_name = str(topic['name']).strip()
                topic_name = re.sub(r'\.{2,}.*$', '', topic_name)  # Remove dots and trailing content
                topic_name = re.sub(r'\s+\d+\s*$', '', topic_name)  # Remove trailing page numbers
                topic_name = re.sub(r'^\d+\.?\d*\s*', '', topic_name)  # Remove numbering
                topic_name = re.sub(r'\s+', ' ', topic_name).strip()

                # Strip TOC-like artifacts from topic names as well
                topic_name = _strip_toc_artifacts(topic_name)

                # Skip if same as unit name, too short, or duplicate
                if (len(topic_name) < 3 or 
                    topic_name.lower() == unit_name.lower() or 
                    topic_name.lower() in seen_topic_names):
                    continue

                topics.append({
                    "name": topic_name,
                    "description": topic.get('description', f"Learn about {topic_name.lower()}")
                })
                seen_topic_names.add(topic_name.lower())
        
        # If no topics were detected for this unit, create a sensible default overview topic
        if not topics:
            topics = [{
                "name": unit_name,
                "description": f"Overview of {unit_name}"
            }]

        # Add cleaned unit (keep all topics; descriptions canonicalized)
        cleaned_units.append({
            "name": _canonicalize_name(unit_name),
            "description": _canonicalize_name(unit.get('description', f"Study {unit_name.lower()} concepts and applications")),
            "topics": [{"name": _canonicalize_name(t.get('name','')), "description": _canonicalize_name(t.get('description',''))} for t in topics]
        })
        seen_names.add(unit_name.lower())
    
    # Return all cleaned units (no artificial total-unit cap)
    return cleaned_units


def _postprocess_units_for_duplicates(units_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Further clean units: dedupe units, and when a unit has a single topic equal to the unit
    split the unit title into multiple sensible topics (comma/and separated). Keeps limits.
    """
    import re

    if not isinstance(units_data, list):
        return []

    # Debug logging to track input
    logger.info(f"_postprocess_units_for_duplicates: INPUT {len(units_data)} units")
    for idx, u in enumerate(units_data):
        logger.info(f"  Input Unit {idx+1}: {u.get('name')} with {len(u.get('topics', []))} topics")

    # First apply basic cleaning/validation
    cleaned = _clean_and_validate_units(units_data)

    result_units: List[Dict[str, Any]] = []
    # Map canonical unit name -> index in result_units for merging
    seen_units = {}

    for unit in cleaned:
        unit_name = unit.get('name', '').strip()
        if not unit_name:
            continue

        # Canonicalize unit name for robust duplicate detection (strip 'Unit X:' and fix OCR spacing)
        canonical_unit = _canonicalize_name(_strip_unit_prefix(unit_name)).lower()

        topics = unit.get('topics', []) if isinstance(unit.get('topics', []), list) else []

        # Prune obviously invalid units (e.g., generic words like 'chapter' or 'section'),
        # but allow short canonical names that represent numbered units like 'unit 1' or 'unit i'
        if not canonical_unit:
            logger.info(f"Pruning noisy unit (empty canonical): {unit_name}")
            continue
        if canonical_unit in ('chapter', 'section'):
            logger.info(f"Pruning noisy unit: {unit_name}")
            continue

        # Further prune units that contain no meaningful tokens after removing stopwords
        stopwords = {'and', '&', 'chapter', 'section', 'introduction', 'contents', 'overview'}
        tokens = [t for t in re.split(r'\W+', canonical_unit) if t]
        meaningful = [t for t in tokens if t not in stopwords and len(t) >= 3]
        if not meaningful:
            # If canonical looks like 'unit 1' or similar, keep it
            if re.match(r'unit\s+\w+', canonical_unit):
                pass
            else:
                logger.info(f"Pruning unit with no meaningful tokens: {unit_name} (canonical: {canonical_unit})")
                continue

        # Additional pruning: remove noisy OCR/TOC fragments like 'Unit 1: and Unit' or repeated 'Unit' tokens
        # e.g., canonical_unit may become 'unit 1 and unit' or 'unit unit' from bad OCR; detect and drop
        # Also drop if the original unit_name contains phrase patterns that are clearly malformed
        low = unit_name.lower()
        # Drop if it contains 'and unit' or 'unit and unit' sequences
        if re.search(r"\b(and\s+unit|unit\s+and\s+unit|unit\s+unit)\b", low):
            logger.info(f"Pruning malformed unit (repeated/unit-and pattern): {unit_name}")
            continue
        # Drop if the display contains very short generic tokens and repeats of 'unit'
        if low.count('unit') >= 2 and len(tokens) < 3:
            logger.info(f"Pruning noisy repeated-unit entry: {unit_name}")
            continue

        # If there's exactly one topic and it's identical (or near-identical) to the unit name,
        # try to split the unit's title into subtopics by common delimiters.
        if len(topics) == 1 and topics[0].get('name', '').strip().lower() == unit_name.lower():
            # Attempt to split by commas, semicolons, slashes, ampersand, or the word ' and '
            split_tokens = re.split(r',|;|/|\band\b|&', unit_name, flags=re.IGNORECASE)
            # Also try to split on ' and ' with surrounding spaces (already handled) and on '\n'
            split_tokens = [t.strip() for t in split_tokens if t and len(t.strip()) >= 3]

            # If split produced multiple sensible tokens, use them as topics
            if len(split_tokens) >= 2:
                new_topics = []
                seen_topic_names = set()
                for tok in split_tokens:
                    # Remove any trailing numbers or dots
                    tok_clean = re.sub(r'\.{2,}.*$', '', tok)
                    tok_clean = re.sub(r'\s+\d+\s*$', '', tok_clean).strip()
                    if len(tok_clean) < 3:
                        continue
                    key = tok_clean.lower()
                    if key in seen_topic_names or key == canonical_unit:
                        continue
                    new_topics.append({
                        'name': tok_clean,
                        'description': f"Learn about {tok_clean}"
                    })
                    seen_topic_names.add(key)

                # If we constructed new topics, append them to existing topics (preserve original)
                if new_topics:
                    # preserve original order, avoid duplicates
                    existing_keys = {t.get('name','').strip().lower() for t in topics}
                    for nt in new_topics:
                        if nt['name'].strip().lower() not in existing_keys:
                            topics.append(nt)
                            existing_keys.add(nt['name'].strip().lower())

        # If after attempts there are still no topics, try splitting the unit title by commas/and
        if not topics:
            # Try to split compound unit titles like 'Surds, algebra, functions and probability'
            split_try = re.split(r',|;|\band\b|&', unit_name, flags=re.IGNORECASE)
            split_try = [s.strip() for s in split_try if len(s.strip()) >= 3]
            if len(split_try) >= 2:
                topics = []
                for tok in split_try:
                    tok_clean = _canonicalize_name(_strip_unit_prefix(tok))
                    if not tok_clean:
                        continue
                    topics.append({"name": tok_clean, "description": f"Learn about {tok_clean}"})

        # If still no topics, create a few sensible defaults
        if not topics:
            topics = [
                {"name": f"{unit_name} - Overview", "description": f"Overview of {unit_name}"},
                {"name": f"{unit_name} - Key Concepts", "description": f"Key concepts in {unit_name}"}
            ]

        # Enforce topic limit per unit and prepare entry (use canonical keys to avoid dups)
        topics_limited = []
        seen_topic_keys = set()
        for t in topics:
            raw_tname = t.get('name','').strip()
            if not raw_tname:
                continue
            t_canonical = _canonicalize_name(_strip_unit_prefix(raw_tname)).lower()
            # Skip topics that are same as unit (after canonicalization) or duplicates
            if not t_canonical or t_canonical == canonical_unit or t_canonical in seen_topic_keys:
                continue
            seen_topic_keys.add(t_canonical)
            # Canonicalize both name AND description to remove [TERM] tags and fix OCR issues
            raw_description = t.get('description', f"Learn about {raw_tname}")
            topics_limited.append({
                'name': _canonicalize_name(raw_tname),
                'description': _canonicalize_name(raw_description)
            })
            # Do not artificially cap the number of topics per unit; keep all extracted topics

        unit_entry = {
            'name': unit_name,
            'description': _canonicalize_name(unit.get('description', f"Study {unit_name.lower()}")),  # Remove [TERM] tags from description
            'topics': topics_limited
        }

        # If we've already seen a near-duplicate unit (by canonical name), merge topics into the existing one
        if canonical_unit in seen_units:
            idx = seen_units[canonical_unit]
            existing = result_units[idx]
            # Merge topics while preserving order and uniqueness (use canonical keys)
            existing_keys = { _canonicalize_name(_strip_unit_prefix(t.get('name',''))).lower() for t in existing.get('topics', []) }
            for t in unit_entry['topics']:
                t_raw = t.get('name','')
                k = _canonicalize_name(_strip_unit_prefix(t_raw)).lower()
                if k and k not in existing_keys:
                    existing['topics'].append(t)
                    existing_keys.add(k)
            # update description if missing, apply canonicalization to remove [TERM] tags
            if not existing.get('description') and unit_entry.get('description'):
                existing['description'] = _canonicalize_name(unit_entry['description'])
        else:
            result_units.append(unit_entry)
            seen_units[canonical_unit] = len(result_units) - 1

        # No artificial cap on number of result units; keep all post-processed units

    # Debug logging to track post-processing
    logger.info(f"_postprocess_units_for_duplicates: after dedup, {len(result_units)} units")
    for idx, u in enumerate(result_units):
        logger.info(f"  Processed Unit {idx+1}: {u.get('name')} with {len(u.get('topics', []))} topics")

    # Heuristic collapse: if we have several top-level units that are all 'Unit ...' headings
    # (extracted from a syllabus where each 'Unit X' is actually a topic line), collapse them
    # into a single unit and use each unit's stripped name as a topic. This helps when the
    # parser mistakenly treats topics as separate units.
    try:
        if len(result_units) >= 3:
            unit_prefix_count = sum(1 for u in result_units if u.get('name','').strip().lower().startswith('unit'))
            # Calculate average topics per unit; if units already contain meaningful topics, don't collapse
            avg_topics = sum(len(u.get('topics', [])) for u in result_units) / max(1, len(result_units))
            # Only collapse when most entries are 'Unit' headers AND the average topics per unit is low
            if unit_prefix_count >= max(2, int(len(result_units) * 0.75)) and avg_topics <= 1.25:
                # Build a single collapsed unit
                collapsed_topics = []
                seen = set()
                for u in result_units:
                    raw_name = u.get('name','')
                    # strip 'Unit N:' and canonicalize
                    tname = _canonicalize_name(_strip_unit_prefix(raw_name))
                    if tname and tname.lower() not in seen:
                        collapsed_topics.append({'name': tname, 'description': f'Extracted topic: {tname}'})
                        seen.add(tname.lower())
                    # also include any subtopics from the unit
                    for st in u.get('topics', []):
                        stname = _canonicalize_name(str(st.get('name','')))
                        if stname and stname.lower() not in seen:
                            collapsed_topics.append({'name': stname, 'description': st.get('description','')})
                            seen.add(stname.lower())

                # Limit topics to 20 for safety
                collapsed_topics = collapsed_topics[:20]
                single = {
                    'name': 'Curriculum Units',
                    'description': 'Collapsed curriculum topics extracted from syllabus',
                    'topics': collapsed_topics
                }

                # Try to reconstruct actual units if the collapsed topics contain 'Unit' headers.
                try:
                    headers = [i for i,t in enumerate(collapsed_topics) if str(t.get('name','')).strip().lower().startswith('unit')]
                    if len(headers) >= 2:
                        reconstructed = []
                        for idx,h in enumerate(headers):
                            start = h
                            end = headers[idx+1] if idx+1 < len(headers) else len(collapsed_topics)
                            header_name = collapsed_topics[start].get('name','').strip()
                            # Build topics for this unit from subsequent entries until next header
                            u_topics = []
                            for k in range(start+1, end):
                                tnm = collapsed_topics[k].get('name','').strip()
                                # remove leading 'Unit' if present
                                t_clean = _canonicalize_name(_strip_unit_prefix(tnm))
                                if t_clean:
                                    u_topics.append({'name': t_clean, 'description': collapsed_topics[k].get('description','')})
                            # If no subtopics found, create an overview based on header
                            if not u_topics:
                                u_topics = [{'name': _canonicalize_name(_strip_unit_prefix(header_name)), 'description': f'Overview of {_canonicalize_name(_strip_unit_prefix(header_name))}'}]
                            reconstructed.append({'name': header_name, 'description': f'Auto-reconstructed from syllabus: {header_name}', 'topics': u_topics[:6]})
                        return reconstructed
                except Exception:
                    pass

                return [single]
    except Exception:
        pass

    return result_units

async def auto_generate_units_and_topics(subject_name: str, subject_description: str, context_content: str) -> List[Dict[str, Any]]:
    """Auto-generate units and topics by analyzing the actual curriculum content with improved extraction"""
    try:
        # First try the specialized syllabus extractor (handles "• Topic 1:", "1.1", etc.)
        syllabus_extracted = _extract_units_topics_from_syllabus(context_content)
        if syllabus_extracted and len(syllabus_extracted) > 0:
            # Check if extraction found actual topics (not just empty units)
            has_topics = any(len(u.get('topics', [])) > 0 for u in syllabus_extracted)
            if has_topics:
                logger.info(f"Successfully extracted {len(syllabus_extracted)} units with topics using syllabus pattern matching")
                processed_units = _postprocess_units_for_duplicates(syllabus_extracted)
                logger.info(f"Post-processed syllabus extraction to {len(processed_units)} cleaned units")
                return processed_units
        
        # Fallback: Try basic regex extraction for unit headings
        regex_extracted = _extract_structure_with_regex(context_content)
        if regex_extracted:
            logger.info(f"Successfully extracted {len(regex_extracted)} units using regex pattern matching")
            processed_units = _postprocess_units_for_duplicates(regex_extracted)
            logger.info(f"Post-processed regex extraction to {len(processed_units)} cleaned units")
            return processed_units
        
        # Fallback to AI-based extraction
        from app.core.openai_client import OpenAIClient
        
        openai_client = OpenAIClient()
        
        # Check if content needs mathematical/scientific formula support
        has_mathematical_content = _detect_mathematical_content(subject_name, subject_description, context_content)
        
        prompt = f"""
        Extract the ACTUAL structure from this curriculum content. Look for ANY organizational pattern used.
        
        CURRICULUM CONTENT:
        {context_content[:4000]}
        
        EXTRACTION INSTRUCTIONS:
        1. Find ALL organizational headings in the text:
           - "Unit X: Title" or "Chapter X: Title" → These are units
           - "Topic X: Name" → These are topics under units  
           - "X.Y Name" (like "1.1 Variables") → These are topics under the chapter/unit
           - Any bold/emphasized headings → Could be units or topics
        
        2. For EACH unit/chapter found:
           - Extract its EXACT name (remove "Unit X:" or "Chapter X:" prefix, keep only the descriptive name)
           - Find ALL topics/sections under it (Topic 1, Topic 2, OR 1.1, 1.2, 1.3, etc.)
           - Extract EXACT topic names (remove "Topic X:" or number prefixes, keep only the descriptive name)
        
        3. Critical Rules:
           - Extract EVERY topic you find - do NOT create generic placeholders
           - If you see "Topic 1: Surds", extract "Surds" as the topic name
           - If you see "1.1 Variables and Constants", extract "Variables and Constants" as the topic name
           - Unit name should be the descriptive part only (e.g., "Surds, algebra, functions and probability")
           - Each topic should be a specific concept name from the curriculum
        
        4. Quality Requirements:
           - DO NOT make up topic names - extract only what you actually see
           - DO NOT use generic names like "Basic Operations" unless that exact text appears
           - Each topic name must be unique and specific
           - If a unit has multiple topics listed (e.g., "Topic 1: A, Topic 2: B, Topic 3: C"), extract ALL of them
        
        Return ONLY valid JSON in this format:
        [
          {{
            "name": "Descriptive Unit Name Only",
            "description": "Brief description of what this unit covers",
            "topics": [
              {{
                "name": "Specific Topic Name",
                "description": "What this topic teaches"
              }},
              {{
                "name": "Another Specific Topic Name",
                "description": "What this topic teaches"
              }}
            ]
          }}
        ]
        
        EXAMPLE:
        If curriculum shows:
        "Unit 1: Algebra
         Topic 1: Surds
         Topic 2: Quadratic equations"
        
        Extract as:
        {{
          "name": "Algebra",
          "topics": [
            {{"name": "Surds", "description": "Learn about surds"}},
            {{"name": "Quadratic equations", "description": "Learn about quadratic equations"}}
          ]
        }}
        """
        
        system_message = "You are an expert curriculum structure extractor. Your job is to identify and extract EVERY unit/chapter and EVERY topic/section exactly as they appear in the curriculum. Never invent or create generic names - only extract what you actually see in the text. Be thorough and precise."
        
        # openai_client.chat_completion is synchronous; run it in a thread to avoid awaiting a non-awaitable
        response = await asyncio.to_thread(
            openai_client.chat_completion,
            [
                {"role": "system", "content": system_message},
                {"role": "user", "content": prompt}
            ],
            model="gpt-3.5-turbo",
            max_tokens=1500,
            temperature=0.1
        )
        
        # Parse the response
        import json
        from app.utils.robust_json_parser import RobustJSONParser
        
        parser = RobustJSONParser()
        units_data = parser.parse_ai_response(response)
        
        if isinstance(units_data, list) and len(units_data) > 0:
            # Clean and validate extracted data
            cleaned_units = _clean_and_validate_units(units_data)
            logger.info(f"Extracted and cleaned {len(cleaned_units)} units from curriculum content for {subject_name}")
            return cleaned_units
        else:
            # Enhanced fallback for mathematical content
            return await fallback_content_analysis(subject_name, context_content, has_mathematical_content)
            
    except Exception as e:
        logger.error(f"Failed to extract units from content: {e}")
        return await fallback_content_analysis(subject_name, context_content, False)

async def fallback_content_analysis(subject_name: str, content: str, is_mathematical: bool = False) -> List[Dict[str, Any]]:
    """Enhanced fallback method to extract structure from content with mathematical support"""
    try:
        import re
        
        if is_mathematical:
            return _extract_mathematical_structure(subject_name, content)
        else:
            return _extract_general_structure(subject_name, content)
            
    except Exception as e:
        logger.error(f"Fallback analysis failed: {e}")
        return _create_default_structure(subject_name, is_mathematical)

def _extract_mathematical_structure(subject_name: str, content: str) -> List[Dict[str, Any]]:
    """Extract mathematical curriculum structure from content"""
    import re
    
    # Mathematical topic patterns
    math_topics = {
        'calculus': ['derivative', 'integral', 'limit', 'differential', 'chain rule', 'product rule'],
        'algebra': ['equation', 'polynomial', 'quadratic', 'exponential', 'logarithm', 'function'],
        'statistics': ['probability', 'distribution', 'mean', 'variance', 'hypothesis', 'correlation'],
        'trigonometry': ['sine', 'cosine', 'tangent', 'identity', 'triangle', 'angle'],
        'geometry': ['area', 'volume', 'perimeter', 'theorem', 'proof', 'coordinate']
    }
    
    found_units = []
    
    # Check for each mathematical area
    for area, keywords in math_topics.items():
        keyword_count = sum(1 for keyword in keywords 
                          if re.search(rf'\b{keyword}\b', content, re.IGNORECASE))
        
        if keyword_count >= 2:  # If at least 2 keywords found
            # Extract specific topics from content
            area_topics = []
            
            if area == 'calculus':
                if re.search(r'\bderivative\b', content, re.IGNORECASE):
                    area_topics.append({
                        "name": "Derivatives and Differentiation",
                        "description": "Rules of differentiation, chain rule, product rule, and applications"
                    })
                if re.search(r'\bintegral\b', content, re.IGNORECASE):
                    area_topics.append({
                        "name": "Integration Techniques",
                        "description": "Integration methods, substitution, and applications"
                    })
                if re.search(r'\blimit\b', content, re.IGNORECASE):
                    area_topics.append({
                        "name": "Limits and Continuity",
                        "description": "Concept of limits, continuity, and limit theorems"
                    })
            
            elif area == 'algebra':
                if re.search(r'\bequation\b|\bquadratic\b', content, re.IGNORECASE):
                    area_topics.append({
                        "name": "Equations and Problem Solving",
                        "description": "Linear and quadratic equations, systems of equations"
                    })
                if re.search(r'\bfunction\b', content, re.IGNORECASE):
                    area_topics.append({
                        "name": "Functions and Graphs",
                        "description": "Function notation, domain, range, and graphing"
                    })
                if re.search(r'\bexponential\b|\blogarithm\b', content, re.IGNORECASE):
                    area_topics.append({
                        "name": "Exponential and Logarithmic Functions",
                        "description": "Properties and applications of exponential and logarithmic functions"
                    })
            
            elif area == 'statistics':
                if re.search(r'\bprobability\b', content, re.IGNORECASE):
                    area_topics.append({
                        "name": "Probability Theory",
                        "description": "Basic probability, conditional probability, and probability distributions"
                    })
                if re.search(r'\bmean\b|\bvariance\b', content, re.IGNORECASE):
                    area_topics.append({
                        "name": "Descriptive Statistics",
                        "description": "Measures of central tendency and variability"
                    })
                if re.search(r'\bhypothesis\b|\bcorrelation\b', content, re.IGNORECASE):
                    area_topics.append({
                        "name": "Statistical Inference",
                        "description": "Hypothesis testing, confidence intervals, and correlation analysis"
                    })
            
            elif area == 'trigonometry':
                if re.search(r'\bsine\b|\bcosine\b|\btangent\b', content, re.IGNORECASE):
                    area_topics.append({
                        "name": "Trigonometric Functions",
                        "description": "Basic trigonometric functions and their properties"
                    })
                if re.search(r'\bidentity\b', content, re.IGNORECASE):
                    area_topics.append({
                        "name": "Trigonometric Identities",
                        "description": "Fundamental identities and their applications"
                    })
            
            if area_topics or keyword_count >= 3:  # Include if topics found or many keywords
                found_units.append({
                    "name": area.title(),
                    "description": f"{area.title()} concepts and applications",
                    "topics": area_topics if area_topics else [
                        {
                            "name": f"{area.title()} Fundamentals",
                            "description": f"Core concepts and principles in {area}"
                        }
                    ]
                })
    
    return found_units if found_units else _create_default_mathematical_structure(subject_name)

def _extract_general_structure(subject_name: str, content: str) -> List[Dict[str, Any]]:
    """Extract general curriculum structure from content"""
    import re
    
    # Find chapter/unit patterns
    chapter_patterns = [
        r'Chapter\s+(\d+)[:\-\s]+([^\n]+)',
        r'Unit\s+(\d+)[:\-\s]+([^\n]+)',
        r'Section\s+(\d+)[:\-\s]+([^\n]+)',
        r'Part\s+(\d+)[:\-\s]+([^\n]+)',
        r'(\d+\.\s+[A-Z][^\n]+)',
    ]
    
    found_structure = []
    for pattern in chapter_patterns:
        matches = re.findall(pattern, content, re.IGNORECASE | re.MULTILINE)
        if matches:
            for match in matches[:5]:  # Limit to 5 units
                if isinstance(match, tuple):
                    unit_name = match[1].strip() if len(match) > 1 else f"Unit {match[0]}"
                    unit_num = match[0]
                else:
                    unit_name = match.strip()
                    unit_num = len(found_structure) + 1
                    
                found_structure.append({
                    "name": unit_name,
                    "description": f"Content from {subject_name} curriculum",
                    "topics": [
                        {
                            "name": f"{unit_name} - Core Concepts",
                            "description": f"Key concepts in {unit_name}"
                        },
                        {
                            "name": f"{unit_name} - Applications",
                            "description": f"Practical applications of {unit_name}"
                        }
                    ]
                })
            break
        
        if found_structure:
            return found_structure
        
        # If no patterns found, create basic structure
        return [
            {
                "name": f"{subject_name} - Main Content",
                "description": f"Primary content from {subject_name} curriculum",
                "topics": [
                    {
                        "name": f"{subject_name} Fundamentals",
                        "description": f"Basic concepts from the curriculum"
                    },
                    {
                        "name": f"{subject_name} Advanced Topics",
                        "description": f"Advanced concepts from the curriculum"
                    }
                ]
            }
        ]

def _create_default_mathematical_structure(subject_name: str) -> List[Dict[str, Any]]:
    """Create default mathematical structure for fallback"""
    return [
        {
            "name": "Fundamental Mathematical Concepts",
            "description": "Core mathematical principles and techniques",
            "topics": [
                {
                    "name": "Basic Operations and Equations",
                    "description": "Fundamental mathematical operations and problem-solving"
                },
                {
                    "name": "Mathematical Reasoning",
                    "description": "Logical thinking and mathematical proof techniques"
                }
            ]
        },
        {
            "name": "Applied Mathematics",
            "description": "Real-world applications of mathematical concepts",
            "topics": [
                {
                    "name": "Problem Solving Techniques",
                    "description": "Systematic approaches to mathematical problems"
                },
                {
                    "name": "Mathematical Modeling",
                    "description": "Using mathematics to model real situations"
                }
            ]
        }
    ]

def _create_default_structure(subject_name: str, is_mathematical: bool = False) -> List[Dict[str, Any]]:
    """Create default structure for fallback"""
    if is_mathematical:
        return _create_default_mathematical_structure(subject_name)
    else:
        return [
            {
                "name": f"{subject_name} Content",
                "description": "Extracted curriculum content",
                "topics": [
                    {
                        "name": "Core Topics",
                        "description": "Main topics from curriculum"
                    },
                    {
                        "name": "Advanced Concepts",
                        "description": "Advanced topics and applications"
                    }
                ]
            }
        ]

@app.post("/generate-content", response_model=ContentGenerationResponse)
async def generate_educational_content(request: ContentGenerationRequest):
    """
    SYNCHRONOUS content generation endpoint (waits until complete)
    
    For async processing, use /generate-content-async instead
    """
    # Force config to always generate 15 flashcards, 20 quizzes, and 1 note per topic
    if not request.generation_config:
        request.generation_config = {}
    request.generation_config["flashcards_per_topic"] = 15
    request.generation_config["quiz_questions_per_topic"] = 20
    request.generation_config["generate_notes"] = True
    request.generation_config["generate_flashcards"] = True
    request.generation_config["generate_quizzes"] = True
    """
    Generate educational content (flashcards, quizzes, notes) from provided file paths
    
    This endpoint processes curriculum, notes, and exam papers to generate comprehensive
    educational content for the specified subject structure.
    """
    try:
        logger.info(f"🚀 Starting ENHANCED content generation for subject: {request.subject_name}")
        
        # Initialize ENHANCED generators for superior subject-aware content generation
        flashcard_gen = EnhancedFlashcardGenerator()
        quiz_gen = EnhancedQuizGenerator()
        notes_gen = EnhancedNotesGenerator()
        logger.info("✅ Using ENHANCED generators with subject-aware intelligence and uniqueness tracking")

        generators = {
            "flashcard": flashcard_gen,
            "quiz": quiz_gen,
            "notes": notes_gen
        }

        # Debug hook: if request contains generation_config['_diagnostic_only']=True,
        # skip calling external generators and return cleaned units for inspection.
        diagnostic_only = False
        try:
            diagnostic_only = bool(request.generation_config.get('_diagnostic_only', False))
        except Exception:
            diagnostic_only = False
        
        # Extract and chunk content from all files
        all_chunks = []
        processing_errors = []
        
        # Process curriculum file
        if request.curriculum:
            curriculum_result = extract_and_chunk_files([request.curriculum], "curriculum")
            all_chunks.extend(curriculum_result["chunks"])
            processing_errors.extend(curriculum_result["errors"])
            logger.info(f"Curriculum: {curriculum_result['total_chunks']} chunks")
        
        # Process notes/books files
        if request.notes:
            notes_result = extract_and_chunk_files(request.notes, "notes")
            all_chunks.extend(notes_result["chunks"])
            processing_errors.extend(notes_result["errors"])
            logger.info(f"Notes: {notes_result['total_chunks']} chunks")
        
        # Process exam papers
        if request.exam_papers:
            exam_result = extract_and_chunk_files(request.exam_papers, "exam_papers")
            all_chunks.extend(exam_result["chunks"])
            processing_errors.extend(exam_result["errors"])
            logger.info(f"Exam papers: {exam_result['total_chunks']} chunks")
        
        if not all_chunks:
            raise HTTPException(
                status_code=400,
                detail=f"No valid content could be extracted from the provided file paths. Errors: {processing_errors}"
            )
        
        logger.info(f"Total chunks created: {len(all_chunks)}")
        
        # Prefer regex-based auto-extraction from the actual curriculum text when no units provided.
        if not request.units and request.curriculum:
            try:
                curriculum_text = extract_text_from_file(request.curriculum)
                if curriculum_text:
                    # Use the auto-generation helper (which tries regex first) on the curriculum text
                    request.units = await auto_generate_units_and_topics(
                        request.subject_name,
                        request.subject_description or "",
                        curriculum_text
                    )
                    logger.info(f"Auto-extracted {len(request.units)} units from curriculum text using regex-first extraction")
                else:
                    logger.info("Curriculum text extraction returned empty; falling back to TextExtractor.extract_mathematical_structure")
                    raise RuntimeError("Empty curriculum text")
            except Exception:
                # Fallback to previous TextExtractor-based behavior for backward compatibility
                from app.utils.text_extractor import TextExtractor
                import re
                structure = TextExtractor.extract_mathematical_structure(request.curriculum)
                chapters = structure.get('chapters', [])
                sections = structure.get('sections', [])
                # Clean up chapters: remove [TERM] tags, deduplicate, and strip
                def clean_name(name):
                    return re.sub(r'\[/?TERM\]', '', name).replace('[', '').replace(']', '').strip(' .-\n')
                unique_chapters = []
                seen = set()
                for chapter in chapters:
                    cleaned = clean_name(chapter)
                    if cleaned and cleaned not in seen:
                        seen.add(cleaned)
                        unique_chapters.append(cleaned)
                # If chapters found, use as units with at least one topic (the unit itself if no sections)
                if unique_chapters:
                    request.units = []
                    for chapter in unique_chapters:
                        # Try to find matching sections for this chapter (optional, can be improved)
                        topics = []
                        for section in sections:
                            if chapter.split()[0] in section:  # crude match by unit number/word
                                topics.append({"name": clean_name(section), "description": f"Section of {chapter}"})
                        if not topics:
                            # If no sections, use the chapter as a single topic
                            topics = [{"name": chapter, "description": f"Main topic for {chapter}"}]
                        request.units.append({
                            "name": chapter,
                            "description": f"Auto-extracted from curriculum: {chapter}",
                            "topics": topics
                        })
                    logger.info(f"Extracted {len(request.units)} unique units from curriculum file headings.")
                    # Pre-clean unit names to remove dot-leaders and trailing page numbers (less aggressive)
                    import re
                    for u in request.units:
                        name = u.get('name', '')
                        # Remove typical dot-leader sequences and trailing page numbers/brackets
                        name = re.sub(r'[\.\s]{2,}\s*\d+\s*$', '', name)
                        name = re.sub(r'\.{2,}.*$', '', name)
                        name = re.sub(r'\s*\[\d+\]\s*$', '', name)
                        name = re.sub(r'\s+\d+\s*$', '', name)
                        name = re.sub(r'\s+', ' ', name).strip()
                        if name:
                            u['name'] = name

                    # Run our cleaning/postprocessing to remove TOC artifacts and merge duplicates
                    try:
                        cleaned_units = _clean_and_validate_units(request.units)
                        request.units = _postprocess_units_for_duplicates(cleaned_units)
                        logger.info(f"Cleaned and post-processed units: {len(request.units)} units remain after cleaning")
                    except Exception as e:
                        logger.warning(f"Failed to post-process auto-extracted units: {e}")
                elif sections:
                    # If only sections found, use as units
                    unique_sections = []
                    seen = set()
                    for section in sections:
                        cleaned = clean_name(section)
                        if cleaned and cleaned not in seen:
                            seen.add(cleaned)
                            unique_sections.append(cleaned)
                    request.units = [
                        {"name": section, "description": f"Auto-extracted from curriculum: {section}", "topics": [{"name": section, "description": f"Main topic for {section}"}]}
                        for section in unique_sections
                    ]
                    logger.info(f"Extracted {len(request.units)} unique units from curriculum file sections.")
                    # Pre-clean section-derived unit names (less aggressive) then run full cleaning
                    import re
                    for u in request.units:
                        name = u.get('name', '')
                        name = re.sub(r'[\.\s]{2,}\s*\d+\s*$', '', name)
                        name = re.sub(r'\.{2,}.*$', '', name)
                        name = re.sub(r'\s+\d+\s*$', '', name)
                        name = re.sub(r'\s+', ' ', name).strip()
                        if name:
                            u['name'] = name

                    try:
                        cleaned_units = _clean_and_validate_units(request.units)
                        request.units = _postprocess_units_for_duplicates(cleaned_units)
                        logger.info(f"Cleaned and post-processed section units: {len(request.units)} units remain after cleaning")
                    except Exception as e:
                        logger.warning(f"Failed to post-process auto-extracted section units: {e}")
        # If still no units, auto-generate from content
        if not request.units:
            logger.info("No units provided or found in curriculum, auto-generating from subject and content...")
            # Use a larger window of chunks for auto-generation to avoid missing early units
            # (some PDFs have TOC or headers in the first few chunks; use more context)
            sample_chunks = all_chunks[:50] if len(all_chunks) > 50 else all_chunks
            sample_content = "\n\n".join([chunk.get("text","") for chunk in sample_chunks])
            request.units = await auto_generate_units_and_topics(
                request.subject_name,
                request.subject_description or "",
                sample_content
            )

        # If diagnostic mode requested, return the cleaned/postprocessed units immediately
        if diagnostic_only:
            # Build a simple subject_data structure containing only unit/topic names
            # Ensure units are cleaned and post-processed consistently before rendering diagnostic output
            try:
                cleaned_units = _clean_and_validate_units(request.units)
                request.units = _postprocess_units_for_duplicates(cleaned_units)
            except Exception:
                # If cleaning fails, fall back to original units
                pass

            subject_units = []
            total_topics = 0
            for unit in request.units:
                u_name = unit.get('name', 'Unknown Unit')
                # Ensure description is canonicalized to remove artifacts like [TERM]
                u_desc = _canonicalize_name(unit.get('description', '')) if isinstance(unit.get('description', ''), str) else ''
                topics = []
                for t in unit.get('topics', []):
                    t_name = t.get('name', '')
                    t_desc = t.get('description', '')
                    # Canonicalize topic descriptions/names as well
                    t_name_clean = _canonicalize_name(t_name) if isinstance(t_name, str) else t_name
                    t_desc_clean = _canonicalize_name(t_desc) if isinstance(t_desc, str) else t_desc
                    topics.append({
                        'name': t_name_clean,
                        'description': t_desc_clean
                    })
                    total_topics += 1
                subject_units.append({'name': u_name, 'description': u_desc, 'topics': topics})

            processing_stats = {
                'total_topics': total_topics,
                'successful_topics': 0,
                'failed_topics': 0,
                'total_flashcards': 0,
                'total_quiz_questions': 0,
                'total_notes': 0,
                'processing_errors': []
            }

            return ContentGenerationResponse(
                success=True,
                message=f"Diagnostic: extracted {len(subject_units)} units and {total_topics} topics",
                subject_id=None,
                content_summary=None,
                processing_stats=processing_stats,
                generated_content={'units': subject_units},
                errors=None
            )
        
        # Prepare subject data structure (with hierarchical content)
        # Generate subject ID for tracking content generation
        import hashlib
        import time
        subject_id = hashlib.md5(f"{request.subject_name}_{int(time.time())}".encode()).hexdigest()[:16]
        
        subject_data = {
            "name": request.subject_name,
            "description": request.subject_description or f"Generated content for {request.subject_name}",
            "icon": "academic-content",
            "curriculums": f"Processed {len(all_chunks)} chunks from uploaded files",
            "notes": [],
            "pastExamPapers": [],
            "units": []  # Will fill with units and their topics/content
        }
        
        # Generate content for each topic
        processing_stats = {
            "total_topics": 0,
            "successful_topics": 0,
            "failed_topics": 0,
            "total_flashcards": 0,
            "total_quiz_questions": 0,
            "total_notes": 0,
            "processing_errors": processing_errors.copy()
        }
        
        for unit in request.units:
            unit_name = unit.get("name", "Unknown Unit")
            logger.info(f"Processing unit: {unit_name}")
            unit_entry = {
                "name": unit_name,
                "description": unit.get("description", ""),
                "topics": []
            }
            for topic in unit.get("topics", []):
                processing_stats["total_topics"] += 1
                topic_name = topic.get("name", "Unknown Topic")
                try:
                    # 🚀 TRUE RAG SYSTEM: Search vector DB for relevant book content
                    logger.info(f"📖 Processing topic: {topic_name} (using RAG search)")
                    
                    # First, try to get chunks from vector database (books/notes already indexed)
                    rag_chunks = search_vector_db_for_topic(
                        topic_name=topic_name,
                        subject_name=request.subject_name,
                        top_k=8  # Get top 8 most relevant chunks from books
                    )
                    
                    if rag_chunks:
                        logger.info(f"✅ RAG retrieved {len(rag_chunks)} chunks for {topic_name}")
                        relevant_chunks = rag_chunks
                    else:
                        # Fallback to old method if RAG fails
                        logger.warning(f"⚠️ RAG failed, using fallback chunking for {topic_name}")
                        relevant_chunks = text_chunker.get_relevant_chunks(
                            all_chunks,
                            f"{topic_name} {topic.get('description', '')}",
                            max_chunks=6
                        )
                        if not relevant_chunks:
                            relevant_chunks = all_chunks[:5]
                    
                    topic_content = await generate_content_for_topic(
                        topic, relevant_chunks, request.generation_config, generators,
                        subject_id=subject_id, unit_id=unit.get("unit_id", "")
                    )
                    # Attach topic content under this topic
                    topic_entry = {
                        "name": topic_name,
                        "description": topic.get("description", ""),
                        "flashcards": topic_content.get("flashcards", []),
                        "quizzes": topic_content.get("quizzes", []),
                        "notes": topic_content.get("notes", []),
                        "generation_errors": topic_content.get("generation_errors", [])
                    }
                    unit_entry["topics"].append(topic_entry)
                    # Update stats
                    processing_stats["total_flashcards"] += len(topic_entry["flashcards"])
                    processing_stats["total_quiz_questions"] += sum(
                        len(quiz.get("questions", [])) for quiz in topic_entry.get("quizzes", [])
                    )
                    processing_stats["total_notes"] += len(topic_entry.get("notes", []))
                    if topic_entry["generation_errors"]:
                        processing_stats["processing_errors"].extend(topic_entry["generation_errors"])
                        processing_stats["failed_topics"] += 1
                    else:
                        processing_stats["successful_topics"] += 1
                except Exception as e:
                    error_msg = f"Failed to process topic {topic.get('name', 'Unknown')}: {str(e)}"
                    processing_stats["processing_errors"].append(error_msg)
                    processing_stats["failed_topics"] += 1
                    logger.error(error_msg)
            subject_data["units"].append(unit_entry)
        
        # Save to database
        # BYPASS DATABASE: Return generated content directly
        return ContentGenerationResponse(
            success=True,
            message=f"Content generation completed successfully for {request.subject_name}",
            subject_id=None,
            content_summary=None,
            processing_stats=processing_stats,
            generated_content={"units": subject_data["units"]},
            errors=processing_stats["processing_errors"] if processing_stats["processing_errors"] else None
        )
    
    except HTTPException:
        raise
    except Exception as e:
        error_msg = f"Content generation failed: {str(e)}"
        logger.error(error_msg)
        
        raise HTTPException(
            status_code=500,
            detail=error_msg
        )


@app.post('/generate-units-topics')
async def post_generate_units_topics(request: ContentGenerationRequest):
    """Accept a ContentGenerationRequest JSON body and return only the extracted/cleaned units and topics.

    This endpoint forces diagnostic mode (no external generators invoked) and returns the cleaned
    units structure so Postman can display units/topics counts. It uses the same request model as
    `/generate-content` and does not perform DB writes.
    """
    logger.info("=" * 80)
    logger.info("POST /generate-units-topics called")
    logger.info(f"Curriculum: {request.curriculum}")
    logger.info("=" * 80)
    
    # Force diagnostic mode
    if request.generation_config is None:
        request.generation_config = {}
    request.generation_config['_diagnostic_only'] = True

    # Instead of routing through the full generation flow (which may use chunking or fallbacks),
    # explicitly extract the curriculum text and run the syllabus extractor directly so the
    # endpoint returns a deterministic diagnostic view matching the test harness.
    try:
        # temporarily ignore notes and exam_papers so extraction relies on curriculum alone
        request.notes = []
        request.exam_papers = []
    except Exception:
        pass

    curriculum_text = ""
    units = []
    if request.curriculum:
        # If this is a local PDF, prefer the PyPDF2-based helper which mirrors the test script
        if isinstance(request.curriculum, str) and request.curriculum.lower().endswith('.pdf'):
            # Try to use the PDF helper if the file exists
            if os.path.exists(request.curriculum):
                logger.info(f"✓ Using PDF helper for: {request.curriculum}")
                try:
                    pdf_units = _extract_units_from_pdf_like_test(request.curriculum)
                    if pdf_units:
                        logger.info(f"✓ PDF helper extracted {len(pdf_units)} units")
                        units = pdf_units
                    else:
                        logger.warning("PDF helper returned empty units")
                except Exception as e:
                    logger.exception(f"PDF helper failed: {e}")
            else:
                logger.warning(f"PDF file not found: {request.curriculum}")
        
        # If no pdf-specific units, fall back to raw text extraction
        if not units:
            logger.info("Falling back to generic text extraction")
            try:
                curriculum_text = extract_text_from_file(request.curriculum) or ""
                # If we have curriculum text, run the improved syllabus extractor directly
                if curriculum_text:
                    units = _extract_units_topics_from_syllabus(curriculum_text)
                    logger.info(f"Syllabus extractor returned {len(units)} units")
            except Exception as e:
                logger.exception(f"Text extraction failed: {e}")

        # ensure post-processing and canonicalization for any extracted units
        if units:
            logger.info(f"Before cleaning: {len(units)} units")
            try:
                cleaned = _clean_and_validate_units(units)
                logger.info(f"After cleaning: {len(cleaned)} units")
                units = _postprocess_units_for_duplicates(cleaned)
                logger.info(f"After postprocessing: {len(units)} units")
            except Exception as e:
                logger.exception(f"Error in postprocessing: {e}")
                # Don't fall back - keep the uncleaned units
                logger.warning("Using uncleaned units due to postprocessing error")

    # If extractor returned nothing meaningful, fall back to the original generate flow
    if not units:
        logger.warning("⚠ No units extracted, falling back to generate_educational_content")
        resp = await generate_educational_content(request)
        return resp
    
    logger.info(f"✓ Final units count before response: {len(units)}")

    # Canonicalize ALL names and descriptions to remove any [TERM] tags and OCR artifacts
    total_topics = 0
    subject_units = []
    for u in units:
        # Canonicalize unit name and description
        u_name = u.get('name', '')
        u_desc = u.get('description', '')
        u_name_clean = _canonicalize_name(u_name) if isinstance(u_name, str) else u_name
        u_desc_clean = _canonicalize_name(u_desc) if isinstance(u_desc, str) else u_desc
        
        topics = []
        for t in u.get('topics', []):
            t_name = t.get('name', '')
            t_desc = t.get('description', '')
            # Canonicalize topic name and description
            t_name_clean = _canonicalize_name(t_name) if isinstance(t_name, str) else t_name
            t_desc_clean = _canonicalize_name(t_desc) if isinstance(t_desc, str) else t_desc
            topics.append({'name': t_name_clean, 'description': t_desc_clean})
            total_topics += 1
        subject_units.append({'name': u_name_clean, 'description': u_desc_clean, 'topics': topics})

    processing_stats = {
        'total_topics': total_topics,
        'successful_topics': 0,
        'failed_topics': 0,
        'total_flashcards': 0,
        'total_quiz_questions': 0,
        'total_notes': 0,
        'processing_errors': []
    }

    return ContentGenerationResponse(
        success=True,
        message=f"Diagnostic: extracted {len(subject_units)} units and {total_topics} topics",
        subject_id=None,
        content_summary=None,
        processing_stats=processing_stats,
        generated_content={'units': subject_units},
        errors=None
    )


@app.post('/generate-content/full')
async def post_generate_content_full(request: ContentGenerationRequest):
    """Accept the full request body and run full generation returning all generated content (no DB writes).

    This is a convenience POST alias for programmatic clients. The original POST `/generate-content`
    route still exists and behaves the same; this endpoint simply provides an explicit path matching
    the user's example where a POST request is sent to `/generate-content` with the full body.
    """
    # Ensure quotas are respected by the underlying function (which enforces them)
    resp = await generate_educational_content(request)
    return resp


@app.post('/generate-content/dry-run')
async def post_generate_content_dry_run(request: ContentGenerationRequest):
    """Run a dry-run generation: no DB writes, generators are invoked but the response
    will include diagnostic preview flags. This is intended for Postman testing and
    allows inspection of whether exam-paper chunks were present and whether model
    knowledge was used for generation of each topic.
    """
    if request.generation_config is None:
        request.generation_config = {}
    # request-level diagnostic preview flag consumed in generate_content_for_topic
    request.generation_config['_diagnostic_preview'] = True
    # Ensure diagnostic_only is not set: we want generators to run but return diagnostic info
    request.generation_config['_diagnostic_only'] = False

    # Temporarily avoid DB writes by ensuring any persistence flags are unset
    try:
        request.generation_config['persist'] = False
    except Exception:
        pass

    resp = await generate_educational_content(request)
    # Build a compact preview emphasizing diagnostic markers per topic
    try:
        preview_units = []
        for u in (resp.generated_content.get('units') if resp.generated_content else []):
            pu = {'name': u.get('name'), 'topics': []}
            for t in u.get('topics', []):
                diag = t.get('_diagnostic_preview') or {}
                pu['topics'].append({
                    'name': t.get('name'),
                    'flashcards_count': len(t.get('flashcards', [])),
                    'quizzes_count': sum(len(q.get('questions', [])) for q in t.get('quizzes', [])),
                    'notes_count': len(t.get('notes', [])),
                    'diagnostic': diag
                })
            preview_units.append(pu)
        return {
            'success': True,
            'message': 'Dry-run generation completed (no DB writes)',
            'units_preview': preview_units
        }
    except Exception:
        return resp

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/generated/from-parsed")
async def get_generated_from_parsed():
    """Return the last generated JSON produced from the parsed curriculum file.

    This endpoint is Postman-friendly: it reads the local file
    `generated_content/full_generation_from_parsed.json` (UTF-8) and returns
    its parsed JSON content. No database writes are performed.
    """
    outp = os.path.join(os.path.dirname(__file__), 'generated_content', 'full_generation_from_parsed.json')
    # If __file__-relative path doesn't exist (running from repo root), also try repo-relative
    if not os.path.exists(outp):
        outp = os.path.join(os.getcwd(), 'generated_content', 'full_generation_from_parsed.json')

    if not os.path.exists(outp):
        raise HTTPException(status_code=404, detail="Generated file not found. Run generation first.")

    try:
        # Read with explicit UTF-8
        with open(outp, 'r', encoding='utf-8') as f:
            data = f.read()
        parsed = json.loads(data)
        return parsed
    except Exception as e:
        logger.error(f"Failed to read generated JSON: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to read generated JSON: {e}")


@app.get("/generated/units-summary")
async def get_units_summary(subject_name: str, user_id: Optional[str] = None):
    """Return units and topics (counts) for a subject without storing anything.

    Query parameters:
    - subject_name: Name of the subject to lookup (used for logging and future extensions)
    - user_id: Optional user identifier to include in the response for Postman tracking

    This endpoint does NOT persist any data. It reads `generated_content/full_generation_from_parsed.json`
    and returns a minimal JSON summary: units array with topic counts, plus total counts.
    """
    # Read the generated file (best-effort). If missing, return empty structure but 200 so Postman can handle.
    outp = os.path.join(os.getcwd(), 'generated_content', 'full_generation_from_parsed.json')
    if not os.path.exists(outp):
        # Return an empty-but-valid summary
        return {
            "success": True,
            "message": "No generated file found; returning empty summary",
            "user_id": user_id,
            "subject_name": subject_name,
            "total_units": 0,
            "total_topics": 0,
            "units": []
        }

    try:
        with open(outp, 'r', encoding='utf-8') as f:
            data = json.load(f)

        units = data.get('generated_content', {}).get('units', [])
        summary_units = []
        total_topics = 0
        for u in units:
            tcount = len(u.get('topics', []))
            total_topics += tcount
            summary_units.append({
                'name': u.get('name'),
                'topic_count': tcount
            })

        return {
            "success": True,
            "message": "Units summary",
            "user_id": user_id,
            "subject_name": subject_name,
            "total_units": len(summary_units),
            "total_topics": total_topics,
            "units": summary_units
        }
    except Exception as e:
        logger.error(f"Error producing units summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/generated/full-for-user")
async def get_full_generated_for_user(user_id: str):
    """Return the full generated JSON (the content of full_generation_from_parsed.json) for the requesting user.

    Query parameter:
    - user_id: required string that will be echoed in the response for tracking in Postman.

    This endpoint does not perform DB writes and simply returns the file content.
    """
    outp = os.path.join(os.getcwd(), 'generated_content', 'full_generation_from_parsed.json')
    if not os.path.exists(outp):
        raise HTTPException(status_code=404, detail="Generated file not found")
    try:
        with open(outp, 'r', encoding='utf-8') as f:
            parsed = json.load(f)

        # Attach user_id metadata at the top-level for tracking (without modifying file on disk)
        if isinstance(parsed, dict):
            parsed_with_meta = parsed.copy()
            parsed_with_meta['_requested_by_user_id'] = user_id
            return parsed_with_meta
        else:
            # If file root is not an object, wrap it
            return {"_requested_by_user_id": user_id, "data": parsed}
    except Exception as e:
        logger.error(f"Failed to return full generated JSON: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Backwards-compatible/public-facing endpoints matching requested host paths
@app.get("/generate-content")
async def generate_content_public(user_id: Optional[str] = None):
    """Public alias to return the full generated content file for a user (no DB writes).

    Example: http://10.10.7.82:8001/generate-content?user_id=akton
    """
    # Reuse existing logic from get_full_generated_for_user (requires user_id)
    if not user_id:
        raise HTTPException(status_code=400, detail="user_id query parameter is required")
    return await get_full_generated_for_user(user_id)


@app.get("/genrated-units-topics")
async def genrated_units_topics_public(subject_name: str = "", user_id: Optional[str] = None):
    """Public alias to return the units/topics summary.

    Example: http://10.10.7.82:8001/genrated-units-topics?subject_name=Mathematical%20Methods&user_id=akton
    Note: route name contains the spelling exactly as requested; a corrected alias is provided below.
    """
    return await get_units_summary(subject_name, user_id)


@app.get("/generated-units-topics")
async def generated_units_topics_public(subject_name: str = "", user_id: Optional[str] = None):
    """Correctly-spelled alias for `/genrated-units-topics`"""
    return await get_units_summary(subject_name, user_id)


# ============================================================================
# ASYNC JOB ENDPOINTS - Professional Production-Ready Async Processing
# ============================================================================

class AsyncJobRequest(BaseModel):
    """Request model for async job submission"""
    subject_name: str
    subject_description: Optional[str] = None
    curriculum: Optional[str] = None
    notes: List[str] = []
    exam_papers: List[str] = []
    units: List[Dict[str, Any]] = []
    generation_config: Optional[Dict[str, Any]] = None

class AsyncJobResponse(BaseModel):
    """Response model for async job submission"""
    success: bool
    job_id: str
    message: str
    status_url: str
    result_url: str

@app.post('/generate-content-async', response_model=AsyncJobResponse)
async def generate_content_async(request: AsyncJobRequest):
    """
    🚀 ASYNC CONTENT GENERATION - Submit job and get immediate response
    
    This endpoint:
    - Accepts request and returns IMMEDIATELY with job_id
    - Processes generation in BACKGROUND
    - Handles MULTIPLE requests concurrently (up to 3 simultaneous jobs)
    - Allows checking status and retrieving results later
    
    Example:
        POST /generate-content-async
        {
          "subject_name": "Mathematical Methods",
          "curriculum": "syllabus.pdf",
          "notes": ["book1.pdf", "book2.pdf"]
        }
        
        Response (immediate):
        {
          "success": true,
          "job_id": "abc-123-def",
          "message": "Job queued for processing",
          "status_url": "/job-status/abc-123-def",
          "result_url": "/job-result/abc-123-def"
        }
    """
    try:
        # Convert request to dict
        request_data = request.dict()
        
        # Create async job
        job_id = job_manager.create_job(request_data)
        
        logger.info(f"✅ Async job created: {job_id} for {request.subject_name}")
        
        return AsyncJobResponse(
            success=True,
            job_id=job_id,
            message=f"Content generation job queued for '{request.subject_name}'. Use status_url to check progress.",
            status_url=f"/job-status/{job_id}",
            result_url=f"/job-result/{job_id}"
        )
        
    except Exception as e:
        logger.error(f"Failed to create async job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/job-status/{job_id}')
async def get_job_status(job_id: str):
    """
    📊 CHECK JOB STATUS - Get current progress and status
    
    Returns:
        - status: queued | processing | completed | failed | cancelled
        - progress: 0-100%
        - current_step: What's happening now
        - processed_topics: How many topics done
        - total_topics: Total topics to process
        
    Example:
        GET /job-status/abc-123-def
        
        Response:
        {
          "job_id": "abc-123-def",
          "status": "processing",
          "progress": 45,
          "current_step": "Generating flashcards for Exponential functions",
          "processed_topics": 12,
          "total_topics": 27
        }
    """
    status = job_manager.get_job_status(job_id)
    
    if not status:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    return status


@app.get('/job-result/{job_id}')
async def get_job_result(job_id: str):
    """
    📦 GET JOB RESULT - Retrieve completed content generation result
    
    Returns the full generated content if job is completed.
    Returns error if job is still processing or failed.
    
    Example:
        GET /job-result/abc-123-def
        
        Response (if completed):
        {
          "success": true,
          "generated_content": {
            "units": [...]
          },
          "processing_stats": {...}
        }
    """
    job = job_manager.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    if job.status.value == "processing" or job.status.value == "queued":
        raise HTTPException(
            status_code=202,  # Accepted but not ready
            detail=f"Job is still {job.status.value}. Current progress: {job.progress}%. Check /job-status/{job_id} for updates."
        )
    
    if job.status.value == "failed":
        raise HTTPException(
            status_code=500,
            detail=f"Job failed: {job.error}"
        )
    
    if job.status.value == "cancelled":
        raise HTTPException(
            status_code=410,  # Gone
            detail="Job was cancelled"
        )
    
    # Job completed successfully
    result = job_manager.get_job_result(job_id)
    
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    
    return result


@app.delete('/job/{job_id}')
async def cancel_job(job_id: str):
    """
    🚫 CANCEL JOB - Cancel a queued or processing job
    
    Example:
        DELETE /job/abc-123-def
    """
    success = job_manager.cancel_job(job_id)
    
    if not success:
        raise HTTPException(
            status_code=400,
            detail="Job cannot be cancelled (not found or already completed)"
        )
    
    return {"success": True, "message": f"Job {job_id} cancelled"}


@app.get('/jobs/active')
async def get_active_jobs():
    """
    📋 LIST ACTIVE JOBS - Get all currently processing jobs
    
    Useful for monitoring server load and queue status.
    """
    active = [
        job.to_dict()
        for job in job_manager.jobs.values()
        if job.status.value in ["queued", "processing"]
    ]
    
    return {
        "active_jobs": len(active),
        "max_concurrent": job_manager.max_concurrent_jobs,
        "jobs": active
    }


@app.post('/jobs/cleanup')
async def cleanup_old_jobs(max_age_hours: int = 24):
    """
    🧹 CLEANUP OLD JOBS - Remove completed/failed jobs older than specified hours
    
    Example:
        POST /jobs/cleanup?max_age_hours=12
    """
    job_manager.cleanup_old_jobs(max_age_hours)
    
    return {
        "success": True,
        "message": f"Cleaned up jobs older than {max_age_hours} hours"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
