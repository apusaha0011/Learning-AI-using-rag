"""
Enhanced Notes Generator with Subject-Aware Intelligence
Generates comprehensive, exam-focused study notes
"""
from app.core.openai_client import OpenAIClient
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


class EnhancedNotesGenerator:
    def __init__(self):
        self.openai_client = OpenAIClient()
        from app.utils.robust_json_parser import RobustJSONParser
        self.json_parser = RobustJSONParser()
    
    def _detect_subject_type(self, context: str, topic_name: str) -> str:
        """Detect subject type"""
        combined = f"{context} {topic_name}".lower()
        
        math_keywords = ['calculus', 'algebra', 'function', 'derivative', 'integral']
        physics_keywords = ['force', 'motion', 'energy', 'velocity', 'acceleration']
        chemistry_keywords = ['molecule', 'atom', 'reaction', 'compound', 'element']
        biology_keywords = ['cell', 'dna', 'organism', 'evolution', 'species']
        
        math_score = sum(1 for kw in math_keywords if kw in combined)
        physics_score = sum(1 for kw in physics_keywords if kw in combined)
        chemistry_score = sum(1 for kw in chemistry_keywords if kw in combined)
        biology_score = sum(1 for kw in biology_keywords if kw in combined)
        
        scores = {'math': math_score, 'physics': physics_score,
                 'chemistry': chemistry_score, 'biology': biology_score}
        max_score = max(scores.values())
        
        if max_score >= 2:
            return max(scores, key=scores.get)
        return 'other'
    
    def _get_subject_config(self, subject_type: str) -> Dict[str, Any]:
        """Get subject-specific notes configuration"""
        configs = {
            'math': {
                'educator_type': "ELITE MATHEMATICS educator",
                'focus': """
🔢 MATHEMATICS NOTES FOCUS:
- 50% WORKED EXAMPLES (Complete solutions to actual problems)
- 25% FORMULAS & TECHNIQUES (When to use, how to apply)
- 15% PROBLEM-SOLVING STRATEGIES (Exam shortcuts, common patterns)
- 10% CONCEPT EXPLANATIONS (Brief theory only)
Students learn math by DOING, not reading theory!
""",
                'structure': """
1. **Quick Concept Overview** (200 words) - What is this topic?
2. **Essential Formulas** (300 words) - All formulas with when/how to use
3. **Worked Examples - MAIN SECTION** (800-1000 words) - 5-7 complete problems with step-by-step solutions
4. **Exam Tips & Common Mistakes** (200 words) - Shortcuts, what to avoid
5. **Practice Problems** (200 words) - 3-5 problems for students to try
"""
            },
            'physics': {
                'educator_type': "ELITE PHYSICS educator",
                'focus': """
🔬 PHYSICS NOTES FOCUS:
- 45% SCENARIO-BASED EXAMPLES (Real physics problems)
- 25% FORMULAS & APPLICATIONS (When to use which formula)
- 20% PHYSICAL PRINCIPLES (Concepts explained practically)
- 10% EXAM STRATEGIES
""",
                'structure': """
1. **Physical Principles** (300 words) - Core concepts with real examples
2. **Key Formulas & When to Use** (300 words) - Formula guide
3. **Worked Scenarios - MAIN SECTION** (800 words) - 4-6 real problems solved
4. **Exam Problem-Solving** (200 words) - How to approach different types
5. **Quick Reference** (200 words) - Formula sheet, common values
"""
            },
            'chemistry': {
                'educator_type': "ELITE CHEMISTRY educator",
                'focus': """
🧪 CHEMISTRY NOTES FOCUS:
- 40% REACTION EXAMPLES (Balanced equations, mechanisms)
- 30% CHEMICAL CALCULATIONS (Stoichiometry with numbers)
- 20% KEY CONCEPTS (Reaction types, trends)
- 10% EXAM TIPS
""",
                'structure': """
1. **Core Chemistry Concepts** (250 words)
2. **Important Reactions & Equations** (350 words)
3. **Worked Calculations - MAIN SECTION** (700 words) - 5-6 quantitative problems
4. **Chemical Problem-Solving** (250 words) - Strategies, units
5. **Quick Reference** (200 words) - Formulas, atomic masses
"""
            },
            'biology': {
                'educator_type': "ELITE BIOLOGY educator",
                'focus': """
🧬 BIOLOGY NOTES FOCUS:
- 40% PROCESSES & MECHANISMS
- 30% EXAMPLES & APPLICATIONS
- 20% KEY CONCEPTS & RELATIONSHIPS
- 10% DIAGRAMS & SUMMARIES
""",
                'structure': """
1. **Introduction & Context** (250 words)
2. **Core Processes** (600 words)
3. **Examples & Applications** (500 words)
4. **Key Relationships** (250 words)
5. **Summary & Diagrams** (200 words)
"""
            },
            'other': {
                'educator_type': "ELITE educator",
                'focus': """
📚 COMPREHENSIVE NOTES FOCUS:
- 40% DETAILED EXPLANATIONS
- 30% EXAMPLES & APPLICATIONS
- 20% ANALYSIS & CONNECTIONS
- 10% EXAM TIPS
""",
                'structure': """
1. **Introduction** (250 words)
2. **Core Concepts** (600 words)
3. **Examples & Applications** (500 words)
4. **Exam Strategy** (200 words)
5. **Summary** (200 words)
"""
            }
        }
        return configs.get(subject_type, configs['other'])
    
    def generate(self, context: str, topic_name: str = "", note_type: str = "topic_wise"):
        """Generate comprehensive, subject-aware study notes"""
        detected_subject = self._detect_subject_type(context, topic_name)
        config = self._get_subject_config(detected_subject)
        
        if note_type == "topic_wise":
            length = "1500-2000 words"
        else:
            length = "2500-4000 words"
        
        prompt = f"""You are an {config['educator_type']} creating EXAM-FOCUSED study notes for "{topic_name}".

🎯 MISSION: Create notes that help students MASTER {topic_name} and ACE exams!

{config['focus']}

📚 CURRICULUM CONTEXT (Use as foundation):
{context[:4000]}

📝 NOTE STRUCTURE ({length}):
{config['structure']}

⚡ QUALITY STANDARDS:
1. **EXAMPLE-HEAVY** - Show complete worked solutions
2. **EXAM-FOCUSED** - Mirror real exam question styles
3. **PRACTICAL** - Students should learn HOW to solve
4. **COMPREHENSIVE** - Cover all key aspects
5. **WELL-ORGANIZED** - Clear sections with headings

🎯 IMPORTANT REMINDERS:
- Include SPECIFIC numerical examples with complete solutions
- Show ALL working/steps in calculations
- Explain WHY each step is taken
- Include common mistakes to avoid
- Add exam tips and shortcuts
- Use proper mathematical/scientific notation
- Make it USEFUL for exam preparation

CREATE COMPREHENSIVE STUDY NOTES NOW:"""
        
        try:
            response = self.openai_client.generate_cheap_content(
                prompt, model="gpt-3.5-turbo", max_tokens=3000, temperature=0.7
            )
            
            if not response:
                return self._create_fallback_notes(topic_name)
            
            logger.info(f"Generated notes for {topic_name}: {len(response)} characters")
            return response
            
        except Exception as e:
            logger.error(f"Notes generation failed: {e}")
            return self._create_fallback_notes(topic_name)
    
    def _create_fallback_notes(self, topic_name: str) -> str:
        """Create basic fallback notes"""
        return f"""# {topic_name} - Study Notes

## Overview
{topic_name} is an important topic that requires understanding of key concepts and practical application.

## Key Concepts
- Fundamental principles of {topic_name}
- Core formulas and methods
- Applications and examples

## Important Formulas
Refer to your textbook for specific formulas related to {topic_name}.

## Practice
Work through examples in your textbook and past exam papers.

## Exam Tips
- Review all key formulas
- Practice problem-solving
- Understand conceptual foundations

*Note: These are basic notes. Please supplement with textbook material and class notes.*
"""
