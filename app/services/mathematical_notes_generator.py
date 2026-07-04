"""
Enhanced Mathematical Notes Generator
Creates comprehensive, well-structured notes for mathematical content with proper formatting and examples.
"""

from app.core.openai_client import OpenAIClient
import json
import re
import logging
from typing import List, Dict, Any, Optional
from app.utils.robust_json_parser import RobustJSONParser

class MathematicalNotesGenerator:
    def __init__(self):
        self.openai_client = OpenAIClient()
        self.json_parser = RobustJSONParser()
        self.logger = logging.getLogger(__name__)
        
        # Mathematical notes templates
        self.math_notes_templates = {
            'calculus': {
                'derivatives': {
                    'title': 'Derivatives - Rules and Applications',
                    'content': '''
# Derivatives

## Definition
The derivative of a function f(x) at a point x is the rate of change of the function at that point.

## Notation
- f'(x) or df/dx
- The derivative of f with respect to x

## Basic Rules

### Power Rule
d/dx[x^n] = nx^(n-1)

**Example:** d/dx[x³] = 3x²

### Product Rule
d/dx[f(x)g(x)] = f'(x)g(x) + f(x)g'(x)

### Chain Rule
d/dx[f(g(x))] = f'(g(x)) · g'(x)

## Common Derivatives
- d/dx[e^x] = e^x
- d/dx[ln(x)] = 1/x
- d/dx[sin(x)] = cos(x)
- d/dx[cos(x)] = -sin(x)

## Applications
1. Finding slopes of tangent lines
2. Optimization problems
3. Related rates
4. Motion analysis
                    ''',
                    'summary': 'Key rules for finding derivatives including power rule, product rule, and chain rule with common examples.',
                    'keyPoints': ['Power rule: d/dx[x^n] = nx^(n-1)', 'Product rule for products of functions', 'Chain rule for composite functions']
                },
                'integrals': {
                    'title': 'Integration - Techniques and Applications',
                    'content': '''
# Integration

## Definition
Integration is the reverse process of differentiation. It finds the area under a curve.

## Notation
∫f(x)dx = F(x) + C, where F'(x) = f(x)

## Basic Rules

### Power Rule
∫x^n dx = x^(n+1)/(n+1) + C (n ≠ -1)

**Example:** ∫x³ dx = x⁴/4 + C

### Substitution Method
When integrating composite functions, substitute u = g(x)

### Integration by Parts
∫u dv = uv - ∫v du

## Common Integrals
- ∫e^x dx = e^x + C
- ∫1/x dx = ln|x| + C
- ∫sin(x) dx = -cos(x) + C
- ∫cos(x) dx = sin(x) + C

## Applications
1. Finding areas under curves
2. Volume calculations
3. Work and energy problems
4. Probability distributions
                    ''',
                    'summary': 'Integration techniques including power rule, substitution, and integration by parts with practical applications.',
                    'keyPoints': ['Power rule for integration', 'Substitution method', 'Integration by parts formula']
                }
            },
            'algebra': {
                'quadratics': {
                    'title': 'Quadratic Equations and Functions',
                    'content': '''
# Quadratic Equations

## Standard Form
ax² + bx + c = 0, where a ≠ 0

## Quadratic Formula
x = (-b ± √(b²-4ac))/(2a)

## Discriminant
Δ = b² - 4ac

### Nature of Roots
- Δ > 0: Two distinct real roots
- Δ = 0: One repeated real root
- Δ < 0: Two complex roots

## Factoring Methods

### Perfect Square Trinomial
x² + 2ax + a² = (x + a)²

### Difference of Squares
x² - a² = (x + a)(x - a)

## Vertex Form
f(x) = a(x - h)² + k
- Vertex: (h, k)
- Axis of symmetry: x = h

## Applications
1. Projectile motion
2. Optimization problems
3. Area and volume problems
4. Business applications
                    ''',
                    'summary': 'Complete guide to quadratic equations including solving methods, discriminant analysis, and real-world applications.',
                    'keyPoints': ['Quadratic formula', 'Discriminant determines nature of roots', 'Vertex form shows parabola properties']
                },
                'functions': {
                    'title': 'Functions - Types and Properties',
                    'content': '''
# Functions

## Definition
A function is a relation where each input has exactly one output.
f: A → B

## Function Notation
y = f(x)
- x: independent variable (input)
- y: dependent variable (output)

## Types of Functions

### Linear Functions
f(x) = mx + b
- m: slope
- b: y-intercept

### Quadratic Functions
f(x) = ax² + bx + c
- Parabola shape
- Vertex form: f(x) = a(x-h)² + k

### Exponential Functions
f(x) = a^x
- Base a > 0, a ≠ 1
- Growth (a > 1) or decay (0 < a < 1)

### Logarithmic Functions
f(x) = log_a(x)
- Inverse of exponential functions
- Domain: x > 0

## Function Properties
- Domain: All possible input values
- Range: All possible output values
- Continuity: No breaks in the graph
- Symmetry: Even, odd, or neither
                    ''',
                    'summary': 'Comprehensive overview of function types, notation, and key properties with graphical interpretations.',
                    'keyPoints': ['Functions map inputs to unique outputs', 'Different types have distinct characteristics', 'Domain and range define function behavior']
                }
            },
            'statistics': {
                'probability': {
                    'title': 'Probability Theory and Applications',
                    'content': '''
# Probability

## Definition
Probability measures the likelihood of an event occurring.

## Basic Formula
P(event) = Number of favorable outcomes / Total number of outcomes

## Range
0 ≤ P(event) ≤ 1
- P = 0: Impossible event
- P = 1: Certain event

## Rules of Probability

### Addition Rule
P(A ∪ B) = P(A) + P(B) - P(A ∩ B)

### Multiplication Rule
For independent events: P(A ∩ B) = P(A) × P(B)

### Conditional Probability
P(A|B) = P(A ∩ B) / P(B)

## Common Distributions

### Binomial Distribution
- n trials, each with probability p
- P(X = k) = C(n,k) × p^k × (1-p)^(n-k)

### Normal Distribution
- Bell-shaped curve
- Parameters: mean (μ) and standard deviation (σ)
- Empirical rule: 68-95-99.7

## Applications
1. Risk assessment
2. Quality control
3. Medical testing
4. Gaming and sports
                    ''',
                    'summary': 'Foundation of probability theory including basic rules, distributions, and practical applications.',
                    'keyPoints': ['Probability ranges from 0 to 1', 'Addition and multiplication rules', 'Common distributions model real phenomena']
                },
                'statistics_measures': {
                    'title': 'Measures of Central Tendency and Spread',
                    'content': '''
# Statistical Measures

## Measures of Central Tendency

### Mean (Average)
μ = Σx / n
- Sensitive to outliers
- Best for symmetric distributions

### Median
- Middle value when data is ordered
- Robust to outliers
- Best for skewed distributions

### Mode
- Most frequently occurring value
- Can have multiple modes or no mode

## Measures of Spread

### Range
Range = Maximum - Minimum
- Simple but affected by outliers

### Variance
σ² = Σ(x - μ)² / n
- Average squared deviation from mean

### Standard Deviation
σ = √variance
- Same units as original data
- 68% of data within 1σ of mean (normal distribution)

## Quartiles and Percentiles
- Q1: 25th percentile
- Q2: 50th percentile (median)
- Q3: 75th percentile
- IQR = Q3 - Q1

## Applications
1. Data analysis and interpretation
2. Quality control
3. Performance evaluation
4. Research and surveys
                    ''',
                    'summary': 'Key statistical measures for describing data including central tendency, variability, and distribution shape.',
                    'keyPoints': ['Mean vs median for different distributions', 'Standard deviation measures spread', 'Quartiles divide data into fourths']
                }
            },
            'trigonometry': {
                'basic_functions': {
                    'title': 'Trigonometric Functions and Identities',
                    'content': '''
# Trigonometric Functions

## Basic Functions
In a right triangle with angle θ:
- sin(θ) = opposite / hypotenuse
- cos(θ) = adjacent / hypotenuse
- tan(θ) = opposite / adjacent

## Unit Circle
Circle with radius 1 centered at origin
- sin(θ) = y-coordinate
- cos(θ) = x-coordinate
- tan(θ) = sin(θ)/cos(θ)

## Special Angles

### 30° (π/6)
- sin(30°) = 1/2
- cos(30°) = √3/2
- tan(30°) = 1/√3

### 45° (π/4)
- sin(45°) = √2/2
- cos(45°) = √2/2
- tan(45°) = 1

### 60° (π/3)
- sin(60°) = √3/2
- cos(60°) = 1/2
- tan(60°) = √3

## Fundamental Identities

### Pythagorean Identity
sin²(θ) + cos²(θ) = 1

### Reciprocal Identities
- csc(θ) = 1/sin(θ)
- sec(θ) = 1/cos(θ)
- cot(θ) = 1/tan(θ)

## Applications
1. Wave motion and oscillations
2. Engineering and physics
3. Navigation and surveying
4. Signal processing
                    ''',
                    'summary': 'Foundation of trigonometry including basic functions, special angles, and fundamental identities.',
                    'keyPoints': ['SOH-CAH-TOA for right triangles', 'Unit circle defines trig functions', 'Pythagorean identity is fundamental']
                }
            }
        }

    def generate(self, context: str, topic_name: str = "", num_notes: int = 5) -> List[Dict[str, Any]]:
        """Generate comprehensive mathematical notes based on context"""
        
        # Analyze the mathematical content in the context
        math_content = self._analyze_mathematical_content(context)
        
        # Determine note distribution based on content
        note_distribution = self._determine_note_distribution(math_content, num_notes)
        
        generated_notes = []
        
        for math_topic, count in note_distribution.items():
            if count > 0:
                notes = self._generate_notes_by_topic(
                    math_topic, count, context, topic_name, math_content
                )
                generated_notes.extend(notes)
        
        # If we don't have enough notes, fill with general math notes
        if len(generated_notes) < num_notes:
            remaining = num_notes - len(generated_notes)
            general_notes = self._generate_general_math_notes(
                context, topic_name, remaining, math_content
            )
            generated_notes.extend(general_notes)
        
        return generated_notes[:num_notes]

    def _analyze_mathematical_content(self, context: str) -> Dict[str, Any]:
        """Analyze the context to identify mathematical topics and content"""
        analysis = {
            'formulas': [],
            'theorems': [],
            'definitions': [],
            'examples': [],
            'topics': [],
            'complexity_level': 'intermediate'
        }
        
        # Extract mathematical formulas and expressions
        formula_patterns = [
            r'\[MATH\]\s*(.*?)\s*\[/MATH\]',
            r'[a-zA-Z]\s*=\s*[^=\n]{1,100}',
            r'd[a-zA-Z]/d[a-zA-Z]',
            r'∫.*?d[a-zA-Z]',
            r'[a-zA-Z]\^[0-9\-\+\(\)]+',
            r'[a-zA-Z]\([a-zA-Z,\s\^0-9]*\)',
            r'√\([^)]+\)',
            r'P\([^)]+\)',
            r'σ[²₂]?',
            r'μ'
        ]
        
        for pattern in formula_patterns:
            matches = re.findall(pattern, context, re.IGNORECASE)
            analysis['formulas'].extend(matches)
        
        # Extract definitions
        def_patterns = [
            r'[Dd]efinition[:\.]?\s*(.*?)(?=\n\n|\n[A-Z]|$)',
            r'\[DEFINITION\]\s*(.*?)\s*\[/DEFINITION\]',
            r'[Tt]heorem[:\.]?\s*(.*?)(?=\n\n|\n[A-Z]|$)',
            r'[Ll]emma[:\.]?\s*(.*?)(?=\n\n|\n[A-Z]|$)'
        ]
        
        for pattern in def_patterns:
            matches = re.findall(pattern, context, re.DOTALL)
            analysis['definitions'].extend([match.strip() for match in matches])
        
        # Identify mathematical concepts
        concepts = {
            'calculus': ['derivative', 'integral', 'limit', 'calculus', 'differentiation', 'integration'],
            'algebra': ['equation', 'function', 'algebra', 'polynomial', 'quadratic', 'exponential', 'logarithm'],
            'statistics': ['probability', 'statistics', 'mean', 'median', 'variance', 'distribution', 'correlation'],
            'trigonometry': ['trigonometric', 'sine', 'cosine', 'tangent', 'angle', 'triangle'],
            'geometry': ['geometry', 'area', 'volume', 'perimeter', 'circle', 'triangle', 'polygon']
        }
        
        for topic, keywords in concepts.items():
            if any(re.search(rf'\b{keyword}\b', context, re.IGNORECASE) for keyword in keywords):
                analysis['topics'].append(topic)
        
        return analysis

    def _determine_note_distribution(self, math_content: Dict[str, Any], total_notes: int) -> Dict[str, int]:
        """Determine how to distribute notes across mathematical topics"""
        topics = math_content['topics']
        
        if not topics:
            return {'general': total_notes}
        
        distribution = {}
        notes_per_topic = max(1, total_notes // len(topics))
        
        for topic in topics:
            distribution[topic] = notes_per_topic
        
        # Adjust for remainder
        remaining = total_notes - sum(distribution.values())
        if remaining > 0 and distribution:
            primary_topic = topics[0]
            distribution[primary_topic] += remaining
        
        return distribution

    def _generate_notes_by_topic(self, topic: str, count: int, context: str, topic_name: str, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate notes for a specific mathematical topic"""
        
        # Try AI generation first
        prompt = self._create_notes_prompt(topic, count, context, topic_name, math_content)
        
        try:
            response = self.openai_client.generate_cheap_content(
                prompt, 
                model="gpt-3.5-turbo", 
                max_tokens=3000, 
                temperature=0.1
            )
            
            notes = self.json_parser.parse_ai_response(response, content_type="notes")
            
            if notes and len(notes) > 0:
                return self._format_notes(notes[:count], topic)
                
        except Exception as e:
            self.logger.error(f"Error generating {topic} notes: {e}")
        
        # Fallback to template-based generation
        return self._generate_template_notes(topic, count, math_content)

    def _create_notes_prompt(self, topic: str, count: int, context: str, topic_name: str, math_content: Dict[str, Any]) -> str:
        """Create a specialized prompt for mathematical notes"""
        
        relevant_formulas = math_content.get('formulas', [])[:5]
        relevant_definitions = math_content.get('definitions', [])[:3]
        
        prompt = f"""
        Create {count} comprehensive mathematical notes for {topic_name} ({topic} topic).
        
        REQUIREMENTS:
        1. Generate EXACTLY {count} detailed notes
        2. Include mathematical formulas, definitions, and examples
        3. Structure each note with clear sections
        4. Focus on {topic} concepts and applications
        5. Return ONLY valid JSON array
        
        CONTENT TO INCLUDE:
        Topic: {topic_name}
        Key formulas: {', '.join(relevant_formulas)}
        Definitions: {'. '.join(relevant_definitions)}
        
        Source material:
        {context[:2000]}
        
        JSON FORMAT:
        [
          {{
            "noteId": "note_001",
            "title": "Specific Mathematical Concept",
            "content": "# Main Topic\\n\\n## Definition\\nClear definition...\\n\\n## Key Formulas\\n- Formula 1: explanation\\n- Formula 2: explanation\\n\\n## Examples\\n1. Example problem\\n2. Solution steps\\n\\n## Applications\\n- Real-world use 1\\n- Real-world use 2",
            "summary": "Brief summary of key points",
            "keyPoints": ["Point 1", "Point 2", "Point 3"],
            "difficulty": "medium",
            "estimatedReadTime": 5,
            "tags": ["{topic}", "mathematics"],
            "prerequisites": ["prerequisite concepts"],
            "nextTopics": ["related advanced topics"]
          }}
        ]
        """
        
        if topic == 'calculus':
            prompt += "\nFocus on derivatives, integrals, limits, and their geometric interpretations."
        elif topic == 'algebra':
            prompt += "\nFocus on equations, functions, polynomials, and algebraic structures."
        elif topic == 'statistics':
            prompt += "\nFocus on probability, distributions, hypothesis testing, and data analysis."
        elif topic == 'trigonometry':
            prompt += "\nFocus on trigonometric functions, identities, and geometric applications."
        elif topic == 'geometry':
            prompt += "\nFocus on shapes, measurements, proofs, and spatial relationships."
        
        return prompt

    def _generate_template_notes(self, topic: str, count: int, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate notes using predefined templates"""
        notes = []
        
        if topic in self.math_notes_templates:
            subtopics = self.math_notes_templates[topic]
            
            # Convert templates to notes format
            for i, (subtopic_key, template) in enumerate(subtopics.items()):
                if i >= count:
                    break
                    
                notes.append({
                    "noteId": f"{topic}_{subtopic_key}",
                    "title": template["title"],
                    "content": template["content"].strip(),
                    "summary": template["summary"],
                    "keyPoints": template["keyPoints"],
                    "difficulty": "medium",
                    "estimatedReadTime": 8,
                    "tags": [topic, "mathematics", subtopic_key],
                    "prerequisites": ["basic algebra"],
                    "nextTopics": [f"advanced {topic}"]
                })
        
        # Fill remaining with general notes if needed
        while len(notes) < count:
            notes.extend(self._generate_general_template_notes(count - len(notes), topic))
        
        return notes[:count]

    def _generate_general_math_notes(self, context: str, topic_name: str, count: int, math_content: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate general mathematical notes"""
        
        prompt = f"""
        Create {count} comprehensive mathematical notes for {topic_name}.
        
        Base the notes on this content:
        {context[:1500]}
        
        Create notes that cover:
        - Mathematical definitions and concepts
        - Key formulas and their applications
        - Problem-solving techniques
        - Real-world applications
        
        Return ONLY valid JSON array:
        [
          {{
            "noteId": "general_001",
            "title": "Mathematical Concept Title",
            "content": "# Topic\\n\\nDetailed content with formulas and examples...",
            "summary": "Brief summary",
            "keyPoints": ["Key point 1", "Key point 2"],
            "difficulty": "medium",
            "estimatedReadTime": 6,
            "tags": ["mathematics"],
            "prerequisites": ["basic concepts"],
            "nextTopics": ["advanced topics"]
          }}
        ]
        """
        
        try:
            response = self.openai_client.generate_cheap_content(
                prompt, 
                model="gpt-3.5-turbo", 
                max_tokens=2500, 
                temperature=0.2
            )
            
            notes = self.json_parser.parse_ai_response(response, content_type="notes")
            
            if notes and len(notes) > 0:
                return self._format_notes(notes[:count], "general")
                
        except Exception as e:
            self.logger.error(f"Error generating general math notes: {e}")
        
        return self._generate_general_template_notes(count, "general")

    def _generate_general_template_notes(self, count: int, topic: str = "mathematics") -> List[Dict[str, Any]]:
        """Generate basic template notes as final fallback"""
        general_templates = [
            {
                "title": "Mathematical Problem Solving",
                "content": '''
# Mathematical Problem Solving

## General Strategy
1. **Understand the Problem**
   - Read carefully and identify what is given
   - Determine what needs to be found

2. **Plan the Solution**
   - Choose appropriate mathematical tools
   - Break complex problems into simpler parts

3. **Execute the Plan**
   - Apply mathematical techniques systematically
   - Show all work clearly

4. **Check the Solution**
   - Verify the answer makes sense
   - Check calculations and reasoning

## Common Techniques
- Drawing diagrams or graphs
- Working backwards
- Using formulas and equations
- Pattern recognition
- Logical reasoning
                ''',
                "summary": "Essential problem-solving strategies for mathematical challenges.",
                "keyPoints": ["Understand before solving", "Plan your approach", "Check your work"]
            },
            {
                "title": "Mathematical Communication",
                "content": '''
# Mathematical Communication

## Writing Mathematical Solutions
- Use clear, logical steps
- Show all calculations
- Explain reasoning
- Use proper mathematical notation

## Mathematical Notation
- Variables: x, y, z for unknowns
- Operations: +, -, ×, ÷
- Equality: =
- Inequalities: <, >, ≤, ≥

## Proof Techniques
1. **Direct Proof**
   - Start with given information
   - Use logical steps to reach conclusion

2. **Proof by Contradiction**
   - Assume the opposite
   - Show this leads to a contradiction

## Applications
Mathematical communication skills are essential for:
- Academic success
- Professional development
- Clear thinking and reasoning
                ''',
                "summary": "Guidelines for clear mathematical communication and proof writing.",
                "keyPoints": ["Clear notation is essential", "Show logical steps", "Explain reasoning"]
            }
        ]
        
        notes = []
        for i in range(count):
            template = general_templates[i % len(general_templates)]
            notes.append({
                "noteId": f"{topic}_{i+1:03d}",
                "title": template["title"],
                "content": template["content"].strip(),
                "summary": template["summary"],
                "keyPoints": template["keyPoints"],
                "difficulty": "medium",
                "estimatedReadTime": 7,
                "tags": [topic, "mathematics", "general"],
                "prerequisites": ["basic mathematics"],
                "nextTopics": ["advanced topics"]
            })
        
        return notes

    def _format_notes(self, notes: List[Dict[str, Any]], topic: str) -> List[Dict[str, Any]]:
        """Format notes to ensure proper structure"""
        formatted_notes = []
        
        for i, note in enumerate(notes):
            formatted_note = {
                "noteId": note.get("noteId", f"{topic}_{i+1:03d}"),
                "title": note.get("title", f"{topic.title()} Concepts"),
                "content": note.get("content", "Mathematical content"),
                "summary": note.get("summary", "Summary of mathematical concepts"),
                "keyPoints": note.get("keyPoints", [f"{topic} concepts"]),
                "difficulty": note.get("difficulty", "medium"),
                "estimatedReadTime": note.get("estimatedReadTime", 6),
                "tags": note.get("tags", [topic, "mathematics"]),
                "prerequisites": note.get("prerequisites", ["basic mathematics"]),
                "nextTopics": note.get("nextTopics", [f"advanced {topic}"])
            }
            formatted_notes.append(formatted_note)
        
        return formatted_notes