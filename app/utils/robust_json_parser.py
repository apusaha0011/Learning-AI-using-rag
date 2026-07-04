import json
import re
import logging
from typing import List, Dict, Any, Optional

class RobustJSONParser:
    def static_test_sample(self):
        """Return static valid flashcard, quiz, and note for instant schema testing."""
        return {
            'flashcards': [{
                'cardId': 'test_001',
                'front': 'What is a function?',
                'back': 'A function is a relation between inputs and outputs.',
                'difficulty': 'easy',
                'topic': 'Functions'
            }],
            'quizzes': [{
                'questionId': 'q_001',
                'questionText': 'What is the derivative of x^2?',
                'questionType': 'mcq',
                'options': ['2x', 'x', 'x^2', '1', '0'],
                'correctAnswer': '2x',
                'difficultyLevel': 'easy',
                'points': 1
            }],
            'notes': [{
                'noteTitle': 'Functions Overview',
                'content': 'A function relates each input to exactly one output.',
                'noteType': 'topic_wise',
                'wordCount': 20,
                'readingTime': 1
            }]
        }
    def test_mode_sample(self, flashcards=None, quizzes=None, notes=None):
        """Return only one flashcard, one quiz, and one note for testing."""
        sample = {}
        if flashcards and isinstance(flashcards, list) and len(flashcards) > 0:
            sample['flashcards'] = [flashcards[0]]
        if quizzes and isinstance(quizzes, list) and len(quizzes) > 0:
            sample['quizzes'] = [quizzes[0]]
        if notes and isinstance(notes, list) and len(notes) > 0:
            sample['notes'] = [notes[0]]
        elif notes and isinstance(notes, dict):
            sample['notes'] = [notes]
        return sample
    """Simple and effective JSON parser that just works"""
    def __init__(self, use_static_test_sample=False):
        self.logger = logging.getLogger(__name__)
        self.use_static_test_sample = use_static_test_sample

    def parse_ai_response(self, response_text: str, content_type: str = "auto") -> Any:
        """Parse AI response, validate schema, and auto-fix missing fields. Use static sample if flag is set."""
        if self.use_static_test_sample:
            sample = self.static_test_sample()
            if content_type == "flashcards":
                return sample['flashcards']
            if content_type == "quizzes":
                return sample['quizzes']
            if content_type == "notes":
                return sample['notes'][0]
            return sample
        # ...existing code...
        try:
            parsed = json.loads(response_text)
        except:
            try:
                fixed = self.simple_fix(response_text)
                parsed = json.loads(fixed)
            except:
                parsed = None
        
        # If all fails, return appropriate fallback
        if parsed is None:
            if content_type == "notes":
                return {}
            else:
                return []
        
        # Validate and auto-fix flashcards
        if content_type == "flashcards" and isinstance(parsed, list):
            valid = []
            for obj in parsed:
                # Accept if has question+answer or front+back
                if ("question" in obj and "answer" in obj) or ("front" in obj and "back" in obj):
                    valid.append(obj)
                # Try to auto-fix if possible
                elif "front" in obj and "answer" in obj:
                    obj["back"] = obj["answer"]
                    valid.append(obj)
                elif "question" in obj and "back" in obj:
                    obj["front"] = obj["question"]
                    valid.append(obj)
            return valid
        
        # Validate and auto-fix notes
        if content_type == "notes" and isinstance(parsed, dict):
            # Accept if has title and content
            if ("title" in parsed or "noteTitle" in parsed) and ("content" in parsed or "noteContent" in parsed):
                return parsed
            # Try to auto-fix
            if "noteTitle" not in parsed and "title" in parsed:
                parsed["noteTitle"] = parsed["title"]
            if "content" not in parsed and "noteContent" in parsed:
                parsed["content"] = parsed["noteContent"]
            # If still missing, add placeholders
            if "noteTitle" not in parsed:
                parsed["noteTitle"] = "Generated Notes"
            if "content" not in parsed:
                parsed["content"] = "Content unavailable"
            return parsed
        
        return parsed

    def simple_fix(self, text: str) -> str:
        """Simple JSON fixes without complex logic"""
        # Find JSON boundaries
        start = text.find('[') if text.find('[') != -1 else text.find('{')
        if start == -1:
            return text
        
        end = text.rfind(']') if text.rfind(']') != -1 else text.rfind('}')
        if end == -1:
            return text
        
        text = text[start:end+1]
        
        # Remove control characters
        text = re.sub(r'[\x00-\x1f\x7f-\x9f]', ' ', text)
        
        # Fix unterminated strings by truncating at the problem
        lines = text.split('\n')
        good_lines = []
        
        for line in lines:
            # Count quotes
            quote_count = line.count('"') - line.count('\\"')
            if quote_count % 2 == 0:  # Even quotes are good
                good_lines.append(line)
            else:
                # Skip problematic lines or try to fix
                if '": "' in line:
                    # Try to close the string
                    if not line.strip().endswith('"'):
                        line = line + '"'
                    good_lines.append(line)
        

    def salvage_truncated_json(self, text: str, content_type: str) -> Any:
        """Try to salvage useful data from truncated JSON"""
        # Look for complete objects even if the overall JSON is broken
        if content_type == "flashcards":
            # Look for complete flashcard objects
            pattern = r'\{\s*"cardId":\s*"[^"]*"[^}]*"back":\s*"[^"]*"[^}]*\}'
            matches = re.findall(pattern, text, re.DOTALL)
            flashcards = []
            for match in matches:
                try:
                    obj = json.loads(match)
                    if 'front' in obj and 'back' in obj:
                        flashcards.append(obj)
                except:
                    continue
            return flashcards
        
        elif content_type == "quizzes":
            # Look for complete quiz question objects
            pattern = r'\{\s*"questionId":\s*"[^"]*"[^}]*"questionText":\s*"[^"]*"[^}]*\}'
            matches = re.findall(pattern, text, re.DOTALL)
            questions = []
            for match in matches:
                try:
                    obj = json.loads(match)
                    if 'questionText' in obj:
                        questions.append(obj)
                except:
                    continue
            return questions
        
        elif content_type == "notes":
            # Look for note title and content
            title_match = re.search(r'"noteTitle":\s*"([^"]*)"', text)
            content_match = re.search(r'"content":\s*"([^"]*)"', text)
            if title_match or content_match:
                return {
                    "noteTitle": title_match.group(1) if title_match else "Generated Notes",
                    "content": content_match.group(1) if content_match else "Content unavailable",
                    "noteType": "topic_wise",
                    "wordCount": 100,
                    "readingTime": 2
                }
        
        return None

    def extract_from_code_blocks(self, text: str) -> Optional[str]:
        patterns = [
            r'```json\s*\n(.*?)```',
            r'```\s*\n(\[.*?\])\s*```',
            r'```\s*\n(\{.*?\})\s*```'
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.DOTALL)
            if match:
                return match.group(1).strip()
        return None

    def fix_common_json_issues(self, text: str) -> str:
        """Fix common JSON formatting issues including unterminated strings"""
        # Find JSON boundaries
        start_match = re.search(r'[\[\{]', text)
        if start_match:
            text = text[start_match.start():]
        end_match = None
        for match in re.finditer(r'[\]\}]', text):
            end_match = match
        if end_match:
            text = text[:end_match.end()]
        
        # Fix control characters that break JSON
        text = re.sub(r'[\x00-\x1f\x7f-\x9f]', ' ', text)
        
        # Fix unterminated strings more aggressively
        # Split by lines and track quote state
        lines = text.split('\n')
        fixed_lines = []
        
        for i, line in enumerate(lines):
            # Count unescaped quotes
            quote_count = 0
            escaped = False
            for char in line:
                if char == '\\' and not escaped:
                    escaped = True
                elif char == '"' and not escaped:
                    quote_count += 1
                    escaped = False
                else:
                    escaped = False
            
            # If odd number of quotes, we have an unterminated string
            if quote_count % 2 == 1:
                # Different strategies based on line content
                if '": "' in line and not line.strip().endswith('"'):
                    # This is likely a value field, close the string
                    if line.strip().endswith(','):
                        line = line.rstrip(',') + '",'
                    elif line.strip().endswith('}') or line.strip().endswith(']'):
                        # Insert quote before closing bracket
                        line = re.sub(r'([^"])([}\]])\s*$', r'\1"\2', line)
                    else:
                        line += '"'
                elif line.strip().endswith('...'):
                    # Truncated content, remove the ... and close properly
                    line = line.replace('...', '') + '"'
                else:
                    # Just add closing quote
                    line += '"'
            
            fixed_lines.append(line)
        
        result = '\n'.join(fixed_lines)
        
        # Remove trailing commas before closing brackets
        result = re.sub(r',\s*([}\]])', r'\1', result)
        
        # Fix common JSON syntax issues
        result = re.sub(r'"\s*:\s*"([^"]*)"([^",}\]]*)"', r'": "\1\2"', result)
        
        return result

    def extract_json_objects(self, text: str) -> List[Dict[str, Any]]:
        """Extract individual JSON objects from malformed response"""
        objects = []
        
        # Strategy 1: Try to extract complete objects with proper nesting
        brace_count = 0
        current_object = ""
        start_index = -1
        
        for i, char in enumerate(text):
            if char == '{':
                if brace_count == 0:
                    start_index = i
                brace_count += 1
                current_object += char
            elif char == '}':
                brace_count -= 1
                current_object += char
                if brace_count == 0 and current_object:
                    try:
                        obj = json.loads(current_object)
                        if self.is_valid_flashcard(obj) or self.is_valid_quiz_question(obj) or self.is_valid_note(obj):
                            objects.append(obj)
                    except json.JSONDecodeError:
                        pass
                    current_object = ""
            elif brace_count > 0:
                current_object += char
        
        # Strategy 2: If no objects found, try regex pattern matching
        if not objects:
            # Look for flashcard patterns
            flashcard_pattern = r'\{\s*"(?:cardId|front|question)"[^}]*"(?:back|answer)"[^}]*\}'
            matches = re.findall(flashcard_pattern, text, re.DOTALL)
            for match in matches:
                try:
                    obj = json.loads(match)
                    objects.append(obj)
                except json.JSONDecodeError:
                    pass
            
            # Look for quiz question patterns
            quiz_pattern = r'\{\s*"(?:questionId|questionText|question)"[^}]*"(?:correctAnswer|answer)"[^}]*\}'
            matches = re.findall(quiz_pattern, text, re.DOTALL)
            for match in matches:
                try:
                    obj = json.loads(match)
                    objects.append(obj)
                except json.JSONDecodeError:
                    pass
        
        return objects if objects else self.create_fallback_content()

    def is_valid_flashcard(self, obj: Dict) -> bool:
        """Check if object looks like a valid flashcard"""
        # Handle multiple possible formats
        has_front_back = ('front' in obj and 'back' in obj)
        has_question_answer = ('question' in obj and 'answer' in obj)
        has_cardfront_cardback = ('cardFront' in obj and 'cardBack' in obj)
        return has_front_back or has_question_answer or has_cardfront_cardback

    def is_valid_quiz_question(self, obj: Dict) -> bool:
        """Check if object looks like a valid quiz question"""
        # Handle multiple possible formats
        has_question_basic = ('question' in obj or 'questionText' in obj)
        has_answer = ('correctAnswer' in obj or 'answer' in obj or 'correct' in obj)
        return has_question_basic and has_answer

    def is_valid_note(self, obj: Dict) -> bool:
        """Check if object looks like a valid note"""
        has_content = ('content' in obj or 'noteContent' in obj or 'text' in obj)
        has_title = ('title' in obj or 'noteTitle' in obj)
        return has_content or has_title

    def create_fallback_content(self) -> List[Dict[str, Any]]:
        """Create high-quality fallback content for any subject"""
        return [
            {
                "cardId": "fallback_001",
                "front": "What is a key concept in this subject area?",
                "back": "A fundamental principle that forms the foundation for understanding the subject.",
                "explanation": "This represents core knowledge that students should master.",
                "difficulty": "medium",
                "topic": "Core Concepts"
            }
        ]

    def pad_flashcards(self, existing_cards: List[Dict], topic: str, target_count: int) -> List[Dict]:
        """Pad flashcards to reach target count - IMPROVED to avoid repetition"""
        # FIX: Instead of generic padding, use varied fallback flashcards
        # that are subject-aware and don't repeat
        needed = target_count - len(existing_cards)
        if needed > 0:
            # Use the intelligent fallback system that varies content
            additional_cards = self.create_fallback_flashcards(topic, needed)
            # Renumber card IDs to continue from existing cards
            for idx, card in enumerate(additional_cards):
                card['cardId'] = f"supp_{len(existing_cards) + idx + 1:03d}"
            existing_cards.extend(additional_cards)
        return existing_cards[:target_count]

    def create_fallback_flashcards(self, topic: str, count: int) -> List[Dict]:
        """Create intelligent fallback flashcards for any subject - detects mathematical/scientific content"""
        # Check if this topic contains mathematical, scientific, or formula-based content
        has_formulas = self._has_mathematical_or_scientific_content(topic)
        
        if has_formulas:
            return self._create_formula_based_flashcards(topic, count)
        else:
            return self._create_general_flashcards(topic, count)
    
    def _has_mathematical_or_scientific_content(self, topic: str) -> bool:
        """Detect if topic involves formulas, equations, or mathematical symbols (any subject)"""
        topic_lower = topic.lower()
        
        # Mathematical subjects
        math_indicators = [
            'calculus', 'algebra', 'geometry', 'trigonometry', 'statistics',
            'probability', 'derivative', 'integral', 'function', 'equation',
            'matrix', 'vector', 'polynomial', 'mathematical', 'math'
        ]
        
        # Physics subjects and concepts
        physics_indicators = [
            'physics', 'mechanics', 'thermodynamics', 'electromagnetism', 'quantum',
            'relativity', 'optics', 'waves', 'force', 'energy', 'momentum',
            'velocity', 'acceleration', 'frequency', 'wavelength', 'voltage',
            'current', 'resistance', 'capacitance', 'magnetic', 'electric'
        ]
        
        # Chemistry subjects and concepts
        chemistry_indicators = [
            'chemistry', 'chemical', 'molecule', 'atom', 'reaction', 'equilibrium',
            'stoichiometry', 'molarity', 'ph', 'acid', 'base', 'oxidation',
            'reduction', 'bond', 'orbital', 'periodic', 'element', 'compound'
        ]
        
        # Engineering and technical subjects
        engineering_indicators = [
            'engineering', 'circuit', 'signal', 'control', 'system', 'design',
            'structural', 'mechanical', 'electrical', 'civil', 'chemical engineering'
        ]
        
        # Economics and quantitative subjects
        quantitative_indicators = [
            'economics', 'finance', 'accounting', 'business analytics', 'data science',
            'econometrics', 'regression', 'correlation', 'variance', 'standard deviation'
        ]
        
        all_indicators = (math_indicators + physics_indicators + chemistry_indicators + 
                         engineering_indicators + quantitative_indicators)
        
        return any(indicator in topic_lower for indicator in all_indicators)
    
    def _create_formula_based_flashcards(self, topic: str, count: int) -> List[Dict]:
        """Create flashcards with formulas and equations for scientific/mathematical subjects"""
        topic_lower = topic.lower()
        
        # Physics-focused templates
        if any(word in topic_lower for word in ['physics', 'mechanics', 'force', 'energy', 'wave']):
            templates = [
                {
                    "front": "What is Newton's Second Law?",
                    "back": "F = ma (Force equals mass times acceleration)",
                    "explanation": "This fundamental law relates force, mass, and acceleration in classical mechanics",
                    "keywords": ["physics", "force", "Newton", "mechanics"]
                },
                {
                    "front": "What is the equation for kinetic energy?",
                    "back": "KE = ½mv² (Kinetic Energy equals half mass times velocity squared)",
                    "explanation": "Energy of motion depends on mass and velocity",
                    "keywords": ["physics", "energy", "kinetic", "motion"]
                },
                {
                    "front": "What is Ohm's Law?",
                    "back": "V = IR (Voltage equals current times resistance)",
                    "explanation": "Fundamental relationship in electrical circuits",
                    "keywords": ["physics", "electricity", "voltage", "current"]
                }
            ]
        
        # Chemistry-focused templates
        elif any(word in topic_lower for word in ['chemistry', 'chemical', 'molecule', 'reaction']):
            templates = [
                {
                    "front": "What is the ideal gas law?",
                    "back": "PV = nRT (Pressure × Volume = moles × Gas constant × Temperature)",
                    "explanation": "Relates pressure, volume, temperature, and amount of gas",
                    "keywords": ["chemistry", "gas", "pressure", "temperature"]
                },
                {
                    "front": "How do you calculate molarity?",
                    "back": "M = n/V (Molarity = moles of solute / liters of solution)",
                    "explanation": "Concentration measurement in chemistry",
                    "keywords": ["chemistry", "molarity", "concentration", "solution"]
                },
                {
                    "front": "What is the pH formula?",
                    "back": "pH = -log[H⁺] (negative logarithm of hydrogen ion concentration)",
                    "explanation": "Measures acidity or alkalinity of solutions",
                    "keywords": ["chemistry", "pH", "acid", "base"]
                }
            ]
        
        # Mathematics-focused templates
        elif any(word in topic_lower for word in ['math', 'calculus', 'algebra', 'equation']):
            templates = [
                {
                    "front": "What is the derivative of x²?",
                    "back": "2x (using the power rule)",
                    "explanation": "Power rule: d/dx(xⁿ) = nxⁿ⁻¹",
                    "keywords": ["mathematics", "calculus", "derivative", "power rule"]
                },
                {
                    "front": "What is the quadratic formula?",
                    "back": "x = (-b ± √(b²-4ac))/(2a)",
                    "explanation": "Solves equations of the form ax² + bx + c = 0",
                    "keywords": ["mathematics", "algebra", "quadratic", "formula"]
                },
                {
                    "front": "What is the Pythagorean theorem?",
                    "back": "a² + b² = c² (for right triangles)",
                    "explanation": "Relates the sides of a right triangle",
                    "keywords": ["mathematics", "geometry", "triangle", "theorem"]
                }
            ]
        
        # Economics/Business with formulas
        elif any(word in topic_lower for word in ['economics', 'finance', 'business']):
            templates = [
                {
                    "front": "What is the compound interest formula?",
                    "back": "A = P(1 + r/n)^(nt)",
                    "explanation": "Calculates future value with compound interest",
                    "keywords": ["finance", "interest", "compound", "investment"]
                },
                {
                    "front": "What is the price elasticity of demand formula?",
                    "back": "PED = (% change in quantity demanded)/(% change in price)",
                    "explanation": "Measures responsiveness of demand to price changes",
                    "keywords": ["economics", "elasticity", "demand", "price"]
                }
            ]
        
        # General scientific templates for other subjects
        else:
            templates = [
                {
                    "front": f"What is a fundamental principle in {topic}?",
                    "back": f"A core scientific law or equation that governs {topic} phenomena",
                    "explanation": f"Understanding basic principles is essential for mastering {topic}",
                    "keywords": [topic.lower(), "principle", "scientific", "fundamental"]
                },
                {
                    "front": f"How do you solve problems in {topic}?",
                    "back": f"Apply relevant formulas and principles systematically to analyze {topic} scenarios",
                    "explanation": f"Problem-solving in {topic} requires understanding of underlying scientific concepts",
                    "keywords": [topic.lower(), "problem solving", "analysis", "application"]
                }
            ]
        
        # Generate flashcards using templates
        cards = []
        for i in range(count):
            template = templates[i % len(templates)]
            cards.append({
                "cardId": f"formula_{i+1:03d}",
                "front": template["front"],
                "back": template["back"],
                "explanation": template["explanation"],
                "stepBySolution": f"Apply scientific reasoning: {template['explanation']}",
                "difficulty": "medium",
                "keywords": template["keywords"],
                "examples": [f"Example application in {topic}"],
                "relatedConcepts": [topic, "scientific principles"]
            })
        
        return cards
    
    def _create_general_flashcards(self, topic: str, count: int) -> List[Dict]:
        """Create general flashcards for non-formula subjects"""
    def _create_general_flashcards(self, topic: str, count: int) -> List[Dict]:
        """Create general flashcards for non-formula subjects"""
        return [
            {
                "cardId": f"general_{i+1:03d}",
                "front": f"What is a key concept in {topic}?",
                "back": f"An important principle or idea fundamental to understanding {topic}",
                "explanation": f"This concept is essential for mastering {topic} and building further knowledge.",
                "stepBySolution": f"1) Review the definition 2) Understand the context 3) Practice with examples",
                "difficulty": "medium",
                "keywords": [topic.lower(), "concept", "fundamental"],
                "examples": [f"Example application in {topic}"],
                "relatedConcepts": [f"Related {topic} topics"]
            }
            for i in range(count)
        ]

    def create_fallback_quizzes(self, topic: str, count: int) -> List[Dict]:
        """Create intelligent fallback quizzes for any subject - detects mathematical/scientific content"""
        # Check if this topic contains mathematical, scientific, or formula-based content
        has_formulas = self._has_mathematical_or_scientific_content(topic)
        
        if has_formulas:
            return self._create_formula_based_quizzes(topic, count)
        else:
            return self._create_general_quizzes(topic, count)
    
    def _create_formula_based_quizzes(self, topic: str, count: int) -> List[Dict]:
        """Create quizzes with formulas and calculations for scientific/mathematical subjects"""
        topic_lower = topic.lower()
        
        # Physics-focused quiz templates
        if any(word in topic_lower for word in ['physics', 'mechanics', 'force', 'energy', 'wave']):
            templates = [
                {
                    "questionText": "A 5 kg object accelerates at 2 m/s². What is the net force?",
                    "options": ["10 N", "5 N", "2 N", "7 N", "3 N"],
                    "correctAnswer": "10 N",
                    "explanation": "Using F = ma: F = 5 kg × 2 m/s² = 10 N"
                },
                {
                    "questionText": "What happens to kinetic energy when velocity doubles?",
                    "options": ["Increases by factor of 4", "Doubles", "Stays same", "Triples", "Halves"],
                    "correctAnswer": "Increases by factor of 4",
                    "explanation": "KE = ½mv². When v doubles, KE increases by 2² = 4"
                },
                {
                    "questionText": "In a circuit with V = 12V and R = 4Ω, what is the current?",
                    "options": ["3 A", "4 A", "12 A", "48 A", "16 A"],
                    "correctAnswer": "3 A",
                    "explanation": "Using Ohm's law: I = V/R = 12V/4Ω = 3A"
                }
            ]
        
        # Chemistry-focused quiz templates
        elif any(word in topic_lower for word in ['chemistry', 'chemical', 'molecule', 'reaction']):
            templates = [
                {
                    "questionText": "What is the molarity of a solution with 2 moles in 500 mL?",
                    "options": ["4 M", "2 M", "1 M", "0.5 M", "0.25 M"],
                    "correctAnswer": "4 M",
                    "explanation": "M = n/V = 2 moles / 0.5 L = 4 M"
                },
                {
                    "questionText": "A solution has [H⁺] = 1×10⁻³ M. What is the pH?",
                    "options": ["3", "10", "-3", "7", "1"],
                    "correctAnswer": "3",
                    "explanation": "pH = -log[H⁺] = -log(1×10⁻³) = 3"
                },
                {
                    "questionText": "At constant temperature, if pressure doubles, volume:",
                    "options": ["Halves", "Doubles", "Quadruples", "Stays same", "Triples"],
                    "correctAnswer": "Halves",
                    "explanation": "Boyle's law: PV = constant, so P and V are inversely related"
                }
            ]
        
        # Mathematics-focused quiz templates
        elif any(word in topic_lower for word in ['math', 'calculus', 'algebra', 'equation']):
            templates = [
                {
                    "questionText": "What is the derivative of 3x² + 2x?",
                    "options": ["6x + 2", "3x + 2", "6x", "3x² + 2", "6x² + 2x"],
                    "correctAnswer": "6x + 2",
                    "explanation": "d/dx(3x²) = 6x and d/dx(2x) = 2, so derivative is 6x + 2"
                },
                {
                    "questionText": "Solve: x² - 5x + 6 = 0",
                    "options": ["x = 2, 3", "x = 1, 6", "x = -2, -3", "x = 5, 1", "x = 0, 5"],
                    "correctAnswer": "x = 2, 3",
                    "explanation": "Factor: (x-2)(x-3) = 0, so x = 2 or x = 3"
                },
                {
                    "questionText": "In a right triangle with legs 3 and 4, what is the hypotenuse?",
                    "options": ["5", "7", "12", "25", "√7"],
                    "correctAnswer": "5",
                    "explanation": "Using a² + b² = c²: 3² + 4² = 9 + 16 = 25, so c = 5"
                }
            ]
        
        # General scientific templates
        else:
            templates = [
                {
                    "questionText": f"Which formula is most commonly used in {topic}?",
                    "options": [f"The fundamental {topic} equation", "A basic arithmetic formula", "An unrelated formula", "No formulas are used", "Only theoretical concepts"],
                    "correctAnswer": f"The fundamental {topic} equation",
                    "explanation": f"Most scientific subjects rely on mathematical relationships and formulas"
                },
                {
                    "questionText": f"When solving {topic} problems, what is the first step?",
                    "options": ["Identify known variables and required formula", "Guess the answer", "Skip the problem", "Use trial and error", "Memorize solutions"],
                    "correctAnswer": "Identify known variables and required formula",
                    "explanation": "Systematic problem-solving starts with understanding what is given and what formula applies"
                }
            ]
        
        # Generate quizzes using templates
        quizzes = []
        for i in range(count):
            template = templates[i % len(templates)]
            quizzes.append({
                "questionId": f"formula_q_{i+1:03d}",
                "questionText": template["questionText"],
                "questionType": "mcq",
                "options": template["options"],
                "correctAnswer": template["correctAnswer"],
                "explanation": template["explanation"],
                "stepBySolution": f"Step-by-step: {template['explanation']}",
                "difficultyLevel": "medium",
                "points": 2,
                "bloomsLevel": "apply",
                "timeAllocation": 120
            })
        
        return quizzes
    
    def _create_general_quizzes(self, topic: str, count: int) -> List[Dict]:
        """Create general quizzes for non-formula subjects"""
        return [
            {
                "questionId": f"general_q_{i+1:03d}",
                "questionText": f"Which of the following best describes a fundamental concept in {topic}?",
                "questionType": "mcq",
                "options": [
                    f"A core principle essential to {topic}",
                    "A minor detail with limited importance",
                    "An outdated theory no longer relevant", 
                    "A concept from a different subject area",
                    "An optional topic for advanced study"
                ],
                "correctAnswer": f"A core principle essential to {topic}",
                "explanation": f"Understanding fundamental concepts is crucial for success in {topic}.",
                "stepBySolution": f"1) Identify key characteristics 2) Eliminate obviously incorrect options 3) Select the most comprehensive answer",
                "difficultyLevel": "medium",
                "points": 2,
                "bloomsLevel": "understand",
                "timeAllocation": 90
            }
            for i in range(count)
        ]

    def create_fallback_notes(self, topic: str) -> Dict:
        """Create intelligent fallback notes for any subject - detects mathematical/scientific content"""
        # Check if this topic contains mathematical, scientific, or formula-based content
        has_formulas = self._has_mathematical_or_scientific_content(topic)
        
        if has_formulas:
            return self._create_formula_based_notes(topic)
        else:
            return self._create_general_notes(topic)
    
    def _create_formula_based_notes(self, topic: str) -> Dict:
        """Create notes with formulas and equations for scientific/mathematical subjects"""
        topic_lower = topic.lower()
        
        # Determine subject-specific content
        if any(word in topic_lower for word in ['physics', 'mechanics', 'force', 'energy']):
            formula_section = """## Key Physics Formulas

### Mechanics
- **Newton's Second Law**: F = ma
- **Kinetic Energy**: KE = ½mv²
- **Potential Energy**: PE = mgh
- **Power**: P = W/t = Fv

### Electricity
- **Ohm's Law**: V = IR
- **Power**: P = VI = I²R = V²/R
- **Capacitance**: Q = CV

### Waves
- **Wave Equation**: v = fλ
- **Frequency**: f = 1/T"""
            
        elif any(word in topic_lower for word in ['chemistry', 'chemical', 'molecule']):
            formula_section = """## Key Chemistry Formulas

### Solutions
- **Molarity**: M = n/V (moles/liter)
- **pH**: pH = -log[H⁺]
- **Dilution**: M₁V₁ = M₂V₂

### Gas Laws
- **Ideal Gas Law**: PV = nRT
- **Boyle's Law**: P₁V₁ = P₂V₂
- **Charles's Law**: V₁/T₁ = V₂/T₂

### Thermodynamics
- **Enthalpy**: ΔH = H_products - H_reactants
- **Gibbs Free Energy**: ΔG = ΔH - TΔS"""
            
        elif any(word in topic_lower for word in ['math', 'calculus', 'algebra']):
            formula_section = """## Key Mathematical Formulas

### Algebra
- **Quadratic Formula**: x = (-b ± √(b²-4ac))/(2a)
- **Slope**: m = (y₂-y₁)/(x₂-x₁)
- **Distance Formula**: d = √[(x₂-x₁)² + (y₂-y₁)²]

### Calculus
- **Power Rule**: d/dx(xⁿ) = nxⁿ⁻¹
- **Product Rule**: d/dx(uv) = u'v + uv'
- **Chain Rule**: d/dx[f(g(x))] = f'(g(x))·g'(x)

### Geometry
- **Pythagorean Theorem**: a² + b² = c²
- **Circle Area**: A = πr²
- **Sphere Volume**: V = (4/3)πr³"""
            
        else:
            formula_section = f"""## Key {topic} Formulas and Equations

### Fundamental Relationships
- Core mathematical relationships in {topic}
- Essential formulas for problem-solving
- Unit conversions and dimensional analysis

### Problem-Solving Approach
1. **Identify**: What is given and what is required
2. **Select**: Choose appropriate formula or principle
3. **Substitute**: Insert known values into the formula
4. **Calculate**: Perform mathematical operations
5. **Check**: Verify units and reasonableness of answer"""

        return {
            "noteTitle": f"{topic} - Formulas and Problem Solving",
            "noteType": "topic_wise",
            "content": f"""# {topic}

## Introduction

{topic} involves mathematical relationships, formulas, and quantitative problem-solving. Understanding both the conceptual foundations and mathematical applications is essential for mastery.

{formula_section}

## Problem-Solving Strategy

### Step-by-Step Approach
1. **Read Carefully**: Understand what the problem is asking
2. **Identify Variables**: List known values and unknown quantities
3. **Choose Formula**: Select the appropriate equation or principle
4. **Substitute Values**: Insert numbers with proper units
5. **Calculate**: Perform mathematical operations systematically
6. **Check Answer**: Verify units and reasonableness

### Common Mistakes to Avoid
- Forgetting to include units in calculations
- Using incorrect formulas for the situation
- Making algebraic errors in rearranging equations
- Not checking if the answer makes physical sense

## Applications

{topic} principles apply to real-world situations where quantitative analysis is required. Understanding both theory and mathematical application is crucial for solving practical problems.

## Summary

Success in {topic} requires mastering both conceptual understanding and mathematical problem-solving skills. Regular practice with formula application and systematic problem-solving approaches leads to proficiency.
""",
            "sections": [
                {
                    "sectionTitle": "Essential Formulas",
                    "sectionContent": f"Key mathematical relationships and equations used in {topic}.",
                    "order": 1,
                    "wordCount": 120,
                    "keyPoints": ["formulas", "equations", "mathematical relationships"]
                },
                {
                    "sectionTitle": "Problem-Solving Methods",
                    "sectionContent": f"Systematic approaches to solving {topic} problems using mathematical tools.",
                    "order": 2,
                    "wordCount": 140,
                    "keyPoints": ["problem solving", "calculations", "applications"]
                }
            ],
            "keyPoints": [
                f"Master essential {topic} formulas",
                f"Apply systematic problem-solving approach",
                f"Check calculations and units carefully"
            ],
            "relatedTopics": ["mathematical foundations", "quantitative analysis", "formula applications"],
            "wordCount": 380,
            "readingTime": 6,
            "difficultyLevel": "medium",
            "prerequisites": ["basic algebra", "unit conversions"],
            "learningObjectives": [
                f"Apply {topic} formulas correctly",
                f"Solve quantitative {topic} problems",
                f"Understand mathematical relationships in {topic}"
            ]
        }
    
    def _create_general_notes(self, topic: str) -> Dict:
        """Create general notes for non-formula subjects"""
        return {
            "noteTitle": f"{topic} - Comprehensive Overview",
            "noteType": "topic_wise",
            "content": f"""# {topic}

## Introduction

{topic} is an important area of study that encompasses various concepts, principles, and applications. Understanding this subject requires mastering fundamental concepts and their practical applications.

## Key Concepts

### Core Principles
- Fundamental theories and frameworks
- Essential terminology and definitions
- Key relationships between concepts

### Important Skills
- Analytical thinking and problem-solving
- Application of theoretical knowledge
- Critical evaluation of information

## Study Approach

### Understanding the Basics
1. **Foundation Building**: Start with fundamental concepts
2. **Concept Mapping**: Connect related ideas and theories
3. **Practice Application**: Apply knowledge to real scenarios

### Advanced Learning
- Explore complex applications
- Analyze case studies and examples
- Develop critical thinking skills

## Applications

{topic} has practical applications in various fields and real-world scenarios. Understanding these applications helps contextualize theoretical knowledge and demonstrates the relevance of the subject.

## Summary

Mastering {topic} requires a systematic approach to learning, starting with fundamental concepts and progressing to more complex applications. Regular practice and application of knowledge are essential for deep understanding.
""",
            "sections": [
                {
                    "sectionTitle": "Core Concepts",
                    "sectionContent": f"Fundamental principles and ideas that form the foundation of {topic}.",
                    "order": 1,
                    "wordCount": 75,
                    "keyPoints": ["fundamental principles", "core concepts", "essential knowledge"]
                },
                {
                    "sectionTitle": "Applications and Practice",
                    "sectionContent": f"Practical applications and real-world relevance of {topic} concepts.",
                    "order": 2,
                    "wordCount": 85,
                    "keyPoints": ["practical applications", "real-world examples", "skill development"]
                }
            ],
            "keyPoints": [
                f"Understanding fundamental {topic} concepts",
                f"Applying {topic} knowledge effectively",
                f"Developing critical thinking in {topic}"
            ],
            "relatedTopics": ["foundational concepts", "advanced applications", "interdisciplinary connections"],
            "wordCount": 320,
            "readingTime": 5,
            "difficultyLevel": "medium",
            "prerequisites": ["basic knowledge", "fundamental concepts"],
            "learningObjectives": [
                f"Understand key {topic} principles",
                f"Apply {topic} concepts to solve problems",
                f"Analyze and evaluate {topic} information"
            ]
        }

    def create_fallback_notes(self, topic: str) -> Dict:
        """Create enhanced fallback notes for any subject"""
        return {
            "noteTitle": f"{topic} - Comprehensive Overview",
            "noteType": "topic_wise",
            "content": f"""# {topic}

## Introduction

{topic} is an important area of study that encompasses various concepts, principles, and applications. Understanding this subject requires mastering fundamental concepts and their practical applications.

## Key Concepts

### Core Principles
- Fundamental theories and frameworks
- Essential terminology and definitions
- Key relationships between concepts

### Important Skills
- Analytical thinking and problem-solving
- Application of theoretical knowledge
- Critical evaluation of information

## Study Approach

### Understanding the Basics
1. **Foundation Building**: Start with fundamental concepts
2. **Concept Mapping**: Connect related ideas and theories
3. **Practice Application**: Apply knowledge to real scenarios

### Advanced Learning
- Explore complex applications
- Analyze case studies and examples
- Develop critical thinking skills

## Applications

{topic} has practical applications in various fields and real-world scenarios. Understanding these applications helps contextualize theoretical knowledge and demonstrates the relevance of the subject.

## Summary

Mastering {topic} requires a systematic approach to learning, starting with fundamental concepts and progressing to more complex applications. Regular practice and application of knowledge are essential for deep understanding.
""",
            "sections": [
                {
                    "sectionTitle": "Core Concepts",
                    "sectionContent": f"Fundamental principles and ideas that form the foundation of {topic}.",
                    "order": 1,
                    "wordCount": 75,
                    "keyPoints": ["fundamental principles", "core concepts", "essential knowledge"]
                },
                {
                    "sectionTitle": "Applications and Practice",
                    "sectionContent": f"Practical applications and real-world relevance of {topic} concepts.",
                    "order": 2,
                    "wordCount": 85,
                    "keyPoints": ["practical applications", "real-world examples", "skill development"]
                }
            ],
            "keyPoints": [
                f"Understanding fundamental {topic} concepts",
                f"Applying {topic} knowledge effectively",
                f"Developing critical thinking in {topic}"
            ],
            "relatedTopics": ["foundational concepts", "advanced applications", "interdisciplinary connections"],
            "wordCount": 320,
            "readingTime": 5,
            "difficultyLevel": "medium",
            "prerequisites": ["basic knowledge", "fundamental concepts"],
            "learningObjectives": [
                f"Understand key {topic} principles",
                f"Apply {topic} concepts to solve problems",
                f"Analyze and evaluate {topic} information"
            ]
        }