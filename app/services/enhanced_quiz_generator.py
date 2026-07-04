"""
Enhanced Quiz Generator with Subject-Aware Intelligence and Uniqueness Tracking
Generates exam-quality, subject-specific questions with no repetition
"""
from app.core.openai_client import OpenAIClient
from app.database import db
import json
import random
import re
import hashlib
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class EnhancedQuizGenerator:
    def __init__(self):
        self.openai_client = OpenAIClient()
        from app.utils.robust_json_parser import RobustJSONParser
        self.json_parser = RobustJSONParser()
        self.question_history_collection = db.generated_questions_history
        
    def _generate_question_fingerprint(self, question_text: str) -> str:
        """Generate unique fingerprint for question text to detect duplicates"""
        # Normalize question text
        normalized = re.sub(r'\s+', ' ', question_text.lower().strip())
        normalized = re.sub(r'[^\w\s]', '', normalized)  # Remove punctuation
        return hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    
    def _is_duplicate_question(self, question_text: str, subject_id: str, topic_name: str, 
                              time_window_days: int = 30) -> bool:
        """Check if question was recently generated for this subject/topic"""
        fingerprint = self._generate_question_fingerprint(question_text)
        
        cutoff_date = datetime.utcnow() - timedelta(days=time_window_days)
        
        existing = self.question_history_collection.find_one({
            "fingerprint": fingerprint,
            "subject_id": subject_id,
            "topic_name": topic_name,
            "generated_at": {"$gte": cutoff_date}
        })
        
        return existing is not None
    
    def _store_generated_questions(self, questions: List[Dict], subject_id: str, 
                                   topic_name: str, subject_type: str):
        """Store generated questions in history for deduplication"""
        history_entries = []
        
        for question in questions:
            question_text = question.get('questionText', '')
            if not question_text:
                continue
                
            fingerprint = self._generate_question_fingerprint(question_text)
            
            history_entry = {
                "fingerprint": fingerprint,
                "question_text": question_text,
                "subject_id": subject_id,
                "topic_name": topic_name,
                "subject_type": subject_type,
                "question_type": question.get('questionType', 'mcq'),
                "difficulty": question.get('difficultyLevel', 'medium'),
                "generated_at": datetime.utcnow()
            }
            history_entries.append(history_entry)
        
        if history_entries:
            try:
                self.question_history_collection.insert_many(history_entries)
                logger.info(f"Stored {len(history_entries)} questions in history")
            except Exception as e:
                logger.error(f"Failed to store question history: {e}")
    
    def _detect_subject_type(self, context: str, topic_name: str) -> str:
        """Enhanced subject detection for all STEM and non-STEM subjects"""
        combined = f"{context} {topic_name}".lower()
        
        # Math indicators
        math_keywords = ['calculus', 'algebra', 'function', 'derivative', 'integral', 'logarithm', 
                        'exponential', 'trigonometry', 'equation', 'polynomial', 'matrix', 'vector',
                        'probability', 'statistics', 'geometry', 'theorem', 'proof', 'mathematical',
                        'differential', 'sine', 'cosine', 'tangent', 'limits', 'series']
        
        # Physics indicators
        physics_keywords = ['force', 'motion', 'energy', 'velocity', 'acceleration', 'momentum',
                           'electric', 'magnetic', 'wave', 'optics', 'thermodynamics', 'quantum',
                           'mechanics', 'circuit', 'field', 'particle', 'collision', 'newton',
                           'joule', 'watt', 'voltage', 'current', 'resistance', 'mass', 'gravity']
        
        # Chemistry indicators
        chemistry_keywords = ['molecule', 'atom', 'reaction', 'compound', 'element', 'acid', 'base',
                             'oxidation', 'reduction', 'equilibrium', 'bond', 'organic', 'ion',
                             'electron', 'periodic', 'mole', 'chemical', 'solution', 'catalyst',
                             'ph', 'stoichiometry', 'valence', 'isotope']
        
        # Biology indicators
        biology_keywords = ['cell', 'dna', 'organism', 'evolution', 'species', 'protein', 'gene',
                           'photosynthesis', 'ecosystem', 'bacteria', 'virus', 'tissue', 'organ',
                           'metabolism', 'enzyme', 'reproduction', 'ecology']
        
        # Calculate scores
        math_score = sum(1 for kw in math_keywords if kw in combined)
        physics_score = sum(1 for kw in physics_keywords if kw in combined)
        chemistry_score = sum(1 for kw in chemistry_keywords if kw in combined)
        biology_score = sum(1 for kw in biology_keywords if kw in combined)
        
        scores = {
            'math': math_score,
            'physics': physics_score,
            'chemistry': chemistry_score,
            'biology': biology_score
        }
        
        max_score = max(scores.values())
        if max_score >= 3:
            return max(scores, key=scores.get)
        
        return 'other'
    
    def _get_subject_config(self, subject_type: str) -> Dict[str, Any]:
        """Get subject-specific configuration for question generation"""
        
        configs = {
            'math': {
                'exam_writer_type': "ELITE MATHEMATICS exam writer specialized in VCE/A-Level/IB mathematics",
                'calculation_focus': 95,
                'conceptual_focus': 5,
                'theory_focus': 0,
                'focus_instruction': """
🔢 MATHEMATICS - EXTREME DIFFICULTY MANDATE:

🚫 ABSOLUTELY FORBIDDEN (INSTANT REJECTION):
- Questions without numbers → REJECTED
- "What is X?" definition questions → REJECTED  
- "True/False" questions → REJECTED
- Simple memorization → REJECTED
- Questions solvable by 12-year-olds → REJECTED
- Any question without multi-step calculation → REJECTED

✅ MANDATORY (95% OF ALL QUESTIONS):
- Multi-step NUMERICAL calculations requiring 2-4 minutes
- Apply chain rule, product rule, quotient rule with ACTUAL numbers
- Solve equations with logarithms, exponents, fractions
- Evaluate derivatives/integrals at SPECIFIC points
- Combine multiple concepts (e.g., chain rule + substitution)

🎯 DIFFICULTY CALIBRATION:
- VCE Mathematical Methods Exam 2 difficulty
- Every question needs pen, paper, and calculator
- Wrong answers from REAL student errors (sign mistakes, forgot +C, chain rule errors)
- No guessing - pure calculation only

""",
                'question_examples': """
✅ MANDATORY QUESTION STYLE (EVERY QUESTION LIKE THIS):

1. "f(x) = (2x³-5)e^(4x). Calculate f'(1). Options: [34e^4, 26e^4, 30e^4, 22e^4, 38e^4]"
   → Product rule + chain rule + evaluation = HARD

2. "Solve 3^(2x+1) = 81 for x. Options: [3/2, 1, 2, 5/2, 3]"
   → Exponent laws + equation solving = MEDIUM-HARD

3. "∫₀² (4x-1)²dx = ? Options: [28/3, 32/3, 10, 8, 36/3]"
   → Expand + integrate + evaluate = HARD

4. "y = ln(x²+4x). Find dy/dx at x=2. Options: [2/3, 1/2, 4/7, 8/12, 1]"
   → Chain rule for ln + evaluation = HARD

5. "If g(x) = x/(x²-1), find g'(3). Options: [-1/4, -3/16, 1/8, -5/32, -1/8]"
   → Quotient rule + algebra + evaluation = VERY HARD

6. "Solve log₄(x+3) = 3 for x. Options: [61, 64, 58, 67, 60]"
   → Logarithm to exponential + solve = MEDIUM-HARD

❌ NEVER GENERATE THESE (EXAMPLES OF BAD QUESTIONS):
- "What is the derivative of x²?" → Too simple, memorization
- "True/False: e ≈ 2.718" → Not calculation
- "Which rule applies to (fg)'?" → Theory, not math
- "Sketch y = x²" → No numerical answer

🔥 EVERY QUESTION MUST:
1. Have 4-5 numerical options (not text)
2. Require 2+ calculation steps  
3. Test understanding through DOING, not recalling
4. Use different numbers each generation (randomize!)
5. Be impossible to solve mentally - need working
""",
                'randomization_instruction': """
🎲 UNIQUENESS REQUIREMENTS:
- Use random coefficient values between 2-9
- Vary exponents between 2-5
- Use different function compositions each time
- Change numerical contexts and scenarios
- Add timestamp-based randomization seed for complete uniqueness
"""
            },
            
            'physics': {
                'exam_writer_type': "ELITE PHYSICS exam writer specialized in VCE Physics/IB Physics/A-Level Physics",
                'calculation_focus': 75,
                'conceptual_focus': 20,
                'theory_focus': 5,
                'focus_instruction': """
🔬 PHYSICS FOCUS - PRODUCTION-LEVEL STANDARDS:
- **75% SCENARIO-BASED CALCULATIONS** - Real physics problems with numbers and units
- **20% CONCEPTUAL** understanding of physical principles
- **5% THEORY** for fundamental laws only
- EVERY question should involve real-world scenarios with numerical calculations
- Use proper SI units throughout
- Include g=9.8m/s² or g=10m/s² consistently
- Focus on mechanics, electricity, waves, energy calculations
""",
                'question_examples': """
EXCELLENT Physics Question Examples:
✓ "A 5kg mass falls from rest through 20m. Calculate velocity on impact (use g=10m/s²). Options: [20m/s, 10m/s, 40m/s, 14.1m/s, 200m/s]"
✓ "24V battery powers 6Ω resistor. Calculate power dissipated. Options: [96W, 4W, 144W, 48W, 24W]"
✓ "Car accelerates uniformly from 0 to 25m/s in 5s. Find distance traveled. Options: [62.5m, 125m, 25m, 50m, 100m]"
✓ "Force of 20N acts on 4kg mass. Calculate acceleration. Options: [5m/s², 80m/s², 2.5m/s², 16m/s², 10m/s²]"
✓ "Light travels air→glass (n=1.5) at 30°. Find refraction angle using Snell's law. Options: [19.5°, 30°, 45°, 48.6°, 15°]"
✓ "Spring k=100N/m compressed 0.2m. Calculate elastic PE. Options: [2J, 4J, 10J, 20J, 0.4J]"

AVOID:
✗ "What is Newton's first law?" (Pure theory)
✗ "Define velocity" (Definition)
""",
                'randomization_instruction': """
🎲 UNIQUENESS REQUIREMENTS:
- Vary masses between 2-10kg
- Use different spring constants (50-200 N/m)
- Change velocities and accelerations
- Alternate between g=9.8 and g=10 m/s²
- Use different voltage/resistance combinations
"""
            },
            
            'chemistry': {
                'exam_writer_type': "ELITE CHEMISTRY exam writer specialized in VCE Chemistry/IB Chemistry/A-Level Chemistry",
                'calculation_focus': 65,
                'conceptual_focus': 25,
                'theory_focus': 10,
                'focus_instruction': """
🧪 CHEMISTRY FOCUS - PRODUCTION-LEVEL STANDARDS:
- **65% CHEMICAL CALCULATIONS** - Moles, stoichiometry, concentrations, yields
- **25% REACTION EQUATIONS** - Balancing, predicting products, mechanisms
- **10% CONCEPTUAL** understanding of chemical principles
- EVERY question should involve equations, calculations, or reactions
- Use proper chemical notation and formulas
- Include atomic masses: H=1, C=12, N=14, O=16, Na=23, Cl=35.5, etc.
""",
                'question_examples': """
EXCELLENT Chemistry Question Examples:
✓ "Balance: __C₃H₈ + __O₂ → __CO₂ + __H₂O. Coefficients are: Options: [1,5,3,4 | 1,4,3,4 | 2,10,6,8 | 1,3,3,4 | 2,5,6,4]"
✓ "Calculate moles in 36g H₂O (H=1, O=16). Options: [2mol, 1mol, 18mol, 0.5mol, 36mol]"
✓ "If 4mol Na reacts with excess Cl₂, mass of NaCl formed? (Na=23, Cl=35.5) Options: [234g, 117g, 468g, 58.5g, 292g]"
✓ "pH = 3 solution. Find [H⁺] concentration. Options: [10⁻³M, 10³M, 3M, 0.001M, 10⁻⁹M]"
✓ "Complete: 2H₂ + O₂ → __. Options: [2H₂O, H₂O, H₂O₂, 2H₂O₂, 4H₂O]"
✓ "Oxidation state of S in H₂SO₄. Options: [+6, +4, -2, +2, +8]"

AVOID:
✗ "What is an acid?" (Definition)
✗ "Name three elements" (Too basic)
""",
                'randomization_instruction': """
🎲 UNIQUENESS REQUIREMENTS:
- Vary compound formulas and balancing coefficients
- Use different molar masses and quantities
- Change pH values and concentrations
- Alternate reaction types
- Use different element combinations
"""
            },
            
            'biology': {
                'exam_writer_type': "ELITE BIOLOGY exam writer specialized in VCE Biology/IB Biology/A-Level Biology",
                'calculation_focus': 30,
                'conceptual_focus': 50,
                'theory_focus': 20,
                'focus_instruction': """
🧬 BIOLOGY FOCUS - PRODUCTION-LEVEL STANDARDS:
- **50% CONCEPTUAL** understanding and application
- **30% SCENARIO-BASED** with diagrams and data analysis
- **20% THEORY** for key biological principles
- Focus on processes, systems, and relationships
- Include data interpretation questions
- Use real biological scenarios and case studies
""",
                'question_examples': """
EXCELLENT Biology Question Examples:
✓ "In a population of 1000, allele frequency p=0.6. Calculate heterozygote frequency using Hardy-Weinberg. Options: [0.48, 0.36, 0.16, 0.24, 0.64]"
✓ "Photosynthesis rate increases with light intensity until saturation. Which factor becomes limiting? Options: [CO₂/temperature, light, water, oxygen, chlorophyll]"
✓ "If DNA strand is ATGCCG, what is complementary RNA? Options: [UACGGC, TACGGC, AUGCCG, ATGCCG, UACGGU]"
""",
                'randomization_instruction': """
🎲 UNIQUENESS REQUIREMENTS:
- Vary population sizes and allele frequencies
- Use different enzyme/substrate scenarios
- Change DNA/RNA sequences
- Alternate organism examples
"""
            },
            
            'other': {
                'exam_writer_type': "ELITE exam writer specialized in creating high-quality educational assessments",
                'calculation_focus': 25,
                'conceptual_focus': 50,
                'theory_focus': 25,
                'focus_instruction': """
📚 BALANCED FOCUS - PRODUCTION-LEVEL STANDARDS:
- **50% APPLICATION** and scenario-based questions
- **25% CONCEPTUAL** analysis and understanding  
- **25% KNOWLEDGE** and theory questions
- Balance practical application with conceptual understanding
- Use real-world examples and case studies
- Focus on critical thinking and analysis
""",
                'question_examples': """
EXCELLENT General Question Examples:
✓ Application questions with specific scenarios
✓ Analysis and evaluation questions
✓ Compare and contrast with concrete examples
✓ Problem-solving in context
""",
                'randomization_instruction': """
🎲 UNIQUENESS REQUIREMENTS:
- Use varied scenarios and contexts
- Change examples and case studies
- Alternate question frameworks
- Vary difficulty progressions
"""
            }
        }
        
        return configs.get(subject_type, configs['other'])
    
    def generate(self, context: str, subject_type: str, topic_name: str = "", 
                num_questions: int = 20, subject_id: str = "", unit_id: str = ""):
        """
        Generate subject-aware, exam-quality quiz questions with uniqueness guarantee
        """
        # Detect subject type if not provided or is generic
        detected_subject = self._detect_subject_type(context, topic_name)
        if subject_type == "academic" or not subject_type:
            subject_type = detected_subject
        
        # Get subject-specific configuration
        config = self._get_subject_config(detected_subject)
        
        # Ensure minimum 20 questions per topic
        actual_questions = max(num_questions, 20)
        
        # Difficulty distribution
        easy_count = int(actual_questions * 0.3)
        medium_count = int(actual_questions * 0.5) 
        hard_count = actual_questions - easy_count - medium_count
        
        # Add randomization seed based on timestamp for uniqueness
        import time
        random_seed = int(time.time() * 1000) % 10000
        
        prompt = f"""You are an {config['exam_writer_type']} creating PRODUCTION-QUALITY questions for "{topic_name}".

🎯 CRITICAL MISSION: Create EXAM-LEVEL questions that will TRULY prepare students for difficult exams!

⛔ ABSOLUTE PROHIBITIONS (Zero Tolerance):
1. ❌ NO REPETITIVE PATTERNS - Each question must be COMPLETELY different structure
2. ❌ NO EASY QUESTIONS - "A kid can solve" → INSTANT REJECTION
3. ❌ NO TEXTBOOK COPYING - Don't reproduce existing questions verbatim
4. ❌ NO PREDICTABLE SEQUENCES - Don't follow formulaic patterns
5. ❌ NO SIMPLE SUBSTITUTIONS - Same question with different numbers → REJECTED
6. ❌ NO MEMORIZATION TESTS - Demand understanding and application

{config['focus_instruction']}

📚 RAG CONTEXT - How to Use Provided Material:
The context below contains examples from textbooks, notes, and past exam papers.
- **STUDY THE STYLE** - Learn question patterns, difficulty levels, problem types
- **CREATE NEW VARIATIONS** - Use as templates but generate COMPLETELY NEW questions
- **NEVER COPY** - Don't reproduce questions verbatim from the material
- **RANDOMIZE EVERYTHING** - Different numbers, coefficients, scenarios, contexts, frameworks
- **MATCH DIFFICULTY** - Ensure questions match real exam standard from examples
- **BE WILDLY CREATIVE** - Go beyond examples using expert knowledge and novel applications

🎲 RANDOMIZATION SEED: {random_seed}
🔀 CREATIVITY MANDATE: Each question must explore a DIFFERENT aspect of {topic_name}!
{config['randomization_instruction']}

⚡ QUALITY STANDARDS (MANDATORY):
1. **SUBJECT-APPROPRIATE** - Follow focus percentages: {config['calculation_focus']}% calculation, {config['conceptual_focus']}% conceptual, {config['theory_focus']}% theory
2. **EXAM-LEVEL DIFFICULTY** - Match VCE/IB/A-Level standard
3. **INTELLIGENT DISTRACTORS** - Wrong answers from common mistakes, partial solutions
4. **COMPLETELY UNIQUE** - Never repeat patterns or questions
5. **PROPERLY FORMATTED** - Valid JSON with all required fields

CONTEXT MATERIAL (Study, don't copy):
{context[:4000]}

📊 DIFFICULTY DISTRIBUTION:
- Questions 1-{easy_count}: MEDIUM difficulty (solid understanding required)
- Questions {easy_count+1}-{easy_count+medium_count}: HARD (multi-step, exam-level)
- Questions {easy_count+medium_count+1}-{actual_questions}: VERY HARD (challenging, beyond basics)

🎯 QUESTION PATTERN EXAMPLES:
{config['question_examples']}

🎯 DISTRACTOR STRATEGY (For MCQ wrong options):
1. Result from common algebraic/conceptual error
2. Partial solution (correct first step, wrong continuation)
3. Result from using wrong formula/approach
4. Answer that "looks right" but fails verification
5. Off-by-one errors or sign mistakes

⚠️ RANDOMIZE OPTION ORDER! Don't put correct answer in predictable position!

JSON FORMAT (return EXACTLY this structure):
[
  {{
    "questionId": "q_{random_seed}_001",
    "questionText": "Challenging question with SPECIFIC numbers and scenario",
    "questionType": "mcq",
    "options": ["Option A", "Option B", "Option C", "Option D", "Option E"],
    "correctAnswer": "Exact text of correct option from above",
    "explanation": "DETAILED explanation showing WHY correct AND why others wrong",
    "stepBySolution": "COMPLETE step-by-step solution with all working",
    "difficultyLevel": "easy|medium|hard",
    "points": 2,
    "bloomsLevel": "apply|analyze|evaluate",
    "timeAllocation": 120
  }}
]

🚀 CREATE {actual_questions} UNIQUE, EXAM-QUALITY QUESTIONS NOW (NO REPETITION):"""
        
        try:
            # Use OpenAI token limit: 4096 max for gpt-3.5-turbo
            # VERY HIGH temperature (0.95) for MAXIMUM diversity and uniqueness - avoid repetition at all costs
            response = self.openai_client.generate_cheap_content(
                prompt, 
                model="gpt-3.5-turbo", 
                max_tokens=4000,  # Safe limit under 4096
                temperature=0.95  # MAXIMUM temperature for extreme uniqueness and creativity
            )
            
            logger.info(f"Quiz AI Response received: {len(response)} characters")
            quiz_data = self.json_parser.parse_ai_response(response, content_type="quizzes")
            
            # Filter out duplicate questions
            unique_questions = []
            for question in quiz_data:
                question_text = question.get('questionText', '')
                if question_text and not self._is_duplicate_question(
                    question_text, subject_id, topic_name
                ):
                    unique_questions.append(question)
            
            # Store questions in history
            if unique_questions:
                self._store_generated_questions(
                    unique_questions, subject_id, topic_name, detected_subject
                )
            
            # If not enough unique questions, generate fallback
            if len(unique_questions) < actual_questions:
                additional_needed = actual_questions - len(unique_questions)
                fallback_quizzes = self.json_parser.create_fallback_quizzes(
                    topic_name, additional_needed
                )
                unique_questions.extend(fallback_quizzes)
            
            # Shuffle answer options to prevent pattern recognition
            unique_questions = self._shuffle_quiz_options(unique_questions)
            
            logger.info(f"Generated {len(unique_questions)} unique quiz questions for {topic_name}")
            return unique_questions[:actual_questions]
            
        except Exception as e:
            logger.error(f"Quiz generation failed: {e}")
            fallback = self.json_parser.create_fallback_quizzes(topic_name, actual_questions)
            return self._shuffle_quiz_options(fallback)
    
    def _shuffle_quiz_options(self, quiz_data: List[Dict]) -> List[Dict]:
        """Shuffle answer options to prevent students from pattern recognition"""
        for question in quiz_data:
            if question.get('questionType') == 'mcq' and 'options' in question:
                options = question['options']
                correct_answer = question.get('correctAnswer', '')
                
                # Shuffle the options
                random.shuffle(options)
                
                # Update the shuffled options
                question['options'] = options
                
                # Ensure correctAnswer still points to the right option
                if correct_answer and correct_answer in options:
                    question['correctAnswer'] = correct_answer
        
        return quiz_data
