from app.core.openai_client import OpenAIClient
from app.core.rag_pipeline import RAGPipeline
import json
import random
import re

class QuizGenerator:
    def __init__(self):
        self.openai_client = OpenAIClient()
        from app.utils.robust_json_parser import RobustJSONParser
        self.json_parser = RobustJSONParser()
        from app.utils.robust_json_parser import RobustJSONParser
        self.json_parser = RobustJSONParser()
    
    def _detect_subject_type(self, context, topic_name):
        """Detect if subject is Math, Physics, Chemistry, or Other"""
        combined = f"{context} {topic_name}".lower()
        
        # Math indicators
        math_keywords = ['calculus', 'algebra', 'function', 'derivative', 'integral', 'logarithm', 
                        'exponential', 'trigonometry', 'equation', 'polynomial', 'matrix', 'vector',
                        'probability', 'statistics', 'geometry', 'theorem', 'proof', 'mathematical']
        
        # Physics indicators
        physics_keywords = ['force', 'motion', 'energy', 'velocity', 'acceleration', 'momentum',
                           'electric', 'magnetic', 'wave', 'optics', 'thermodynamics', 'quantum',
                           'mechanics', 'circuit', 'field', 'particle', 'collision']
        
        # Chemistry indicators
        chemistry_keywords = ['molecule', 'atom', 'reaction', 'compound', 'element', 'acid', 'base',
                             'oxidation', 'reduction', 'equilibrium', 'bond', 'organic', 'ion',
                             'electron', 'periodic', 'mole', 'chemical', 'solution']
        
        math_score = sum(1 for kw in math_keywords if kw in combined)
        physics_score = sum(1 for kw in physics_keywords if kw in combined)
        chemistry_score = sum(1 for kw in chemistry_keywords if kw in combined)
        
        if math_score > physics_score and math_score > chemistry_score:
            return 'math'
        elif physics_score > chemistry_score:
            return 'physics'
        elif chemistry_score > 0:
            return 'chemistry'
        else:
            return 'other'
        
    def generate(self, context, subject_type, topic_name="", num_questions=20):
        """
        Generate quiz questions based on curriculum content for specific topic
        """
        # Force all questions to be multiple choice with 5 options
        question_types = ["mcq"]
        
        # Ensure minimum 20 questions per topic
        actual_questions = max(num_questions, 20)
        
        # Difficulty distribution: 30% Easy, 50% Medium, 20% Hard
        easy_count = int(actual_questions * 0.3)
        medium_count = int(actual_questions * 0.5) 
        hard_count = actual_questions - easy_count - medium_count
        
        # Detect subject type to tailor questions
        detected_subject = self._detect_subject_type(context, topic_name)
        
        # Subject-specific configurations
        if detected_subject == 'math':
            exam_writer_type = "ELITE MATHEMATICS exam writer"
            focus_instruction = """
🔢 MATHEMATICS FOCUS - THIS IS CRITICAL:
- 85% NUMERICAL CALCULATION PROBLEMS - Students must solve, calculate, derive
- 10% CONCEPTUAL questions about mathematical reasoning
- 5% THEORY only when absolutely necessary
- EVERY question should involve numbers, equations, or problem-solving
- Students need to PRACTICE MATH, not read definitions!
- Study the exam papers provided - mirror their calculation-heavy style!"""
            
            question_patterns = """
✓ "Calculate: If f(x) = e^(2x), find f'(3). Options: [2e^6, e^6, 6e^6, 2e^3, e^3]"
✓ "Solve: 3^(x+2) = 81, find x. Options: [2, 4, 6, -2, 0]"
✓ "Differentiate: y = ln(5x²), find dy/dx. Options: [2/x, 10/x, 1/x, 2/(5x²), 10x]"
✓ "Integrate: ∫2x dx from 0 to 3. Options: [9, 6, 3, 12, 0]"
✓ "If sin(θ)=0.8 and θ acute, find cos(θ). Options: [0.6, 0.4, 0.8, 0.2, 1]"
✓ "Simplify: log₃(27) + log₃(9). Options: [5, 6, 3, 4, 2]"
✓ "Find x-intercept of y=2^x-4. Options: [2, 4, -2, 0, 1]" """
            
        elif detected_subject == 'physics':
            exam_writer_type = "ELITE PHYSICS exam writer"
            focus_instruction = """
🔬 PHYSICS FOCUS - THIS IS CRITICAL:
- 75% SCENARIO-BASED CALCULATIONS - Real physics problems with numbers
- 20% CONCEPTUAL application questions
- 5% THEORY only for fundamental laws
- EVERY question should involve scenarios, calculations, or applications
- Students need to SOLVE PHYSICS, not memorize definitions!
- Use real-world scenarios from exam papers!"""
            
            question_patterns = """
✓ "A 5kg object falls 20m. Find velocity before impact (g=10m/s²). Options: [20m/s, 10m/s, 40m/s, 200m/s, 5m/s]"
✓ "A 24V battery powers 6Ω resistor. Calculate current. Options: [4A, 144A, 2A, 18A, 6A]"
✓ "Car accelerates 0→25m/s in 5s. Find distance traveled. Options: [62.5m, 125m, 25m, 50m, 100m]"
✓ "Force F=20N acts on 4kg mass. Calculate acceleration. Options: [5m/s², 80m/s², 2.5m/s², 16m/s², 10m/s²]"
✓ "Light travels air→glass (n=1.5) at 30°. Find refraction angle. Options: [19.5°, 30°, 45°, 48.6°, 15°]"
✓ "Spring k=100N/m compressed 0.2m. Calculate stored energy. Options: [2J, 4J, 10J, 20J, 0.4J]"
✓ "Two masses (3kg, 6kg) collide. Find momentum. Options: [calculated values with units]" """
            
        elif detected_subject == 'chemistry':
            exam_writer_type = "ELITE CHEMISTRY exam writer"
            focus_instruction = """
🧪 CHEMISTRY FOCUS - THIS IS CRITICAL:
- 65% CHEMICAL CALCULATIONS - Moles, equations, stoichiometry, quantitative problems
- 25% REACTION EQUATIONS - Balance, predict products, mechanisms
- 10% CONCEPTUAL understanding
- EVERY question should involve equations, calculations, or reactions
- Students need to SOLVE CHEMISTRY, not just read about it!
- Use reaction examples from exam papers!"""
            
            question_patterns = """
✓ "Balance: __C₃H₈ + __O₂ → __CO₂ + __H₂O. Coefficients: Options: [1,5,3,4 / 1,4,3,4 / 2,5,6,8 / etc]"
✓ "Calculate moles in 36g H₂O (H=1, O=16). Options: [2mol, 1mol, 18mol, 0.5mol, 36mol]"
✓ "4mol Na + 2mol Cl₂ → how many grams NaCl? (Na=23, Cl=35.5) Options: [234g, 117g, 468g, 58.5g, 350g]"
✓ "If pH = 3, find [H⁺]. Options: [10⁻³M, 10³M, 3M, 1/3M, 10⁻⁹M]"
✓ "Complete: 2H₂ + O₂ → __. Options: [H₂O, 2H₂O, H₂O₂, 2H₂O₂, H₄O₂]"
✓ "Oxidation state of S in H₂SO₄. Options: [+6, +4, -2, +2, +8]"
✓ "If Kc=9 for A⇌B and [A]=3M, find [B]. Options: [27M, 9M, 3M, 1M, 0.33M]" """
            
        else:  # Other subjects
            exam_writer_type = "ELITE exam writer"
            focus_instruction = """
📚 BALANCED FOCUS:
- 50% APPLICATION and scenario-based questions
- 30% CONCEPTUAL analysis and understanding
- 20% KNOWLEDGE and theory questions
- Balance practical application with conceptual understanding"""
            
            question_patterns = """
✓ Application questions with specific scenarios
✓ Analysis and evaluation questions
✓ Compare and contrast with concrete examples
✓ Problem-solving in context
✓ Critical thinking questions """
        
        prompt = f"""You are an {exam_writer_type} creating EXAM-QUALITY questions for "{topic_name}".

🎯 MISSION: Create questions that will TRULY PREPARE students for difficult exams!

{focus_instruction}

📚 RAG SYSTEM - HOW TO USE BOOK/EXAM EXAMPLES:
The context below contains EXAMPLES from textbooks, notes, and past exam papers.
- **USE AS TEMPLATES** - Study the question patterns, difficulty, and problem types
- **CREATE NEW VARIATIONS** - Change numbers, contexts, scenarios to make NEW questions
- **NEVER COPY DIRECTLY** - Don't reproduce questions from books/exams verbatim
- **RANDOMIZE ALL VALUES** - Use completely different numerical values than examples
- **MATCH DIFFICULTY** - Ensure questions match 11th grade/VCE standard from book examples
- **LEARN QUESTION STYLES** - See how textbooks and exams ask questions, then create similar NEW ones

⚡ EXAMPLE OF CORRECT USAGE:
If exam paper shows: "Solve 2^x = 16"
You create: "Solve 3^(x-1) = 27" [SAME CONCEPT, NEW NUMBERS, HARDER]

If textbook shows: "Ball falls 5m, find velocity"
You create: "Ball falls 12m, find velocity (g=9.8m/s²)" [SAME TYPE, DIFFERENT VALUES]

QUALITY STANDARDS (MANDATORY):
1. SUBJECT-APPROPRIATE - Follow the focus instructions above for {detected_subject.upper()}!
2. EXAM-LEVEL DIFFICULTY - Match real VCE/A-Level/IB difficulty from book examples
3. INTELLIGENT DISTRACTORS - Wrong answers from common mistakes, partial solutions
4. BOOK-INSPIRED, NOT COPIED - Study examples, create NEW variations with DIFFERENT numbers
5. USE YOUR EXPERTISE - Make questions even BETTER than book examples using GPT knowledge!
6. RANDOMIZE EVERYTHING - Different values, contexts, scenarios EVERY TIME
7. 11TH GRADE STANDARD - Match textbook difficulty exactly

⚠️ ZERO TOLERANCE FOR:
- Copying questions from books/exams (even with different numbers)
- Repetitive patterns (same type of question multiple times)
- Basic definition questions
- Obvious wrong answers
- Using same numerical values as book examples

CONTEXT MATERIAL (Study these, then create NEW variations):
{context}

📊 DIFFICULTY DISTRIBUTION:
- Questions 1-{easy_count}: MEDIUM-HARD (require thinking and calculation, inspired by textbook examples)
- Questions {easy_count+1}-{easy_count+medium_count}: HARD (multi-step, match exam paper difficulty)
- Questions {easy_count+medium_count+1}-{actual_questions}: VERY HARD (challenging exam-level, beyond book examples)

🎲 QUESTION PATTERNS (Study book examples, create NEW variations):
{question_patterns}

🎯 DISTRACTOR STRATEGY (For wrong options):
1. Include the result if student makes common algebraic error
2. Include partial solution (correct first step, wrong second step)
3. Include result from using wrong formula
4. Include answer that "looks right" but fails verification
5. Make all 5 options mathematically reasonable at first glance

⚠️ CRITICAL: Randomize option order! Don't put correct answer in predictable positions!

JSON FORMAT (return EXACTLY this):
[
  {{
    "questionId": "q_001",
    "questionText": "CHALLENGING, multi-step question testing {topic_name} (with SPECIFIC numbers)",
    "questionType": "mcq",
    "options": ["Option A (could be correct or smart distractor)", "Option B", "Option C", "Option D", "Option E"],
    "correctAnswer": "The exact text of correct option from above list",
    "explanation": "DETAILED explanation showing WHY this is correct AND why others are wrong",
    "stepBySolution": "COMPLETE step-by-step solution with all mathematical working",
    "difficultyLevel": "easy|medium|hard",
    "points": 2,
    "bloomsLevel": "apply|analyze|evaluate",
    "timeAllocation": 120
  }}
]

🚀 CREATE {actual_questions} EXAM-QUALITY, CHALLENGING, NON-REPETITIVE QUESTIONS NOW:"""
        

        try:
            # FIX: Increase temperature from 0.1 to 0.7 for more diverse, varied questions
            # Low temperature was causing repetitive quiz questions
            # ALSO: Increase max_tokens from 2500 to 4000 to allow more detailed, comprehensive questions
            response = self.openai_client.generate_cheap_content(prompt, model="gpt-3.5-turbo", max_tokens=4000, temperature=0.7)
            print(f"Quiz AI Response: {response[:200]}...")
            quiz_data = self.json_parser.parse_ai_response(response, content_type="quizzes")
            if len(quiz_data) < actual_questions:
                # Use proper quiz fallback instead of flashcard fallback
                additional_needed = actual_questions - len(quiz_data)
                fallback_quizzes = self.json_parser.create_fallback_quizzes(topic_name, additional_needed)
                quiz_data.extend(fallback_quizzes)
            
            # CRITICAL FIX: Shuffle answer options to prevent pattern recognition
            quiz_data = self._shuffle_quiz_options(quiz_data)
            
            return quiz_data[:actual_questions]
        except Exception as e:
            print(f"Quiz generation failed: {e}")
            fallback = self.json_parser.create_fallback_quizzes(topic_name, actual_questions)
            return self._shuffle_quiz_options(fallback)
    
    def _shuffle_quiz_options(self, quiz_data):
        """Shuffle answer options to prevent students from pattern recognition"""
        import random
        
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

                    # ...existing code...
    
    def _sanitize_and_parse_json(self, response_text):
        """Robust JSON sanitization to handle malformed AI responses"""
        import re
        
        # Step 1: Remove control characters and problematic characters
        sanitized = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', response_text)
        
        # Step 2: Find JSON array boundaries
        start_idx = sanitized.find('[')
        end_idx = sanitized.rfind(']')
        
        if start_idx == -1 or end_idx == -1 or end_idx <= start_idx:
            # Try to extract questions manually if no valid JSON array
            return self._extract_questions_manually(response_text)
        
        # Extract just the JSON array
        json_str = sanitized[start_idx:end_idx + 1]
        
        # Step 3: More aggressive JSON fixing
        # Split into lines and check each one
        lines = json_str.split('\n')
        cleaned_lines = []
        bracket_count = 0
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Count brackets to ensure structure
            bracket_count += line.count('{') - line.count('}')
            
            # Check for unterminated strings (odd number of unescaped quotes)
            escaped_line = line
            # Remove escaped quotes temporarily
            escaped_line = re.sub(r'\\"', '', escaped_line)
            quote_count = escaped_line.count('"')
            
            # If odd number of quotes, try to fix or skip
            if quote_count % 2 != 0:
                # Try to close the string
                if line.endswith('"') or '":' in line or '","' in line:
                    cleaned_lines.append(line)
                else:
                    # Skip problematic lines
                    continue
            else:
                cleaned_lines.append(line)
        
        json_str = '\n'.join(cleaned_lines)
        
        # Step 4: Fix common JSON syntax issues
        json_str = re.sub(r',\s*([}\]])', r'\1', json_str)  # Remove trailing commas
        json_str = re.sub(r'([}\]])(\s*[{"[])', r'\1,\2', json_str)  # Add missing commas
        json_str = re.sub(r'""([^":])', r'"\1', json_str)  # Fix double quotes at start
        
        # Step 5: Try to parse
        try:
            return json.loads(json_str)
        except Exception:
            # Last resort: manual extraction
            return self._extract_questions_manually(response_text)
        
        # Step 5: Try to parse
        try:
            return json.loads(json_str)
        except:
            # Last resort: try to extract questions manually
            return self._extract_questions_manually(response_text)
    
    def _extract_questions_manually(self, response_text):
        """Extract questions manually when JSON parsing completely fails"""
        import re
        
        questions = []
        
        # Try to find question patterns
        question_patterns = [
            r'"questionText":\s*"([^"]+)"',
            r'"question":\s*"([^"]+)"',
            r'"questionId":\s*"[^"]*",\s*"questionText":\s*"([^"]+)"'
        ]
        
        for pattern in question_patterns:
            matches = re.findall(pattern, response_text)
            if matches:
                for i, match in enumerate(matches[:25]):  # Max 25 questions
                    questions.append({
                        'questionText': match,
                        'questionType': 'mcq',
                        'options': ['Option A', 'Option B', 'Option C', 'Option D', 'Option E'],
                        'correctAnswer': 'Option A',
                        'explanation': f'Explanation for question {i+1}',
                        'difficultyLevel': 'medium',
                        'points': 2
                    })
                break
        
        return questions if questions else []
    
    def _get_fallback_questions(self, topic_name, num_questions):
        """Generate fallback questions when AI generation fails"""
        fallback_questions = []
        
        # Ensure minimum 20 questions
        actual_questions = max(num_questions, 20)
        
        # Generate meaningful fallback questions based on topic
        question_templates = [
            {
                'questionText': f"What is the definition of {topic_name}?",
                'questionType': 'short_answer',
                'options': None,
                'correctAnswer': f"{topic_name} is a fundamental mathematical concept that involves systematic study and application.",
                'explanation': f"Understanding the basic definition of {topic_name} is essential for further learning.",
                'stepBySolution': f"1) Identify the core concept  2) Understand its applications  3) Learn related principles",
                'difficultyLevel': 'easy',
                'points': 2,
                'bloomsLevel': 'remember'
            },
            {
                'questionText': f"Which of the following best describes {topic_name}?",
                'questionType': 'mcq',
                'options': [
                    f"A fundamental concept in {topic_name}",
                    "An unrelated mathematical topic",
                    "A basic arithmetic operation", 
                    "A geometric principle only",
                    "A statistical method exclusively"
                ],
                'correctAnswer': f"A fundamental concept in {topic_name}",
                'explanation': f"{topic_name} is indeed a core mathematical concept requiring systematic understanding.",
                'stepBySolution': f"1) Analyze each option  2) Identify key characteristics  3) Select most accurate description",
                'difficultyLevel': 'easy',
                'points': 1,
                'bloomsLevel': 'understand'
            },
            {
                'questionText': f"What are the key applications of {topic_name}?",
                'questionType': 'short_answer',
                'options': None,
                'correctAnswer': f"{topic_name} has applications in engineering, science, finance, and technology.",
                'explanation': f"Mathematical concepts like {topic_name} have wide-ranging practical applications.",
                'stepBySolution': f"1) Consider real-world contexts  2) Identify relevant fields  3) Explain specific uses",
                'difficultyLevel': 'medium',
                'points': 3,
                'bloomsLevel': 'apply'
            },
            {
                'questionText': f"True or False: {topic_name} requires understanding of prerequisite mathematical concepts.",
                'questionType': 'true_false',
                'options': ['True', 'False'],
                'correctAnswer': 'True',
                'explanation': f"Like most mathematical topics, {topic_name} builds upon previously learned concepts.",
                'stepBySolution': f"1) Consider mathematical progression  2) Identify prerequisites  3) Evaluate dependency",
                'difficultyLevel': 'easy',
                'points': 1,
                'bloomsLevel': 'understand'
            },
            {
                'questionText': f"Which approach is most effective for mastering {topic_name}?",
                'questionType': 'mcq',
                'options': [
                    "Practice problems and conceptual understanding",
                    "Memorization without understanding",
                    "Avoiding difficult examples",
                    "Learning in isolation",
                    "Skipping fundamental principles"
                ],
                'correctAnswer': "Practice problems and conceptual understanding",
                'explanation': f"Effective learning combines theoretical understanding with practical application.",
                'stepBySolution': f"1) Evaluate learning strategies  2) Consider effectiveness  3) Choose comprehensive approach",
                'difficultyLevel': 'medium',
                'points': 3,
                'bloomsLevel': 'analyze'
            },
            {
                'questionText': f"Analyze the importance of {topic_name} in mathematical education.",
                'questionType': 'short_answer',
                'options': None,
                'correctAnswer': f"{topic_name} provides foundational knowledge essential for advanced mathematical study and problem-solving skills.",
                'explanation': f"This question tests deeper understanding of {topic_name}'s role in mathematics education.",
                'stepBySolution': f"1) Examine educational context  2) Assess foundational value  3) Evaluate long-term impact",
                'difficultyLevel': 'hard',
                'points': 4,
                'bloomsLevel': 'analyze'
            }
        ]
        
        # Use templates to create the requested number of questions
        for i in range(min(actual_questions, len(question_templates))):
            template = question_templates[i]
            fallback_questions.append({
                'questionText': template['questionText'],
                'questionType': template['questionType'],
                'options': template['options'],
                'correctAnswer': template['correctAnswer'],
                'explanation': template['explanation'],
                'stepBySolution': template['stepBySolution'],
                'difficultyLevel': template['difficultyLevel'],
                'points': template['points'],
                'bloomsLevel': template['bloomsLevel'],
                'timeAllocation': 90
            })
        
        # If more questions needed, create variations
        while len(fallback_questions) < actual_questions:
            base_question = fallback_questions[len(fallback_questions) % len(question_templates)]
            variation_num = (len(fallback_questions) // len(question_templates)) + 1
            
            # Create meaningful variations
            if base_question['questionType'] == 'mcq':
                options = [
                    f"Advanced concept {variation_num} in {topic_name}",
                    f"Basic principle {variation_num}",
                    f"Unrelated topic {variation_num}",
                    f"Alternative method {variation_num}",
                    f"Incorrect approach {variation_num}"
                ]
                correct = options[0]
            elif base_question['questionType'] == 'true_false':
                options = ['True', 'False']
                correct = 'True'
            else:
                options = None
                correct = f"Advanced understanding of {topic_name} concept {variation_num}"
            
            variation = {
                'questionText': f"Question {len(fallback_questions) + 1}: Advanced concept - {base_question['questionText']}",
                'questionType': base_question['questionType'],
                'options': options,
                'correctAnswer': correct,
                'explanation': f"Advanced explanation for {topic_name} concept {variation_num}",
                'stepBySolution': base_question['stepBySolution'],
                'difficultyLevel': base_question['difficultyLevel'],
                'points': base_question['points'],
                'bloomsLevel': base_question['bloomsLevel'],
                'timeAllocation': 90
            }
            fallback_questions.append(variation)
            
        return fallback_questions[:actual_questions]
    
    def generate_comprehensive_quiz(self, contexts, subject_type, num_questions=75):
        """
        Generate comprehensive quiz covering entire subject
        """
        prompt = f"""
        Role: Expert educational content creator
        Task: Generate {num_questions} comprehensive quiz questions covering all topics
        Context: {' '.join(contexts)}
        
        Requirements:
        - Cover all major topics proportionally
        - Total points: 200-600 points
        - Weighted distribution across topics
        - Same format as topic-wise quizzes
        - Ensure curriculum compliance
        
        Output: JSON array of questions
        """
        
        try:
            response = self.openai_client.generate_content(prompt, max_tokens=3072)
            return json.loads(response)
        except Exception as e:
            print(f"Error generating comprehensive quiz: {e}")
            return []