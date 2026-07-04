"""
Enhanced Flashcard Generator with Subject-Aware Intelligence
Generates exam-focused, subject-specific flashcards
"""
from app.core.openai_client import OpenAIClient
import json
import hashlib
import random
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class EnhancedFlashcardGenerator:
    def __init__(self):
        self.openai_client = OpenAIClient()
        from app.utils.robust_json_parser import RobustJSONParser
        self.json_parser = RobustJSONParser()
        from app.database import db
        self.flashcard_history_collection = db.generated_flashcards_history
    
    def _detect_subject_type(self, context: str, topic_name: str) -> str:
        """Detect subject type for appropriate flashcard generation"""
        combined = f"{context} {topic_name}".lower()
        
        math_keywords = ['calculus', 'algebra', 'function', 'derivative', 'integral', 'logarithm', 
                        'exponential', 'trigonometry', 'equation', 'polynomial']
        physics_keywords = ['force', 'motion', 'energy', 'velocity', 'acceleration', 'momentum',
                           'electric', 'magnetic', 'wave', 'optics']
        chemistry_keywords = ['molecule', 'atom', 'reaction', 'compound', 'element', 'acid', 'base',
                             'oxidation', 'reduction', 'equilibrium']
        biology_keywords = ['cell', 'dna', 'organism', 'evolution', 'species', 'protein']
        
        math_score = sum(1 for kw in math_keywords if kw in combined)
        physics_score = sum(1 for kw in physics_keywords if kw in combined)
        chemistry_score = sum(1 for kw in chemistry_keywords if kw in combined)
        biology_score = sum(1 for kw in biology_keywords if kw in combined)
        
        scores = {'math': math_score, 'physics': physics_score, 
                 'chemistry': chemistry_score, 'biology': biology_score}
        max_score = max(scores.values())
        
        if max_score >= 3:
            return max(scores, key=scores.get)
        return 'other'
    
    def _get_subject_config(self, subject_type: str) -> Dict[str, Any]:
        """Get subject-specific flashcard configuration"""
        configs = {
            'math': {
                'educator_type': "ELITE MATHEMATICS educator",
                'focus_instruction': """
🔢 MATHEMATICS FLASHCARD FOCUS:
- 75% CALCULATION PROBLEMS - Actual numerical problems to solve
- 20% FORMULA APPLICATION - When and how to use formulas
- 5% THEORY - Brief concept explanations only
- EVERY card should involve numbers, formulas, or problem-solving
- Focus on PRACTICE, not theory lectures
""",
                'examples': """
✓ Front: "Calculate f'(3) if f(x) = 2^x + ln(x)"
   Back: "f'(x) = 2^x·ln(2) + 1/x, so f'(3) = 2^3·ln(2) + 1/3 = 8·0.693 + 0.333 ≈ 5.88"
   
✓ Front: "Solve: 3^(x+1) = 81"
   Back: "3^(x+1) = 3^4, so x+1 = 4, therefore x = 3"
   
✓ Front: "Differentiate y = (x²+1)/(x-2) at x=3"
   Back: "Using quotient rule: y' = [(2x)(x-2) - (x²+1)(1)]/(x-2)² = [2x²-4x-x²-1]/(x-2)² = [x²-4x-1]/(x-2)². At x=3: y' = [9-12-1]/1 = -4"
"""
            },
            'physics': {
                'educator_type': "ELITE PHYSICS educator",
                'focus_instruction': """
🔬 PHYSICS FLASHCARD FOCUS:
- 70% SCENARIO CALCULATIONS - Real physics problems with numbers
- 25% FORMULA APPLICATION - When to use which formula
- 5% CONCEPT DEFINITIONS
- Every card should involve scenarios and calculations
""",
                'examples': """
✓ Front: "5kg mass falls 20m. Find final velocity (g=10m/s²)"
   Back: "Using v² = u² + 2as: v² = 0 + 2(10)(20) = 400, so v = 20 m/s"
   
✓ Front: "12V battery, 4Ω resistor. Calculate power"
   Back: "P = V²/R = 12²/4 = 144/4 = 36W. Or I = V/R = 3A, P = VI = 36W"
"""
            },
            'chemistry': {
                'educator_type': "ELITE CHEMISTRY educator",
                'focus_instruction': """
🧪 CHEMISTRY FLASHCARD FOCUS:
- 60% CHEMICAL CALCULATIONS - Moles, equations, stoichiometry
- 30% REACTION EQUATIONS - Balancing and mechanisms
- 10% CONCEPTS
- Every card should have equations or calculations
""",
                'examples': """
✓ Front: "Balance: C₃H₈ + O₂ → CO₂ + H₂O"
   Back: "C₃H₈ + 5O₂ → 3CO₂ + 4H₂O"
   
✓ Front: "Moles in 36g H₂O (H=1, O=16)"
   Back: "Mr(H₂O) = 2(1) + 16 = 18. Moles = mass/Mr = 36/18 = 2 mol"
"""
            },
            'biology': {
                'educator_type': "ELITE BIOLOGY educator",
                'focus_instruction': """
🧬 BIOLOGY FLASHCARD FOCUS:
- 50% PROCESSES & MECHANISMS
- 30% SCENARIOS & APPLICATIONS
- 20% KEY CONCEPTS
""",
                'examples': """
✓ Front: "DNA strand: ATGCCG. What's the complementary RNA?"
   Back: "RNA uses uracil (U) instead of thymine (T). Complementary: UACGGC"
"""
            },
            'other': {
                'educator_type': "ELITE educator",
                'focus_instruction': """
📚 BALANCED FLASHCARD FOCUS:
- 50% APPLICATION & EXAMPLES
- 30% CONCEPTUAL UNDERSTANDING
- 20% KEY FACTS
""",
                'examples': """
✓ Use concrete examples
✓ Focus on understanding
✓ Include applications
"""
            }
        }
        return configs.get(subject_type, configs['other'])
    
    def generate(self, context: str, topic_name: str = "", num_cards: int = 15):
        """Generate subject-aware flashcards"""
        detected_subject = self._detect_subject_type(context, topic_name)
        config = self._get_subject_config(detected_subject)
        
        actual_cards = max(num_cards, 15)
        
        import time
        random_seed = int(time.time() * 1000) % 10000
        
        prompt = f"""You are an {config['educator_type']} creating EXAM-FOCUSED flashcards for "{topic_name}".

🎯 MISSION: Create flashcards that help students MASTER {topic_name} for exams!

{config['focus_instruction']}

📚 CONTEXT MATERIAL (Study style, create NEW content):
{context[:3000]}

🎯 EXCELLENT FLASHCARD EXAMPLES:
{config['examples']}

🎲 RANDOMIZATION SEED: {random_seed}
- Use different numerical values each time
- Vary scenarios and contexts
- Create completely unique problems
- Never repeat previous generations

⚡ QUALITY STANDARDS:
1. **SUBJECT-APPROPRIATE** - Follow the focus distribution above
2. **EXAM-RELEVANT** - Test what actually appears in exams
3. **CLEAR & CONCISE** - Front: clear question. Back: complete solution
4. **PRACTICE-FOCUSED** - Students should solve, not just read
5. **UNIQUE** - Every card should be different from past generations

JSON FORMAT:
[
  {{
    "cardId": "fc_{random_seed}_001",
    "front": "Clear, specific question or problem",
    "back": "Complete answer with step-by-step solution if applicable",
    "explanation": "Why this answer is correct and its significance",
    "stepBySolution": "Detailed step-by-step working if calculation-based",
    "difficulty": "easy|medium|hard",
    "keywords": ["keyword1", "keyword2", "keyword3"],
    "examples": ["example1", "example2"],
    "relatedConcepts": ["concept1", "concept2"]
  }}
]

🚀 CREATE {actual_cards} UNIQUE, EXAM-FOCUSED FLASHCARDS NOW:"""
        
        try:
            response = self.openai_client.generate_cheap_content(
                prompt, model="gpt-3.5-turbo", max_tokens=3500, temperature=0.85
            )
            
            flashcard_data = self.json_parser.parse_ai_response(response, content_type="flashcards")
            
            if len(flashcard_data) < actual_cards:
                additional = self.json_parser.create_fallback_flashcards(
                    topic_name, actual_cards - len(flashcard_data)
                )
                flashcard_data.extend(additional)
            
            logger.info(f"Generated {len(flashcard_data)} flashcards for {topic_name}")
            return flashcard_data[:actual_cards]
            
        except Exception as e:
            logger.error(f"Flashcard generation failed: {e}")
            return self.json_parser.create_fallback_flashcards(topic_name, actual_cards)
