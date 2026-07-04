from app.core.openai_client import OpenAIClient
import json
import re

class NotesGenerator:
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
        
    def generate(self, context, topic_name="", note_type="topic_wise"):
        """
        Generate comprehensive study notes from curriculum content
        """
        if note_type == "topic_wise":
            length = "1200-2000 words"
            focus = "Extract and organize all key information about this specific topic from the curriculum"
        else:  # unit_wise
            length = "2500-4000 words"
            focus = "Cover all topics within the unit with connections and comprehensive coverage"
        
        # Detect subject type to tailor notes
        detected_subject = self._detect_subject_type(context, topic_name)
        
        # Subject-specific configurations
        if detected_subject == 'math':
            educator_type = "ELITE MATHEMATICS educator"
            focus_instruction = """
🔢 MATHEMATICS NOTES FOCUS - THIS IS CRITICAL:
- 50% WORKED EXAMPLES with full calculations (students learn by DOING math, not reading about it)
- 25% FORMULAS & TECHNIQUES (clear formulas, when to use, how to apply)
- 15% PROBLEM-SOLVING STRATEGIES (exam shortcuts, common patterns)
- 10% BRIEF concept explanations (keep theory minimal, focus on application)
- EVERY section should include numerical examples with complete solutions
- Students need PRACTICE PROBLEMS and SOLUTIONS, not lengthy theory!
- Mirror exam paper style - calculation-heavy, solution-focused"""
            
            section_structure = """
✓ **Quick Concept Overview (200 words)** - Brief explanation of what the topic is
✓ **Essential Formulas (300 words)** - All formulas, when to use, with small examples
✓ **Worked Examples - MAIN FOCUS (800-1000 words)** - 5-7 complete problems with step-by-step solutions
✓ **Exam Tips & Shortcuts (200 words)** - Quick techniques, common mistakes
✓ **Practice Problems (200 words)** - 3-5 problems for students to try"""

        elif detected_subject == 'physics':
            educator_type = "ELITE PHYSICS educator"
            focus_instruction = """
🔬 PHYSICS NOTES FOCUS - THIS IS CRITICAL:
- 45% SCENARIO-BASED EXAMPLES (real-world physics problems with calculations)
- 25% FORMULAS & APPLICATIONS (when to use, how to apply to scenarios)
- 20% CONCEPTUAL UNDERSTANDING (physical principles explained practically)
- 10% EXAM STRATEGIES (problem-solving approaches)
- EVERY section should include real scenarios with numerical calculations
- Students need to SEE how physics applies to real situations with numbers!
- Focus on calculation examples from mechanics, electricity, waves, etc."""
            
            section_structure = """
✓ **Physical Principles (300 words)** - Core concepts explained with real-world examples
✓ **Key Formulas & When to Use (300 words)** - Formulas with scenario contexts
✓ **Worked Scenarios - MAIN FOCUS (800 words)** - 4-6 real-world problems with calculations
✓ **Exam Problem-Solving (200 words)** - How to approach different problem types
✓ **Quick Reference (200 words)** - Formula sheet, common values, tips"""

        elif detected_subject == 'chemistry':
            educator_type = "ELITE CHEMISTRY educator"
            focus_instruction = """
🧪 CHEMISTRY NOTES FOCUS - THIS IS CRITICAL:
- 40% REACTION EXAMPLES (balanced equations, stoichiometry calculations)
- 30% CHEMICAL CALCULATIONS (moles, concentrations, yields with numbers)
- 20% KEY CONCEPTS (reaction types, trends, principles)
- 10% EXAM TIPS (common calculations, mistakes to avoid)
- EVERY section should include chemical equations and quantitative examples
- Students need EQUATION PRACTICE and CALCULATIONS, not just reading!
- Focus on balancing, stoichiometry, equilibrium calculations"""
            
            section_structure = """
✓ **Core Chemistry Concepts (250 words)** - Key principles and patterns
✓ **Important Reactions & Equations (350 words)** - Common reactions with examples
✓ **Worked Calculations - MAIN FOCUS (700 words)** - 5-6 quantitative problems solved
✓ **Chemical Problem-Solving (250 words)** - Calculation strategies, units, conversions
✓ **Quick Reference (200 words)** - Formula list, atomic masses, key equations"""

        else:  # Other subjects
            educator_type = "ELITE educator"
            focus_instruction = """
📚 COMPREHENSIVE NOTES FOCUS:
- 35% DETAILED EXPLANATIONS of key concepts
- 30% EXAMPLES & APPLICATIONS with concrete scenarios
- 20% CONNECTIONS & ANALYSIS (how concepts relate)
- 15% EXAM PREPARATION strategies and tips
- Balance conceptual understanding with practical application"""
            
            section_structure = """
✓ **Introduction & Context (250 words)** - Why topic matters, real applications
✓ **Core Concepts (600 words)** - Deep explanations with examples
✓ **Applications & Examples (500 words)** - Concrete scenarios and case studies
✓ **Exam Strategy (200 words)** - Tips, common questions, approaches
✓ **Summary & Review (200 words)** - Key takeaways, connections"""
            
        prompt = f"""You are an {educator_type} creating EXAM-FOCUSED study notes for "{topic_name}".

🎯 MISSION: Create notes that will help students MASTER {topic_name} and ACE their exams!

{focus_instruction}

QUALITY STANDARDS (MANDATORY):
1. SUBJECT-APPROPRIATE - Follow the focus instructions above for {detected_subject.upper()}!
2. EXAMPLE-HEAVY - Include many worked examples with complete numerical solutions
3. EXAM-FOCUSED - Mirror exam question styles and difficulty levels
4. PRACTICAL & USEFUL - Students should learn by seeing HOW to solve problems
5. USE YOUR EXPERTISE - Add insights beyond curriculum using your expert knowledge
6. STUDY EXAM PAPERS - Mirror the style and approach of provided exam papers

CURRICULUM CONTEXT (Use as foundation + check exam papers for style):
{context}

📚 CREATE {length} NOTES WITH THIS STRUCTURE:
{section_structure}

📚 RAG SYSTEM - HOW TO USE BOOK/TEXTBOOK CONTENT:
The context contains EXAMPLES and EXPLANATIONS from textbooks and study materials.
- **USE AS FOUNDATION** - Study how textbooks explain concepts and structure content
- **ADD VALUE** - Don't just copy textbook explanations, make them BETTER and clearer
- **USE BOOK EXAMPLES AS TEMPLATES** - See their worked examples, then create NEW ones with DIFFERENT numbers
- **EXTRACT KEY INSIGHTS** - Find the core concepts textbooks teach, present them clearly
- **CREATE NEW PROBLEMS** - Study textbook problem types, generate NEW practice problems
- **11TH GRADE LEVEL** - Match textbook difficulty and explanation style
- **RANDOMIZE VALUES** - When creating examples, use DIFFERENT numbers than textbooks

⚡ HOW TO USE BOOK CONTENT CORRECTLY:
- Book explains derivative rules → You explain same rules but with ADDITIONAL clarity and examples
- Book shows: "Differentiate y=3^x" → You create: "Differentiate y=5^(2x)" [NEW example]
- Book has 2 examples → You create 4-5 examples with VARIED difficulty
- Book explains theory → You add exam tips and common mistakes

⚠️ CRITICAL REQUIREMENTS:
- MANY WORKED EXAMPLES with complete step-by-step solutions (inspired by but NOT copied from books)
- SPECIFIC NUMBERS in all examples (DIFFERENT from textbook examples)
- CLEAR CALCULATIONS showing every step
- MINIMAL unnecessary theory (theory should support problem-solving)
- EXAM-RELEVANT content (what students actually need for tests)
- NEW PRACTICE PROBLEMS created using book examples as templates

✓ **Exam Strategy & Tips (200-300 words)**
  - Common exam question patterns for this topic
  - Time-saving techniques and shortcuts
  - What examiners look for in answers
  - Common traps and how to avoid them
  - Quick checks to verify answers

✓ **Summary & Practice (200-300 words)**
  - Key takeaways (5-7 bullet points)
  - Essential formulas to memorize
  - Self-check questions
  - Links to related topics
  - Next steps for mastery

JSON FORMAT (return EXACTLY this):
{{
  "noteTitle": "{topic_name} - Complete Exam-Focused Guide",
  "noteType": "{note_type}",
  "content": "# {topic_name}\\n\\n## Why This Topic Matters\\n[Exam relevance, real applications]\\n\\n## Core Concepts\\n[Deep explanations]\\n\\n## Essential Formulas\\n[All formulas with usage]\\n\\n## Worked Examples\\n[Multiple detailed examples]\\n\\n## Exam Tips & Strategies\\n[Strategic insights]\\n\\n## Summary\\n[Key takeaways]",
  "sections": [
    {{
      "sectionTitle": "Introduction: Why {topic_name} Matters",
      "sectionContent": "[Exam importance, real-world relevance, prerequisites, learning goals]",
      "order": 1,
      "wordCount": 250,
      "keyPoints": ["Exam relevance", "Real applications", "Prerequisites", "Learning outcomes"]
    }},
    {{
      "sectionTitle": "Core Concepts and Deep Understanding",
      "sectionContent": "[Fundamental ideas explained deeply with examples and mental models]",
      "order": 2,
      "wordCount": 600,
      "keyPoints": ["Key definitions", "Mathematical principles", "Intuitive understanding", "Common misconceptions"]
    }},
    {{
      "sectionTitle": "Essential Formulas and Techniques",
      "sectionContent": "[All formulas, when to use them, derivations, memory aids]",
      "order": 3,
      "wordCount": 500,
      "keyPoints": ["Critical formulas", "Application conditions", "Special cases", "Memory techniques"]
    }},
    {{
      "sectionTitle": "Worked Examples and Problem-Solving",
      "sectionContent": "[3-5 complete examples at different difficulty levels with full solutions]",
      "order": 4,
      "wordCount": 700,
      "keyPoints": ["Easy examples", "Medium challenges", "Hard problems", "Alternative methods"]
    }},
    {{
      "sectionTitle": "Exam Strategy and Common Mistakes",
      "sectionContent": "[Exam tips, frequent question types, errors to avoid, time-savers]",
      "order": 5,
      "wordCount": 250,
      "keyPoints": ["Exam patterns", "Common traps", "Quick checks", "Time management"]
    }},
    {{
      "sectionTitle": "Summary and Next Steps",
      "sectionContent": "[Key takeaways, essential formulas, self-check, related topics]",
      "order": 6,
      "wordCount": 200,
      "keyPoints": ["Main ideas", "Must-know formulas", "Practice suggestions", "Related topics"]
    }}
  ],
  "keyPoints": ["[6-8 essential points that students MUST know for exams]"],
  "relatedTopics": ["[Connected topics that build on this knowledge]"],
  "commonMistakes": ["[3-5 frequent errors students make with this topic]"],
  "examTips": ["[3-5 specific exam strategies for {topic_name}]"],
  "wordCount": 2500,
  "readingTime": 12,
  "difficultyLevel": "medium",
  "prerequisites": ["[What students need to know before learning this]"],
  "learningObjectives": ["[Specific skills students will gain]"]
}}

🚀 CREATE EXAM-FOCUSED, COMPREHENSIVE, STUDENT-HELPFUL NOTES NOW:"""
        

        try:
            # FIX: Increase temperature from 0.1 to 0.6 for more dynamic, engaging notes
            # Lower temperature caused formulaic, repetitive note structures
            # ALSO: Increase max_tokens from 2000 to 3500 for more comprehensive content
            response = self.openai_client.generate_cheap_content(prompt, model="gpt-3.5-turbo", max_tokens=3500, temperature=0.6)
            print(f"Notes AI Response: {response[:200]}...")
            notes_data = self.json_parser.parse_ai_response(response, content_type="notes")
            if not notes_data:
                notes_data = self.json_parser.create_fallback_notes(topic_name)
            return notes_data
        except Exception as e:
            print(f"Notes generation failed: {e}")
            return self.json_parser.create_fallback_notes(topic_name)
    
    def _sanitize_and_parse_notes_json(self, response_text):
        """Robust JSON sanitization specifically for notes data"""
        # Step 1: Remove all control characters and problematic chars
        sanitized = re.sub(r'[\x00-\x1f\x7f-\x9f]', ' ', response_text)
        
        # Step 2: Find JSON object boundaries
        start_idx = sanitized.find('{')
        end_idx = sanitized.rfind('}')
        
        if start_idx == -1 or end_idx == -1 or end_idx <= start_idx:
            # Try to extract notes content manually
            return self._extract_notes_manually(response_text)
        
        # Extract just the JSON object
        json_str = sanitized[start_idx:end_idx + 1]
        
        # Step 3: Aggressive content cleaning for notes
        # Remove problematic newlines within strings
        lines = json_str.split('\n')
        cleaned_lines = []
        in_content_section = False
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check if we're in a content section (has lots of text)
            if '"content":' in line or in_content_section:
                in_content_section = True
                # Replace newlines in content with \\n
                if line.endswith(',') or line.endswith('}'):
                    in_content_section = False
                
                # Clean the line for JSON compliance
                line = line.replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')
            
            # Check for balanced quotes
            temp_line = line.replace('\\"', '')  # Remove escaped quotes
            quote_count = temp_line.count('"')
            
            if quote_count % 2 == 0:  # Even quotes are good
                cleaned_lines.append(line)
        
        json_str = '\n'.join(cleaned_lines)
        
        # Step 4: Fix JSON syntax issues
        json_str = re.sub(r',\s*}', '}', json_str)  # Remove trailing commas
        json_str = re.sub(r',\s*]', ']', json_str)
        
        # Step 5: Try to parse
        try:
            return json.loads(json_str)
        except Exception:
            return self._extract_notes_manually(response_text)
    
    def _extract_notes_manually(self, response_text):
        """Extract notes content manually when JSON parsing fails"""
        # Try to find title and content patterns
        title_match = re.search(r'"noteTitle":\s*"([^"]+)"', response_text)
        content_match = re.search(r'"content":\s*"([^"]+)"', response_text, re.DOTALL)
        
        title = title_match.group(1) if title_match else "Study Notes"
        content = content_match.group(1) if content_match else "Comprehensive study content for this topic."
        
        return {
            "noteTitle": title,
            "noteType": "topic_wise",
            "content": content,
            "sections": [
                {
                    "sectionTitle": "Main Content",
                    "sectionContent": content
                }
            ]
        }
    
    def _get_fallback_notes(self, topic_name):
        """Generate fallback notes when AI generation fails"""
        return f"""# {topic_name} - Comprehensive Study Notes

## Introduction
{topic_name} is a fundamental concept in mathematics that requires systematic understanding and practice. This topic builds upon previous mathematical knowledge and serves as a foundation for more advanced concepts.

## Key Concepts and Definitions

### Basic Principles
- **Definition**: {topic_name} involves the systematic study and application of mathematical principles
- **Core Components**: Understanding the fundamental elements and their relationships
- **Mathematical Foundation**: Built upon established mathematical theories and practices

### Important Properties
- Consistency with mathematical axioms
- Logical progression from basic to advanced concepts
- Practical applications in problem-solving

## Learning Objectives
By studying {topic_name}, students should be able to:

1. **Understand** the fundamental concepts and definitions
2. **Apply** the principles to solve mathematical problems
3. **Analyze** complex scenarios using learned concepts
4. **Evaluate** different approaches to problem-solving
5. **Create** solutions for real-world applications

## Study Strategies

### Recommended Approach
1. **Review Prerequisites**: Ensure solid understanding of foundational concepts
2. **Study Theory**: Read and understand the theoretical framework
3. **Work Examples**: Practice with guided examples and solutions
4. **Solve Problems**: Attempt various problem types independently
5. **Apply Knowledge**: Look for real-world applications

### Common Pitfalls to Avoid
- Rushing through fundamental concepts
- Not practicing enough varied examples
- Ignoring the connection to previous topics
- Focusing on memorization over understanding

## Practice and Application

### Problem-Solving Steps
1. **Identify** what is being asked
2. **Plan** your approach using known principles
3. **Execute** the solution systematically
4. **Verify** your answer makes sense
5. **Reflect** on the method used

### Real-World Applications
{topic_name} has practical applications in:
- Engineering and technology
- Scientific research and analysis
- Financial modeling and economics
- Data analysis and statistics

## Summary
{topic_name} is an essential mathematical concept that requires both theoretical understanding and practical application. Success in this topic comes from consistent study, regular practice, and connecting new concepts to previously learned material.

## Additional Resources
- Review textbook chapters on {topic_name}
- Practice with additional problem sets
- Seek help from instructors when needed
- Form study groups with classmates
- Use online resources for additional examples

---
*Note: This study guide provides a foundation for understanding {topic_name}. Supplement with curriculum materials and practice exercises for comprehensive learning.*"""
        
        try:
            response = self.openai_client.generate_content(prompt, max_tokens=3072)
            return json.loads(response)
        except Exception as e:
            print(f"Error generating notes: {e}")
            return {}