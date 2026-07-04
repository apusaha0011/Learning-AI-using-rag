from app.core.openai_client import OpenAIClient
import json
import re

class FlashcardGenerator:
    def __init__(self):
        self.openai_client = OpenAIClient()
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
        
    def generate(self, context, topic_name="", num_cards=20):
        """
        Generate flashcards for a specific topic using curriculum content
        """
        # Ensure minimum 15 flashcards per topic
        actual_cards = max(num_cards, 15)
        
        # Detect subject type
        subject_type = self._detect_subject_type(context, topic_name)
        
        # Subject-specific configurations
        if subject_type == 'math':
            educator_type = "ELITE MATHEMATICS educator"
            focus_instruction = """
🔢 MATHEMATICS FOCUS - THIS IS CRITICAL:
- 80% CALCULATION PROBLEMS - Actual numerical problems to solve
- 15% CONCEPTUAL questions about mathematical reasoning
- 5% THEORY only when absolutely necessary
- EVERY card should involve numbers, formulas, or problem-solving
- Students need PRACTICE, not theory lectures!
- Use exam paper examples as templates for difficulty and style"""
            
            question_examples = """
✓ "Calculate: If f(x) = 2^x + 3, find f'(5)"
✓ "Solve: 2^(x+1) = 32, find x"
✓ "Given log₂(8) = 3, evaluate log₂(64)"
✓ "Differentiate: y = e^(3x²) using chain rule"
✓ "If sin(θ) = 0.6 and θ is acute, find cos(θ)"
✓ "Simplify: (x² - 9)/(x - 3)"
✓ "Find domain: f(x) = √(4-x²)" """

        elif subject_type == 'physics':
            educator_type = "ELITE PHYSICS educator"
            focus_instruction = """
🔬 PHYSICS FOCUS - THIS IS CRITICAL:
- 70% SCENARIO-BASED CALCULATIONS - Real-world physics problems with numbers
- 20% CONCEPTUAL understanding of physical principles
- 10% THEORY only for key laws and concepts
- Every card should involve scenarios, calculations, or applications
- Students need to SOLVE physics problems, not memorize definitions!
- Use real-world scenarios: projectiles, circuits, collisions, energy"""
            
            question_examples = """
✓ "A 2kg ball falls from 10m height. Calculate final velocity (g=9.8m/s²)"
✓ "A 12V battery powers a 4Ω resistor. Calculate current and power dissipated"
✓ "Car accelerates from 0 to 30m/s in 6s. Find acceleration and distance traveled"
✓ "Two objects (5kg, 3kg) collide elastically. Given velocities, find final velocities"
✓ "Calculate work done lifting 50kg object 3m vertically"
✓ "Light travels from air (n=1) to glass (n=1.5) at 30°. Find refraction angle"
✓ "Spring (k=200 N/m) compressed 0.1m. Calculate stored elastic potential energy" """

        elif subject_type == 'chemistry':
            educator_type = "ELITE CHEMISTRY educator"
            focus_instruction = """
🧪 CHEMISTRY FOCUS - THIS IS CRITICAL:
- 60% CHEMICAL CALCULATIONS - Mole calculations, equations, stoichiometry
- 25% REACTION EQUATIONS & MECHANISMS - Write and balance equations
- 15% CONCEPTUAL understanding of chemical principles
- Every card should involve chemical equations, calculations, or reactions
- Students need to SOLVE chemistry problems, not just read about them!
- Use reaction examples and quantitative problems"""
            
            question_examples = """
✓ "Balance: C₃H₈ + O₂ → CO₂ + H₂O"
✓ "Calculate moles: How many moles in 18g of water (H₂O)?"
✓ "If 2mol Na reacts with Cl₂, how many grams of NaCl form? (Na=23, Cl=35.5)"
✓ "pH calculation: [H⁺] = 1×10⁻⁵M. Find pH"
✓ "Complete: CH₄ + 2O₂ → ?, then calculate ΔH"
✓ "Oxidation states: Assign oxidation numbers in H₂SO₄"
✓ "Equilibrium: If Kc = 4 for A⇌B and [A]=2M, find [B]" """

        else:  # Other subjects (history, biology, etc.)
            educator_type = "ELITE educator"
            focus_instruction = """
📚 CONCEPTUAL FOCUS:
- 40% APPLICATION questions with scenarios and examples
- 35% CONCEPTUAL understanding and analysis
- 25% THEORY and explanations
- Balance between understanding and practical application
- Use real-world examples and case studies"""
            
            question_examples = """
✓ Application-based questions with concrete examples
✓ Analysis of scenarios and case studies
✓ Comparison and contrast questions
✓ Cause-and-effect reasoning
✓ Critical thinking questions
✓ Problem-solving in context """
        
        prompt = f"""You are an {educator_type} creating EXAM-QUALITY flashcards for "{topic_name}".

🎯 YOUR MISSION: Create flashcards that will ACTUALLY help students ACE their exams!

{focus_instruction}

📚 RAG SYSTEM - HOW TO USE CONTEXT MATERIAL:
The context below contains EXAMPLES from textbooks, notes, and exam papers.
- **USE THESE AS TEMPLATES** - Study the question patterns and difficulty level
- **CREATE NEW VARIATIONS** - Change numbers, contexts, scenarios to make NEW questions
- **DON'T COPY DIRECTLY** - Never copy questions verbatim from the books
- **RANDOMIZE VALUES** - Use different numerical values than the examples
- **11TH GRADE STANDARD** - Match the difficulty level of the book examples
- **LEARN THE STYLE** - See how textbooks ask questions, then create similar but NEW ones

⚡ EXAMPLE OF USING CONTEXT CORRECTLY:
If book shows: "Calculate f(2) if f(x) = 3^x"
You create: "Calculate f(4) if f(x) = 2^(x+1)" [SAME STYLE, DIFFERENT NUMBERS]

If book shows: "Differentiate y = e^(2x)"
You create: "Differentiate y = e^(5x-3) using chain rule" [HARDER VERSION]

QUALITY STANDARDS (NON-NEGOTIABLE):
1. SUBJECT-APPROPRIATE CONTENT - Follow the focus instructions above for {subject_type.upper()}!
2. EXAM-FOCUSED - Mirror real exam question patterns and difficulty from the books
3. USE BOOK EXAMPLES AS TEMPLATES - Study them, then create NEW variations!
4. SPECIFIC & CONCRETE - Use actual numbers, equations, scenarios (not generic examples)
5. ZERO REPETITION - Every card must be completely unique
6. RANDOMIZE ALL VALUES - Don't use same numbers as book examples!
7. 11TH GRADE DIFFICULTY - Match the textbook difficulty level exactly

⚠️ ABSOLUTE REQUIREMENTS:
- ZERO GENERIC QUESTIONS - No "What is the definition of..." No "Explain the concept of..."
- NEW VARIATIONS ONLY - Study book examples but create NEW problems with DIFFERENT numbers
- SPECIFIC NUMBERS - Always use concrete values, not variables
- VARIED PROBLEMS - Different scenarios, contexts, and numerical values EVERY TIME
- GPT KNOWLEDGE - Use your expertise to make questions even BETTER than book examples!

CONTEXT MATERIAL (Study these examples, then create NEW variations):
{context}

📚 YOUR TASK: Create EXACTLY {actual_cards} flashcards for {topic_name}
- Study the book examples above carefully
- Create NEW questions inspired by them but with DIFFERENT numbers and contexts
- Ensure 11th grade difficulty matches the textbook examples

QUESTION TYPES TO USE:
{question_examples}

JSON FORMAT (return this structure EXACTLY):
[
  {{
    "cardId": "fc_001",
    "front": "CHALLENGING, SPECIFIC, EXAM-QUALITY question about {topic_name}",
    "back": "DETAILED answer with calculations, formulas, step-by-step reasoning",
    "explanation": "Why this concept is crucial for exams and understanding {topic_name}",
    "stepBySolution": "COMPLETE step-by-step solution with mathematical notation",
    "difficulty": "easy|medium|hard",
    "keywords": ["specific mathematical terms"],
    "examples": ["concrete numerical example with actual values"],
    "relatedConcepts": ["connected exam topics"]
  }}
]

🚀 GENERATE {actual_cards} EXAM-READY, INTELLIGENT, NON-REPETITIVE FLASHCARDS NOW:"""
        

        try:
            # FIX: Increase temperature from 0.1 to 0.7 for more diverse, creative content
            # Temperature 0.1 was too deterministic, causing repetitive output
            # ALSO: Increase max_tokens from 2000 to 3500 to allow more comprehensive content
            response = self.openai_client.generate_cheap_content(prompt, model="gpt-3.5-turbo", max_tokens=3500, temperature=0.7)
            print(f"Flashcard AI Response: {response[:200]}...")
            flashcards = self.json_parser.parse_ai_response(response, content_type="flashcards")
            if len(flashcards) < actual_cards:
                flashcards = self.json_parser.pad_flashcards(flashcards, topic_name, actual_cards)
            return flashcards[:actual_cards]
        except Exception as e:
            print(f"Flashcard generation failed: {e}")
            return self.json_parser.create_fallback_flashcards(topic_name, actual_cards)
    
    def _get_fallback_flashcards(self, topic_name, num_cards):
        """Generate minimal fallback flashcards when AI generation fails"""
        fallback_cards = []
        
        # Ensure minimum 15 flashcards
        actual_cards = max(num_cards, 15)
        
        # Generate basic fallback cards - these should rarely be used if prompts are good
        card_templates = [
            {
                'question': f"What are the foundational concepts in {topic_name}?",
                'answer': f"Review the curriculum material for {topic_name} to understand core definitions, formulas, and problem-solving techniques.",
                'difficulty': 'medium',
                'explanation': f"Core concepts form the basis for mastering {topic_name}",
                'keywords': [topic_name.lower(), 'concepts', 'fundamentals']
            },
            {
                'question': f"How would you approach a problem involving {topic_name}?",
                'answer': f"1) Identify given information 2) Recall relevant formulas/methods 3) Apply systematic problem-solving 4) Verify solution",
                'difficulty': 'medium',
                'explanation': f"Structured approach helps solve {topic_name} problems effectively",
                'keywords': [topic_name.lower(), 'problem-solving', 'methodology']
            },
            {
                'question': f"What mathematical tools are used in {topic_name}?",
                'answer': f"Consult curriculum for specific formulas, theorems, and techniques applicable to {topic_name}",
                'difficulty': 'medium',
                'explanation': f"Mathematical tools enable solving {topic_name} problems",
                'keywords': [topic_name.lower(), 'formulas', 'techniques']
            },
            {
                'question': f"Why is {topic_name} important in mathematics?",
                'answer': f"{topic_name} connects to other mathematical areas and has applications in science, engineering, and technology",
                'difficulty': 'easy',
                'explanation': f"Understanding connections helps appreciate the value of {topic_name}",
                'keywords': [topic_name.lower(), 'importance', 'applications']
            },
            {
                'question': f"What skills are developed through studying {topic_name}?",
                'answer': f"Analytical thinking, problem-solving, mathematical reasoning, and application of abstract concepts",
                'difficulty': 'easy',
                'explanation': f"Prerequisites ensure successful learning of {topic_name}",
                'keywords': [topic_name.lower(), 'prerequisites', 'foundation']
            },
            {
                'question': f"What are the main components of {topic_name}?",
                'answer': f"The main components include theoretical foundations, practical applications, and problem-solving techniques.",
                'difficulty': 'medium',
                'explanation': f"Understanding components provides comprehensive knowledge of {topic_name}",
                'keywords': [topic_name.lower(), 'components', 'theory']
            },
            {
                'question': f"How does {topic_name} relate to other mathematical concepts?",
                'answer': f"{topic_name} connects to various mathematical areas and builds upon fundamental principles.",
                'difficulty': 'hard',
                'explanation': f"Understanding connections enhances mastery of {topic_name}",
                'keywords': [topic_name.lower(), 'connections', 'relationships']
            }
        ]
        
        # Use templates to create the requested number of cards
        for i in range(min(actual_cards, len(card_templates))):
            template = card_templates[i]
            fallback_cards.append({
                'question': template['question'],
                'answer': template['answer'],
                'difficulty': template['difficulty'],
                'explanation': template['explanation'],
                'keywords': template['keywords']
            })
        
        # If more cards needed, create variations
        while len(fallback_cards) < actual_cards:
            base_card = fallback_cards[len(fallback_cards) % len(card_templates)]
            variation_num = (len(fallback_cards) // len(card_templates)) + 1
            variation = {
                'question': f"Advanced concept {variation_num}: {base_card['question']}",
                'answer': f"Extended understanding: {base_card['answer']}",
                'difficulty': base_card['difficulty'],
                'explanation': f"Advanced explanation {variation_num} for {topic_name}",
                'keywords': base_card['keywords'] + [f'advanced_{variation_num}']
            }
            fallback_cards.append(variation)
            
        return fallback_cards[:actual_cards]