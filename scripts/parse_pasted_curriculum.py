"""Quick parser for pasted curriculum text to extract Unit and Topic structure.

Usage: run in project venv:
& '<venv>\Scripts\python.exe' scripts\parse_pasted_curriculum.py

It reads the pasted curriculum text (hardcoded for now) and writes generated_content/pasted_curriculum_parsed.json
"""
import re
import json
from pathlib import Path

text = r'''
Units 
Unit 1: Surds, algebra, functions and probability 
In Unit 1, students will develop mathematical understandings and skills to solve problems 
relating to: 
• Topic 1: Surds and quadratic functions 
• Topic 2: Binomial expansion and cubic functions 
• Topic 3: Functions and relations 
• Topic 4: Trigonometric functions  
• Topic 5: Probability. 
Working with surds provides techniques that are useful in several areas of mathematics. 
Relationships between variable quantities are reviewed and these are used to introduce the key 
concepts of a function and its graph. The algebraic expansion of powers of a binomial are found 
using the binomial theorem. Quadratic, cubic and reciprocal functions are studied. Graphs of 
relations are introduced. Trigonometric functions, graphs and equations are studied. The study of 
inferential statistics begins in this unit with a review of the fundamentals of probability and the 
introduction of the concepts of conditional probability and independence.  
Unit objectives 
1. Recall mathematical knowledge. 
2. Use mathematical knowledge. 
3. Communicate mathematical knowledge. 
4. Evaluate the reasonableness of solutions. 
5. Justify procedures and decisions. 
6. Solve mathematical problems.  
Mathematical Methods 2025 v1.2 
Page 15 of 48 
Units 
General senior syllabus | October 2024 
Unit 1: Surds, algebra, functions and probability 

Subject matter 
Topic 1: Surds and quadratic functions 
Sub-topic: Surds (4 hours) 
• Understand the concept of a surd as an irrational number represented using a square root or a 
radical sign. 

Topic 2: Binomial expansion and cubic functions 

Topic 3: Functions and relations 

Topic 4: Trigonometric functions 

Topic 5: Probability 

Unit 2: Calculus and further functions 
In Unit 2, students will develop mathematical understandings and skills to solve problems 
relating to: 
• Topic 1: Exponential functions  
• Topic 2: Logarithms and logarithmic functions  
• Topic 3: Introduction to differential calculus  
• Topic 4: Applications of differential calculus  
• Topic 5: Further differentiation.  

Unit 3: Further calculus and introduction to statistics 

Unit 4: Further calculus, trigonometry and statistics 
'''

units = []
lines = [l.strip() for l in text.splitlines()]
current_unit = None
for i,line in enumerate(lines):
    if not line:
        continue
    m = re.match(r'Unit\s*(\d+)\s*[:\-]?\s*(.+)', line, re.IGNORECASE)
    if m:
        if current_unit:
            units.append(current_unit)
        current_unit = {'name': f'Unit {m.group(1)}: {m.group(2).strip()}', 'topics': []}
        continue
    m2 = re.match(r'(?:\u2022|•|\-|\*)?\s*Topic\s*\d+\s*[:\-]?\s*(.+)', line, re.IGNORECASE)
    if m2 and current_unit is not None:
        topic = m2.group(1).strip().rstrip('.')
        current_unit['topics'].append({'name': topic, 'description': ''})

# finalize
if current_unit:
    units.append(current_unit)

out = {'units': units}
Path('generated_content').mkdir(parents=True, exist_ok=True)
Path('generated_content/pasted_curriculum_parsed.json').write_text(json.dumps(out, indent=2, ensure_ascii=False))
print('Wrote generated_content/pasted_curriculum_parsed.json')
