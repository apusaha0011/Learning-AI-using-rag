"""
Enhanced Mathematical Quiz Generator with Real Question Generation
Creates realistic exam-style questions based on mathematical content.
"""

from app.core.openai_client import OpenAIClient
import json
import re
import logging
from typing import List, Dict, Any, Optional
from app.utils.robust_json_parser import RobustJSONParser

class MathematicalQuizGenerator:
    def __init__(self):
        self.openai_client = OpenAIClient()
        self.json_parser = RobustJSONParser()
        self.logger = logging.getLogger(__name__)
        
        # Mathematical question templates and patterns
        self.math_question_templates = {
            'calculus': {
                'derivatives': [
                    "Find the derivative of f(x) = {expression}",
                    "What is f'(x) if f(x) = {expression}?",
                    "Calculate dy/dx for y = {expression}",
                    "Find the rate of change of {expression} with respect to x"
                ],
                'integrals': [
                    "Evaluate the integral ∫{expression} dx",
                    "Find the antiderivative of {expression}",
                    "Calculate ∫[{lower}]^[{upper}] {expression} dx",
                    "What is the area under the curve y = {expression} from x = {lower} to x = {upper}?"
                ],
                'limits': [
                    "Find lim(x→{value}) {expression}",
                    "Evaluate the limit as x approaches {value} of {expression}",
                    "What is the limit of {expression} as x → {value}?"
                ]
            },
            'algebra': {
                'equations': [
                    "Solve for x: {equation}",
                    "Find the value of x when {equation}",
                    "What is the solution to {equation}?"
                ],
                'functions': [
                    "If f(x) = {expression}, find f({value})",
                    "Given f(x) = {expression}, what is the domain?",
                    "Find the range of f(x) = {expression}"
                ]
            },
            'statistics': {
                'probability': [
                    "What is the probability that {event}?",
                    "Calculate P({event})",
                    "Find the probability of {event} given {condition}"
                ],
                'distributions': [
                    "A random variable X follows a {distribution} distribution with {parameters}. Find P(X = {value})",
                    "Given X ~ {distribution}({parameters}), calculate E[X]",
                    "Find the variance of X ~ {distribution}({parameters})"
                ]
            },
            'trigonometry': {
                'identities': [
                    "Simplify {trig_expression}",
                    "Prove that {identity}",
                    "Solve {trig_equation} for 0 ≤ x ≤ 2π"
                ],
                'applications': [
                    "A triangle has sides of length {a}, {b}, and {c}. Find angle A",
                    "From a point {height} meters high, the angle of depression to an object is {angle}°. Find the distance to the object"
                ]
            }
        }

    def generate(self, context: str, subject_type: str, topic_name: str = "", num_questions: int = 20) -> List[Dict[str, Any]]:
        """Generate realistic mathematical quiz questions based on context"""
        
        # Analyze the mathematical content in the context
        math_content = self._analyze_mathematical_content(context)
        
        # Determine question distribution based on content
        question_distribution = self._determine_question_distribution(math_content, num_questions)
        
        generated_questions = []
        
        for math_topic, count in question_distribution.items():
            if count > 0:
                questions = self._generate_questions_by_topic(
                    math_topic, count, context, topic_name, math_content
                )
                generated_questions.extend(questions)
        
        # If we don't have enough questions, fill with general math questions
        if len(generated_questions) < num_questions:
            remaining = num_questions - len(generated_questions)
            general_questions = self._generate_general_math_questions(
                context, topic_name, remaining, math_content
            )
            generated_questions.extend(general_questions)
        
        return generated_questions[:num_questions]

    def _analyze_mathematical_content(self, context: str) -> Dict[str, Any]:
        """Analyze the context to identify mathematical topics and content"""
        analysis = {
            'formulas': [],
            'concepts': [],
            'topics': [],
            'examples': [],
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
            'hypothesis', 'correlation', 'regression', 'sine', 'cosine', 'tangent'
        ]
        
        for term in math_terms:
            if re.search(rf'\b{term}\b', context, re.IGNORECASE):
                analysis['concepts'].append(term)
        
        # Extract chapter/section topics
        topic_patterns = [
            r'###\s*(.*?)\s*###',
            r'##\s*(.*?)\s*##',
            r'Chapter\s+\d+[:\.]?\s*(.*?)(?=\n|$)',
            r'Unit\s+\d+[:\.]?\s*(.*?)(?=\n|$)'
        ]
        
        for pattern in topic_patterns:
            matches = re.findall(pattern, context, re.IGNORECASE)
            analysis['topics'].extend(matches)
        
        # Extract examples
        example_patterns = [
            r'[Ee]xample[:\.]?\s*(.*?)(?=\n|$)',
            r'[Ee]xercise\s*\d*[:\.]?\s*(.*?)(?=\n|$)',
            r'[Pp]roblem\s*\d*[:\.]?\s*(.*?)(?=\n|$)'
        ]
        
        for pattern in example_patterns:
            matches = re.findall(pattern, context)
            analysis['examples'].extend(matches)
        
        return analysis

    def _determine_question_distribution(self, math_content: Dict[str, Any], total_questions: int) -> Dict[str, int]:
        """Determine how to distribute questions across mathematical topics"""
        concepts = [concept.lower() for concept in math_content['concepts']]
        
        distribution = {}
        
        # Calculus topics
        calculus_terms = ['derivative', 'integral', 'limit', 'calculus']
        if any(term in concepts for term in calculus_terms):
            distribution['calculus'] = max(1, total_questions // 3)
        
        # Algebra topics
        algebra_terms = ['equation', 'function', 'algebra', 'exponential', 'logarithm']
        if any(term in concepts for term in algebra_terms):
            distribution['algebra'] = max(1, total_questions // 4)
        
        # Statistics topics
        stats_terms = ['probability', 'statistics', 'mean', 'median', 'variance', 'distribution']
        if any(term in concepts for term in stats_terms):
            distribution['statistics'] = max(1, total_questions // 4)
        
        # Trigonometry topics
        trig_terms = ['trigonometric', 'sine', 'cosine', 'tangent']
        if any(term in concepts for term in trig_terms):
            distribution['trigonometry'] = max(1, total_questions // 5)
        
        # Adjust distribution to match total
        current_total = sum(distribution.values())
        if current_total < total_questions:
            # Add remaining to the largest category
            if distribution:
                largest_category = max(distribution.keys(), key=lambda k: distribution[k])
                distribution[largest_category] += total_questions - current_total
            else:
                distribution['general'] = total_questions
        
        return distribution

    def _generate_questions_by_topic(self, topic: str, count: int, context: str, topic_name: str, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate questions for a specific mathematical topic"""
        
        # Create topic-specific prompt
        prompt = self._create_topic_specific_prompt(topic, count, context, topic_name, math_content)
        
        try:
            response = self.openai_client.generate_cheap_content(
                prompt, 
                model="gpt-3.5-turbo", 
                max_tokens=2500, 
                temperature=0.1
            )
            
            questions = self.json_parser.parse_ai_response(response, content_type="quizzes")
            
            if not questions or len(questions) == 0:
                # Fallback to template-based generation
                return self._generate_template_questions(topic, count, math_content)
            
            return questions[:count]
            
        except Exception as e:
            self.logger.error(f"Error generating {topic} questions: {e}")
            return self._generate_template_questions(topic, count, math_content)

    def _create_topic_specific_prompt(self, topic: str, count: int, context: str, topic_name: str, math_content: Dict[str, Any]) -> str:
        """Create a specialized prompt for mathematical topic"""
        
        # Extract relevant formulas and concepts for this topic
        relevant_formulas = math_content.get('formulas', [])[:5]  # Limit for token efficiency
        relevant_concepts = math_content.get('concepts', [])[:10]
        
        base_prompt = f"""
        You are an expert mathematics educator creating realistic exam questions for {topic_name} ({topic}).
        
        CRITICAL INSTRUCTIONS:
        1. Generate EXACTLY {count} realistic multiple-choice questions
        2. Questions must be based on the actual mathematical content provided
        3. Use proper mathematical notation and terminology
        4. Include step-by-step solutions
        5. Return ONLY valid JSON array - no markdown, no explanations
        
        MATHEMATICAL CONTENT TO BASE QUESTIONS ON:
        Topic: {topic_name}
        Formulas found: {', '.join(relevant_formulas[:3])}
        Key concepts: {', '.join(relevant_concepts[:5])}
        
        Context excerpt:
        {context[:2000]}
        
        JSON FORMAT (must follow exactly):
        [
          {{
            "questionId": "q_001",
            "questionText": "Calculate the derivative of f(x) = 3x² + 2x - 1",
            "questionType": "mcq",
            "options": ["6x + 2", "3x + 2", "6x² + 2x", "9x + 2", "3x² + 2"],
            "correctAnswer": "6x + 2",
            "explanation": "Using the power rule: d/dx(3x²) = 6x, d/dx(2x) = 2, d/dx(-1) = 0",
            "stepBySolution": "1) Apply power rule to each term 2) d/dx(3x²) = 6x 3) d/dx(2x) = 2 4) d/dx(-1) = 0 5) Combine: 6x + 2",
            "difficultyLevel": "medium",
            "points": 3,
            "bloomsLevel": "apply",
            "timeAllocation": 120
          }}
        ]
        """
        
        # Add topic-specific guidance
        if topic == 'calculus':
            base_prompt += f"""
            
            For CALCULUS questions:
            - Include derivative calculations with specific functions
            - Add integral evaluation problems
            - Use limit problems with actual values
            - Show proper mathematical notation
            - Include real applications like rate of change, area under curves
            """
        elif topic == 'algebra':
            base_prompt += f"""
            
            For ALGEBRA questions:
            - Include equation solving with specific equations
            - Add function evaluation problems
            - Use quadratic, exponential, logarithmic functions
            - Include domain and range questions
            - Show algebraic manipulation steps
            """
        elif topic == 'statistics':
            base_prompt += f"""
            
            For STATISTICS questions:
            - Include probability calculations with actual scenarios
            - Add distribution problems with real parameters
            - Use hypothesis testing concepts
            - Include mean, median, variance calculations
            - Show statistical reasoning
            """
        elif topic == 'trigonometry':
            base_prompt += f"""
            
            For TRIGONOMETRY questions:
            - Include angle calculations with specific triangles
            - Add trigonometric identity proofs
            - Use real-world applications (heights, distances)
            - Include unit circle concepts
            - Show trigonometric calculations
            """
        
        base_prompt += f"\n\nGenerate {count} questions following this format exactly:"
        
        return base_prompt

    def _generate_template_questions(self, topic: str, count: int, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate questions using predefined templates when AI generation fails"""
        questions = []
        
        if topic == 'calculus':
            questions.extend(self._generate_calculus_questions(count, math_content))
        elif topic == 'algebra':
            questions.extend(self._generate_algebra_questions(count, math_content))
        elif topic == 'statistics':
            questions.extend(self._generate_statistics_questions(count, math_content))
        elif topic == 'trigonometry':
            questions.extend(self._generate_trigonometry_questions(count, math_content))
        else:
            questions.extend(self._generate_general_math_questions_template(count, math_content))
        
        return questions[:count]

    def _generate_calculus_questions(self, count: int, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate calculus-specific questions"""
        questions = []
        
        # Sample calculus questions based on common curriculum
        calculus_templates = [
            {
                "questionText": "Find the derivative of f(x) = 3x² + 5x - 2",
                "options": ["6x + 5", "3x + 5", "6x² + 5x", "6x + 10", "3x² + 5"],
                "correctAnswer": "6x + 5",
                "explanation": "Using the power rule: d/dx(3x²) = 6x, d/dx(5x) = 5, d/dx(-2) = 0"
            },
            {
                "questionText": "Evaluate ∫(4x³ - 2x) dx",
                "options": ["x⁴ - x² + C", "12x² - 2 + C", "4x⁴ - x² + C", "x⁴ - x² ", "4x⁴/4 - x²/2 + C"],
                "correctAnswer": "x⁴ - x² + C",
                "explanation": "∫4x³dx = x⁴, ∫(-2x)dx = -x², plus constant of integration C"
            },
            {
                "questionText": "Find lim(x→2) (x² - 4)/(x - 2)",
                "options": ["4", "2", "0", "undefined", "∞"],
                "correctAnswer": "4",
                "explanation": "Factor numerator: (x-2)(x+2)/(x-2) = x+2, so limit as x→2 is 2+2 = 4"
            }
        ]
        
        for i in range(min(count, len(calculus_templates))):
            template = calculus_templates[i]
            questions.append({
                "questionId": f"calc_{i+1:03d}",
                "questionText": template["questionText"],
                "questionType": "mcq",
                "options": template["options"],
                "correctAnswer": template["correctAnswer"],
                "explanation": template["explanation"],
                "stepBySolution": template["explanation"],
                "difficultyLevel": "medium",
                "points": 3,
                "bloomsLevel": "apply",
                "timeAllocation": 120
            })
        
        return questions

    def _generate_algebra_questions(self, count: int, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate algebra-specific questions"""
        questions = []
        
        algebra_templates = [
            {
                "questionText": "Solve for x: 2x + 7 = 15",
                "options": ["x = 4", "x = 8", "x = 11", "x = 22", "x = 1"],
                "correctAnswer": "x = 4",
                "explanation": "Subtract 7 from both sides: 2x = 8, then divide by 2: x = 4"
            },
            {
                "questionText": "If f(x) = x² - 3x + 2, find f(3)",
                "options": ["2", "8", "5", "0", "11"],
                "correctAnswer": "2",
                "explanation": "f(3) = 3² - 3(3) + 2 = 9 - 9 + 2 = 2"
            },
            {
                "questionText": "Factor x² - 5x + 6",
                "options": ["(x - 2)(x - 3)", "(x + 2)(x + 3)", "(x - 1)(x - 6)", "(x + 1)(x + 6)", "Cannot be factored"],
                "correctAnswer": "(x - 2)(x - 3)",
                "explanation": "Find two numbers that multiply to 6 and add to -5: -2 and -3"
            }
        ]
        
        for i in range(min(count, len(algebra_templates))):
            template = algebra_templates[i]
            questions.append({
                "questionId": f"alg_{i+1:03d}",
                "questionText": template["questionText"],
                "questionType": "mcq",
                "options": template["options"],
                "correctAnswer": template["correctAnswer"],
                "explanation": template["explanation"],
                "stepBySolution": template["explanation"],
                "difficultyLevel": "medium",
                "points": 2,
                "bloomsLevel": "apply",
                "timeAllocation": 90
            })
        
        return questions

    def _generate_statistics_questions(self, count: int, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate statistics-specific questions"""
        questions = []
        
        stats_templates = [
            {
                "questionText": "Find the mean of the data set: 4, 7, 2, 9, 3, 5",
                "options": ["5", "6", "4.5", "7", "5.5"],
                "correctAnswer": "5",
                "explanation": "Mean = (4+7+2+9+3+5)/6 = 30/6 = 5"
            },
            {
                "questionText": "A fair coin is flipped 3 times. What is the probability of getting exactly 2 heads?",
                "options": ["3/8", "1/2", "1/4", "1/8", "2/3"],
                "correctAnswer": "3/8",
                "explanation": "P(exactly 2 heads) = C(3,2) × (1/2)³ = 3 × 1/8 = 3/8"
            },
            {
                "questionText": "Find the median of: 12, 8, 15, 3, 7, 10, 9",
                "options": ["9", "8", "10", "7", "12"],
                "correctAnswer": "9",
                "explanation": "Ordered: 3, 7, 8, 9, 10, 12, 15. The middle value (4th of 7) is 9"
            }
        ]
        
        for i in range(min(count, len(stats_templates))):
            template = stats_templates[i]
            questions.append({
                "questionId": f"stat_{i+1:03d}",
                "questionText": template["questionText"],
                "questionType": "mcq",
                "options": template["options"],
                "correctAnswer": template["correctAnswer"],
                "explanation": template["explanation"],
                "stepBySolution": template["explanation"],
                "difficultyLevel": "medium",
                "points": 2,
                "bloomsLevel": "apply",
                "timeAllocation": 100
            })
        
        return questions

    def _generate_trigonometry_questions(self, count: int, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate trigonometry-specific questions"""
        questions = []
        
        trig_templates = [
            {
                "questionText": "Find the value of sin(30°)",
                "options": ["1/2", "√3/2", "√2/2", "1", "0"],
                "correctAnswer": "1/2",
                "explanation": "sin(30°) = 1/2 is a standard trigonometric value"
            },
            {
                "questionText": "In a right triangle, if the opposite side is 3 and the hypotenuse is 5, find sin(θ)",
                "options": ["3/5", "4/5", "3/4", "5/3", "4/3"],
                "correctAnswer": "3/5",
                "explanation": "sin(θ) = opposite/hypotenuse = 3/5"
            },
            {
                "questionText": "Convert π/3 radians to degrees",
                "options": ["60°", "30°", "45°", "90°", "120°"],
                "correctAnswer": "60°",
                "explanation": "π/3 × (180°/π) = 60°"
            }
        ]
        
        for i in range(min(count, len(trig_templates))):
            template = trig_templates[i]
            questions.append({
                "questionId": f"trig_{i+1:03d}",
                "questionText": template["questionText"],
                "questionType": "mcq",
                "options": template["options"],
                "correctAnswer": template["correctAnswer"],
                "explanation": template["explanation"],
                "stepBySolution": template["explanation"],
                "difficultyLevel": "medium",
                "points": 2,
                "bloomsLevel": "remember",
                "timeAllocation": 80
            })
        
        return questions

    def _generate_general_math_questions(self, context: str, topic_name: str, count: int, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate general mathematical questions when specific topic generation fails"""
        
        prompt = f"""
        Create {count} realistic mathematics exam questions for {topic_name}.
        
        Base the questions on this mathematical content:
        {context[:1500]}
        
        Make questions that would actually appear on a Mathematical Methods exam.
        Include proper calculations, formulas, and mathematical reasoning.
        
        Return ONLY valid JSON array:
        [
          {{
            "questionId": "q_001",
            "questionText": "Real mathematical question here",
            "questionType": "mcq",
            "options": ["option1", "option2", "option3", "option4", "option5"],
            "correctAnswer": "option1",
            "explanation": "Mathematical explanation with steps",
            "stepBySolution": "Step-by-step solution",
            "difficultyLevel": "medium",
            "points": 2,
            "bloomsLevel": "apply",
            "timeAllocation": 100
          }}
        ]
        """
        
        try:
            response = self.openai_client.generate_cheap_content(
                prompt, 
                model="gpt-3.5-turbo", 
                max_tokens=2000, 
                temperature=0.2
            )
            
            questions = self.json_parser.parse_ai_response(response, content_type="quizzes")
            
            if questions and len(questions) > 0:
                return questions[:count]
                
        except Exception as e:
            self.logger.error(f"Error generating general math questions: {e}")
        
        # Ultimate fallback
        return self._generate_general_math_questions_template(count, math_content)

    def _generate_general_math_questions_template(self, count: int, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Template-based fallback for general math questions"""
        questions = []
        
        # Mix of different mathematical topics
        general_templates = [
            {
                "questionText": "Simplify: 2x + 3x - x",
                "options": ["4x", "5x", "6x", "3x", "2x"],
                "correctAnswer": "4x",
                "explanation": "Combine like terms: 2x + 3x - x = (2+3-1)x = 4x"
            },
            {
                "questionText": "What is 25% of 80?",
                "options": ["20", "25", "15", "30", "35"],
                "correctAnswer": "20",
                "explanation": "25% = 0.25, so 0.25 × 80 = 20"
            },
            {
                "questionText": "Solve: x/4 = 12",
                "options": ["x = 48", "x = 3", "x = 16", "x = 8", "x = 24"],
                "correctAnswer": "x = 48",
                "explanation": "Multiply both sides by 4: x = 12 × 4 = 48"
            }
        ]
        
        for i in range(min(count, len(general_templates))):
            template = general_templates[i % len(general_templates)]
            questions.append({
                "questionId": f"gen_{i+1:03d}",
                "questionText": template["questionText"],
                "questionType": "mcq",
                "options": template["options"],
                "correctAnswer": template["correctAnswer"],
                "explanation": template["explanation"],
                "stepBySolution": template["explanation"],
                "difficultyLevel": "medium",
                "points": 2,
                "bloomsLevel": "apply",
                "timeAllocation": 90
            })
        
        # Fill remaining with variations if needed
        while len(questions) < count:
            base_question = general_templates[len(questions) % len(general_templates)]
            questions.append({
                "questionId": f"gen_{len(questions)+1:03d}",
                "questionText": base_question["questionText"],
                "questionType": "mcq",
                "options": base_question["options"],
                "correctAnswer": base_question["correctAnswer"],
                "explanation": base_question["explanation"],
                "stepBySolution": base_question["explanation"],
                "difficultyLevel": "medium",
                "points": 2,
                "bloomsLevel": "apply",
                "timeAllocation": 90
            })
        
        return questions[:count]