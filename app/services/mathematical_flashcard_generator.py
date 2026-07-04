"""
Enhanced Mathematical Flashcard Generator
Creates realistic flashcards based on mathematical content with proper formulas and examples.
"""

from app.core.openai_client import OpenAIClient
import json
import re
import logging
from typing import List, Dict, Any, Optional
from app.utils.robust_json_parser import RobustJSONParser

class MathematicalFlashcardGenerator:
    def __init__(self):
        self.openai_client = OpenAIClient()
        self.json_parser = RobustJSONParser()
        self.logger = logging.getLogger(__name__)
        
        # Mathematical flashcard templates
        self.math_flashcard_templates = {
            'calculus': {
                'derivatives': [
                    {"front": "What is the derivative of x^n?", "back": "nx^(n-1)", "explanation": "Power rule for differentiation"},
                    {"front": "d/dx[e^x] = ?", "back": "e^x", "explanation": "The derivative of e^x is itself"},
                    {"front": "d/dx[ln(x)] = ?", "back": "1/x", "explanation": "Derivative of natural logarithm"},
                    {"front": "d/dx[sin(x)] = ?", "back": "cos(x)", "explanation": "Derivative of sine function"},
                    {"front": "d/dx[cos(x)] = ?", "back": "-sin(x)", "explanation": "Derivative of cosine function"}
                ],
                'integrals': [
                    {"front": "∫x^n dx = ?", "back": "x^(n+1)/(n+1) + C", "explanation": "Power rule for integration, n ≠ -1"},
                    {"front": "∫e^x dx = ?", "back": "e^x + C", "explanation": "Integral of exponential function"},
                    {"front": "∫1/x dx = ?", "back": "ln|x| + C", "explanation": "Integral of 1/x"},
                    {"front": "∫sin(x) dx = ?", "back": "-cos(x) + C", "explanation": "Integral of sine function"},
                    {"front": "∫cos(x) dx = ?", "back": "sin(x) + C", "explanation": "Integral of cosine function"}
                ],
                'limits': [
                    {"front": "What is a limit?", "back": "The value that a function approaches as the input approaches some value", "explanation": "Fundamental concept in calculus"},
                    {"front": "lim(x→0) sin(x)/x = ?", "back": "1", "explanation": "Important trigonometric limit"},
                    {"front": "lim(x→∞) 1/x = ?", "back": "0", "explanation": "Limit as x approaches infinity"}
                ]
            },
            'algebra': {
                'equations': [
                    {"front": "What is a quadratic equation?", "back": "An equation of the form ax² + bx + c = 0", "explanation": "Second-degree polynomial equation"},
                    {"front": "Quadratic formula", "back": "x = (-b ± √(b²-4ac))/(2a)", "explanation": "Solves ax² + bx + c = 0"},
                    {"front": "What is the discriminant?", "back": "b² - 4ac", "explanation": "Determines the nature of quadratic equation roots"}
                ],
                'functions': [
                    {"front": "What is a function?", "back": "A relation where each input has exactly one output", "explanation": "f: A → B where each element in A maps to exactly one element in B"},
                    {"front": "What is the domain of a function?", "back": "The set of all possible input values", "explanation": "All x-values for which f(x) is defined"},
                    {"front": "What is the range of a function?", "back": "The set of all possible output values", "explanation": "All y-values that the function can produce"}
                ],
                'exponentials': [
                    {"front": "What is e?", "back": "Euler's number ≈ 2.718", "explanation": "Base of natural logarithm"},
                    {"front": "a^m × a^n = ?", "back": "a^(m+n)", "explanation": "Product rule for exponents"},
                    {"front": "(a^m)^n = ?", "back": "a^(mn)", "explanation": "Power rule for exponents"}
                ]
            },
            'statistics': {
                'probability': [
                    {"front": "What is probability?", "back": "A measure of the likelihood of an event occurring", "explanation": "P(event) = favorable outcomes / total outcomes"},
                    {"front": "P(A ∪ B) = ?", "back": "P(A) + P(B) - P(A ∩ B)", "explanation": "Addition rule for probability"},
                    {"front": "What is conditional probability?", "back": "P(A|B) = P(A ∩ B)/P(B)", "explanation": "Probability of A given B has occurred"}
                ],
                'distributions': [
                    {"front": "What is a normal distribution?", "back": "A bell-shaped probability distribution", "explanation": "Characterized by mean μ and standard deviation σ"},
                    {"front": "What is the empirical rule?", "back": "68-95-99.7 rule for normal distribution", "explanation": "68% within 1σ, 95% within 2σ, 99.7% within 3σ"},
                    {"front": "What is a binomial distribution?", "back": "Distribution of successes in n independent trials", "explanation": "Each trial has probability p of success"}
                ],
                'measures': [
                    {"front": "How do you calculate the mean?", "back": "Sum of all values divided by the number of values", "explanation": "μ = Σx/n"},
                    {"front": "What is the median?", "back": "The middle value when data is ordered", "explanation": "50th percentile of the dataset"},
                    {"front": "What is variance?", "back": "Average of squared deviations from the mean", "explanation": "σ² = Σ(x-μ)²/n"}
                ]
            },
            'trigonometry': {
                'basic': [
                    {"front": "sin(30°) = ?", "back": "1/2", "explanation": "Basic trigonometric value"},
                    {"front": "cos(60°) = ?", "back": "1/2", "explanation": "Basic trigonometric value"},
                    {"front": "tan(45°) = ?", "back": "1", "explanation": "Basic trigonometric value"},
                    {"front": "sin²(x) + cos²(x) = ?", "back": "1", "explanation": "Pythagorean identity"}
                ],
                'identities': [
                    {"front": "sin(A + B) = ?", "back": "sin(A)cos(B) + cos(A)sin(B)", "explanation": "Sine addition formula"},
                    {"front": "cos(A + B) = ?", "back": "cos(A)cos(B) - sin(A)sin(B)", "explanation": "Cosine addition formula"},
                    {"front": "sin(2x) = ?", "back": "2sin(x)cos(x)", "explanation": "Double angle formula for sine"}
                ]
            }
        }

    def generate(self, context: str, topic_name: str = "", num_cards: int = 15) -> List[Dict[str, Any]]:
        """Generate realistic mathematical flashcards based on context"""
        
        # Analyze the mathematical content in the context
        math_content = self._analyze_mathematical_content(context)
        
        # Determine flashcard distribution based on content
        card_distribution = self._determine_card_distribution(math_content, num_cards)
        
        generated_cards = []
        
        for math_topic, count in card_distribution.items():
            if count > 0:
                cards = self._generate_cards_by_topic(
                    math_topic, count, context, topic_name, math_content
                )
                generated_cards.extend(cards)
        
        # If we don't have enough cards, fill with general math cards
        if len(generated_cards) < num_cards:
            remaining = num_cards - len(generated_cards)
            general_cards = self._generate_general_math_cards(
                context, topic_name, remaining, math_content
            )
            generated_cards.extend(general_cards)
        
        return generated_cards[:num_cards]

    def _analyze_mathematical_content(self, context: str) -> Dict[str, Any]:
        """Analyze the context to identify mathematical topics and content"""
        analysis = {
            'formulas': [],
            'concepts': [],
            'topics': [],
            'examples': [],
            'definitions': [],
            'difficulty_level': 'medium'
        }
        
        # Extract mathematical formulas
        formula_patterns = [
            r'\[MATH\]\s*(.*?)\s*\[/MATH\]',
            r'[a-zA-Z]\s*=\s*[^=\n]{1,50}',
            r'd[a-zA-Z]/d[a-zA-Z]',
            r'∫.*?d[a-zA-Z]',
            r'[a-zA-Z]\^[0-9\-\+]',
            r'[a-zA-Z]\([a-zA-Z,\s]*\)'
        ]
        
        for pattern in formula_patterns:
            matches = re.findall(pattern, context, re.IGNORECASE)
            analysis['formulas'].extend(matches)
        
        # Extract mathematical terms and concepts
        math_terms = [
            'derivative', 'integral', 'limit', 'function', 'equation', 'formula',
            'probability', 'statistics', 'mean', 'median', 'variance', 'standard deviation',
            'matrix', 'vector', 'determinant', 'logarithm', 'exponential', 'trigonometric',
            'calculus', 'algebra', 'geometry', 'binomial', 'normal distribution',
            'hypothesis', 'correlation', 'regression', 'sine', 'cosine', 'tangent',
            'theorem', 'proof', 'definition', 'lemma', 'corollary'
        ]
        
        for term in math_terms:
            if re.search(rf'\b{term}\b', context, re.IGNORECASE):
                analysis['concepts'].append(term)
        
        # Extract definitions
        def_patterns = [
            r'[Dd]efinition[:\.]?\s*(.*?)(?=\n|$)',
            r'\[TERM\]\s*(.*?)\s*\[/TERM\]'
        ]
        
        for pattern in def_patterns:
            matches = re.findall(pattern, context)
            analysis['definitions'].extend(matches)
        
        return analysis

    def _determine_card_distribution(self, math_content: Dict[str, Any], total_cards: int) -> Dict[str, int]:
        """Determine how to distribute flashcards across mathematical topics"""
        concepts = [concept.lower() for concept in math_content['concepts']]
        
        distribution = {}
        
        # Calculus topics
        calculus_terms = ['derivative', 'integral', 'limit', 'calculus']
        if any(term in concepts for term in calculus_terms):
            distribution['calculus'] = max(1, total_cards // 3)
        
        # Algebra topics
        algebra_terms = ['equation', 'function', 'algebra', 'exponential', 'logarithm']
        if any(term in concepts for term in algebra_terms):
            distribution['algebra'] = max(1, total_cards // 4)
        
        # Statistics topics
        stats_terms = ['probability', 'statistics', 'mean', 'median', 'variance', 'distribution']
        if any(term in concepts for term in stats_terms):
            distribution['statistics'] = max(1, total_cards // 4)
        
        # Trigonometry topics
        trig_terms = ['trigonometric', 'sine', 'cosine', 'tangent']
        if any(term in concepts for term in trig_terms):
            distribution['trigonometry'] = max(1, total_cards // 5)
        
        # Adjust distribution to match total
        current_total = sum(distribution.values())
        if current_total < total_cards:
            if distribution:
                largest_category = max(distribution.keys(), key=lambda k: distribution[k])
                distribution[largest_category] += total_cards - current_total
            else:
                distribution['general'] = total_cards
        
        return distribution

    def _generate_cards_by_topic(self, topic: str, count: int, context: str, topic_name: str, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate flashcards for a specific mathematical topic"""
        
        # Try AI generation first
        prompt = self._create_flashcard_prompt(topic, count, context, topic_name, math_content)
        
        try:
            response = self.openai_client.generate_cheap_content(
                prompt, 
                model="gpt-3.5-turbo", 
                max_tokens=2000, 
                temperature=0.1
            )
            
            cards = self.json_parser.parse_ai_response(response, content_type="flashcards")
            
            if cards and len(cards) > 0:
                return self._format_flashcards(cards[:count], topic)
                
        except Exception as e:
            self.logger.error(f"Error generating {topic} flashcards: {e}")
        
        # Fallback to template-based generation
        return self._generate_template_flashcards(topic, count, math_content)

    def _create_flashcard_prompt(self, topic: str, count: int, context: str, topic_name: str, math_content: Dict[str, Any]) -> str:
        """Create a specialized prompt for mathematical flashcards"""
        
        relevant_formulas = math_content.get('formulas', [])[:3]
        relevant_concepts = math_content.get('concepts', [])[:5]
        
        prompt = f"""
        Create {count} educational flashcards for {topic_name} ({topic} concepts).
        
        CRITICAL INSTRUCTIONS:
        1. Generate EXACTLY {count} flashcards with mathematical content
        2. Include formulas, definitions, and key concepts
        3. Front should be a question or concept name
        4. Back should be the answer or definition
        5. Return ONLY valid JSON array
        
        MATHEMATICAL CONTENT:
        Topic: {topic_name}
        Key formulas: {', '.join(relevant_formulas)}
        Concepts: {', '.join(relevant_concepts)}
        
        Context:
        {context[:1500]}
        
        JSON FORMAT:
        [
          {{
            "cardId": "fc_001",
            "front": "What is the derivative of x²?",
            "back": "2x",
            "explanation": "Using the power rule: d/dx(x^n) = nx^(n-1)",
            "stepBySolution": "Apply power rule: d/dx(x²) = 2x^(2-1) = 2x",
            "difficulty": "easy",
            "keywords": ["derivative", "power rule", "calculus"],
            "examples": ["d/dx(x³) = 3x²"],
            "relatedConcepts": ["integration", "chain rule"]
          }}
        ]
        """
        
        if topic == 'calculus':
            prompt += "\nFocus on derivatives, integrals, limits, and their applications."
        elif topic == 'algebra':
            prompt += "\nFocus on equations, functions, exponentials, and algebraic manipulation."
        elif topic == 'statistics':
            prompt += "\nFocus on probability, distributions, measures of central tendency."
        elif topic == 'trigonometry':
            prompt += "\nFocus on trigonometric functions, identities, and applications."
        
        return prompt

    def _generate_template_flashcards(self, topic: str, count: int, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate flashcards using predefined templates"""
        cards = []
        
        if topic in self.math_flashcard_templates:
            # Get all subtopics for this topic
            subtopics = self.math_flashcard_templates[topic]
            all_templates = []
            
            for subtopic_cards in subtopics.values():
                all_templates.extend(subtopic_cards)
            
            # Generate cards from templates
            for i in range(min(count, len(all_templates))):
                template = all_templates[i]
                cards.append({
                    "cardId": f"{topic}_{i+1:03d}",
                    "front": template["front"],
                    "back": template["back"],
                    "explanation": template["explanation"],
                    "stepBySolution": template.get("stepBySolution", ""),
                    "difficulty": "medium",
                    "keywords": [topic, "mathematics"],
                    "examples": [template.get("example", "")],
                    "relatedConcepts": [topic]
                })
        
        # Fill remaining with general math cards if needed
        while len(cards) < count:
            cards.extend(self._generate_general_template_cards(count - len(cards)))
        
        return cards[:count]

    def _generate_general_math_cards(self, context: str, topic_name: str, count: int, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate general mathematical flashcards"""
        
        prompt = f"""
        Create {count} mathematical flashcards for {topic_name}.
        
        Base the flashcards on this content:
        {context[:1000]}
        
        Create cards that cover:
        - Key definitions and concepts
        - Important formulas
        - Mathematical principles
        - Problem-solving techniques
        
        Return ONLY valid JSON array:
        [
          {{
            "cardId": "gen_001",
            "front": "Mathematical concept or question",
            "back": "Definition or answer",
            "explanation": "Brief explanation",
            "difficulty": "medium",
            "keywords": ["mathematics"],
            "examples": ["example"],
            "relatedConcepts": ["related concept"]
          }}
        ]
        """
        
        try:
            response = self.openai_client.generate_cheap_content(
                prompt, 
                model="gpt-3.5-turbo", 
                max_tokens=1500, 
                temperature=0.2
            )
            
            cards = self.json_parser.parse_ai_response(response, content_type="flashcards")
            
            if cards and len(cards) > 0:
                return self._format_flashcards(cards[:count], "general")
                
        except Exception as e:
            self.logger.error(f"Error generating general math cards: {e}")
        
        return self._generate_general_template_cards(count)

    def _generate_general_template_cards(self, count: int) -> List[Dict[str, Any]]:
        """Generate basic template flashcards as final fallback"""
        general_templates = [
            {
                "front": "What is a variable?",
                "back": "A symbol that represents an unknown number or value",
                "explanation": "Variables are typically represented by letters like x, y, z"
            },
            {
                "front": "What is an equation?",
                "back": "A mathematical statement that shows two expressions are equal",
                "explanation": "Equations contain an equals sign (=)"
            },
            {
                "front": "What is the order of operations?",
                "back": "PEMDAS - Parentheses, Exponents, Multiplication/Division, Addition/Subtraction",
                "explanation": "The order in which mathematical operations should be performed"
            },
            {
                "front": "What is a coefficient?",
                "back": "A number that multiplies a variable",
                "explanation": "In 3x, the coefficient is 3"
            },
            {
                "front": "What is a constant?",
                "back": "A value that does not change",
                "explanation": "Numbers like 5, -2, π are constants"
            }
        ]
        
        cards = []
        for i in range(count):
            template = general_templates[i % len(general_templates)]
            cards.append({
                "cardId": f"gen_{i+1:03d}",
                "front": template["front"],
                "back": template["back"],
                "explanation": template["explanation"],
                "stepBySolution": "",
                "difficulty": "easy",
                "keywords": ["mathematics", "basic"],
                "examples": [""],
                "relatedConcepts": ["algebra"]
            })
        
        return cards

    def _format_flashcards(self, cards: List[Dict[str, Any]], topic: str) -> List[Dict[str, Any]]:
        """Format flashcards to ensure proper structure"""
        formatted_cards = []
        
        for i, card in enumerate(cards):
            formatted_card = {
                "cardId": card.get("cardId", f"{topic}_{i+1:03d}"),
                "front": card.get("front", card.get("question", "Mathematical concept")),
                "back": card.get("back", card.get("answer", "Mathematical answer")),
                "explanation": card.get("explanation", ""),
                "stepBySolution": card.get("stepBySolution", ""),
                "difficulty": card.get("difficulty", "medium"),
                "keywords": card.get("keywords", [topic, "mathematics"]),
                "examples": card.get("examples", [""]),
                "relatedConcepts": card.get("relatedConcepts", [topic])
            }
            formatted_cards.append(formatted_card)
        
        return formatted_cards