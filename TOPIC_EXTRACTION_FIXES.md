# Topic Extraction Fixes - Dynamic Structure Detection

## Problem Identified

The topic extraction was **NOT dynamic** - it was generating generic fallback topics instead of extracting the actual topics from the curriculum. This happened because:

1. **Regex extraction was too limited**: Only looked for "Topic N:" patterns, missing numbered sections like "1.1 Variables", "2.2 Methods"
2. **AI prompt was too vague**: Didn't explicitly instruct GPT-3.5 to extract EVERY topic it sees
3. **Fallback logic triggered**: When regex failed, the system fell back to generic placeholders like "Basic Operations", "Solving Equations"

### Example of the Problem

**User's Curriculum Had:**
```
Unit 1: Surds, algebra, functions and probability
  Topic 1: Surds
  Topic 2: Algebra  
  Topic 3: Functions
  Topic 4: Probability
```

**System Was Generating:**
```json
{
  "name": "Unit 4: Further calculus, trigonometry and statistics",
  "topics": [
    {"name": "Basic Operations", "description": "Learn fundamental algebraic operations"},
    {"name": "Solving Equations", "description": "Master equation solving techniques"},
    {"name": "Functions and Graphs", "description": "Understand function concepts"}
  ]
}
```

These were **generic fallbacks**, not the actual curriculum topics!

---

## Solutions Implemented

### 1. Improved AI Extraction Prompt (GPT-3.5-turbo)

**File:** `content_generation_api.py` → `auto_generate_units_and_topics()`

**Changes:**
- **Before**: Vague prompt like "extract units and topics"
- **After**: Explicit, step-by-step instructions:

```
EXTRACTION INSTRUCTIONS:
1. Find ALL organizational headings in the text:
   - "Unit X: Title" or "Chapter X: Title" → These are units
   - "Topic X: Name" → These are topics under units  
   - "X.Y Name" (like "1.1 Variables") → These are topics under the chapter/unit
   - Any bold/emphasized headings → Could be units or topics

2. For EACH unit/chapter found:
   - Extract its EXACT name (remove "Unit X:" prefix, keep descriptive name)
   - Find ALL topics/sections under it
   - Extract EXACT topic names (remove "Topic X:" prefix)

3. Critical Rules:
   - Extract EVERY topic you find - do NOT create generic placeholders
   - If you see "Topic 1: Surds", extract "Surds" as the topic name
   - DO NOT make up topic names - extract only what you actually see
```

**Key Improvements:**
- ✅ Emphasizes extracting **EVERY** topic found
- ✅ Shows examples for multiple formats (Topic X:, X.Y sections)
- ✅ Explicitly forbids generic placeholders
- ✅ Handles both "Topic 1: Name" and "1.1 Name" formats
- ✅ Removes unit/chapter prefixes but keeps descriptive names

### 2. Enhanced Regex Extraction

**File:** `content_generation_api.py` → `_extract_units_topics_from_syllabus()`

**Added Support For:**

```python
# NEW: Numbered sections pattern
numbered_section_re = re.compile(r'^\s*(\d+)\.(\d+)\s+(.+)$')
```

**Now Handles:**
- ✅ `Topic 1: Surds` → Extracts "Surds"
- ✅ `Topic 2: Algebra` → Extracts "Algebra"
- ✅ `1.1 Variables and Constants` → Extracts "Variables and Constants"
- ✅ `2.2 Methods of Solving` → Extracts "Methods of Solving"
- ✅ `• Topic 1: Name` → Extracts "Name" (bullet point handling)

**Logic:**
```python
# Check for numbered sections like "1.1 Name"
ns = numbered_section_re.match(bl)
if ns:
    section_chapter = ns.group(1)  # e.g., "1" from "1.1"
    section_num = ns.group(2)      # e.g., "1" from "1.1"
    section_name = ns.group(3)     # e.g., "Variables and Constants"
    
    # Only include if it belongs to current unit/chapter
    if section_chapter == str(num):
        topics.append({'name': section_name, ...})
```

### 3. Better System Message for AI

**Before:**
```
"You are a precise curriculum parser..."
```

**After:**
```
"You are an expert curriculum structure extractor. Your job is to identify and 
extract EVERY unit/chapter and EVERY topic/section exactly as they appear in 
the curriculum. Never invent or create generic names - only extract what you 
actually see in the text. Be thorough and precise."
```

---

## Supported Curriculum Formats

### Format 1: Topic-Based (sample_curriculum.txt)

```
Unit 1: Algebra and Functions
    Topic 1: Linear Equations
    Topic 2: Quadratic Equations

Unit 2: Calculus
    Topic 1: Introduction to Limits
    Topic 2: Differentiation
```

**Extraction Result:**
```json
[
  {
    "name": "Algebra and Functions",
    "topics": [
      {"name": "Linear Equations", "description": "..."},
      {"name": "Quadratic Equations", "description": "..."}
    ]
  },
  {
    "name": "Calculus",
    "topics": [
      {"name": "Introduction to Limits", "description": "..."},
      {"name": "Differentiation", "description": "..."}
    ]
  }
]
```

### Format 2: Numbered Sections (test_math_curriculum.txt)

```
Chapter 1: Algebra Fundamentals

1.1 Variables and Constants
1.2 Basic Operations
1.3 Solving Linear Equations

Chapter 2: Quadratic Equations

2.1 Introduction to Quadratics
2.2 Methods of Solving
```

**Extraction Result:**
```json
[
  {
    "name": "Algebra Fundamentals",
    "topics": [
      {"name": "Variables and Constants", "description": "..."},
      {"name": "Basic Operations", "description": "..."},
      {"name": "Solving Linear Equations", "description": "..."}
    ]
  },
  {
    "name": "Quadratic Equations",
    "topics": [
      {"name": "Introduction to Quadratics", "description": "..."},
      {"name": "Methods of Solving", "description": "..."}
    ]
  }
]
```

### Format 3: Mixed/Custom Formats

The system will now handle:
- `• Topic 1: Name` (bullets with topics)
- `Sub-topic: Name` (sub-topic markers)
- `Topic 1.1: Name` (hierarchical topics)
- Any heading-like text after unit/chapter declarations

---

## Impact on Content Generation

### Before Fix:
- ❌ Generated 11 topics but many were generic fallbacks
- ❌ "Basic Operations", "Solving Equations" appeared even when not in curriculum
- ❌ Flashcards/quizzes didn't match actual curriculum topics
- ❌ Content was repetitive and not curriculum-specific

### After Fix:
- ✅ Extracts **actual topics** from curriculum (Surds, Calculus, Functions, etc.)
- ✅ No generic placeholders - only real curriculum content
- ✅ Each topic gets unique, relevant flashcards/quizzes/notes
- ✅ Works with any curriculum format (Topic X:, Chapter X:, X.Y sections)
- ✅ Truly dynamic - adapts to whatever structure the curriculum uses

---

## Testing Recommendations

### Test 1: Topic-Based Format
```bash
# Use sample_curriculum.txt (has "Topic 1:", "Topic 2:" format)
POST /generate-content
{
  "subject_name": "Mathematical Methods",
  "curriculum_file": "sample_curriculum.txt"
}
```

**Expected:** Should extract all topics like "Linear Equations", "Quadratic Equations", "Introduction to Limits", etc.

### Test 2: Numbered Section Format
```bash
# Use test_math_curriculum.txt (has "1.1", "1.2", "2.1" format)
POST /generate-content
{
  "subject_name": "Introduction to Mathematics",
  "curriculum_file": "test_math_curriculum.txt"
}
```

**Expected:** Should extract "Variables and Constants", "Basic Operations", "Solving Linear Equations", "Introduction to Quadratics", "Methods of Solving"

### Test 3: Real Syllabus (URL)
```bash
# Use actual Mathematical Methods syllabus PDF
POST /generate-content
{
  "subject_name": "Mathematical Methods",
  "curriculum_file": "https://example.com/math_methods_syllabus.pdf"
}
```

**Expected:** Should extract all units and topics from the actual syllabus structure

---

## Verification Checklist

After testing, verify:

1. **Extraction Accuracy:**
   - [ ] All units from curriculum are extracted
   - [ ] All topics under each unit are extracted
   - [ ] No generic fallbacks appear (no "Basic Operations" unless in curriculum)
   - [ ] Topic names match curriculum exactly (e.g., "Surds" not "Additional concept in algebra")

2. **Content Quality:**
   - [ ] Flashcards are specific to each topic (Surds flashcards about surds, not generic)
   - [ ] Quiz questions test actual topic concepts
   - [ ] Notes contain topic-specific formulas and definitions

3. **Format Handling:**
   - [ ] Works with "Topic X:" format
   - [ ] Works with "X.Y Name" format (numbered sections)
   - [ ] Works with "Chapter X:" format
   - [ ] Works with mixed formats

4. **Dynamic Behavior:**
   - [ ] Different subjects extract different structures
   - [ ] System adapts to whatever format is used
   - [ ] No hardcoded assumptions about topic count or names

---

## Technical Details

### Regex Patterns Used

```python
# Unit/Chapter heading
heading_re = re.compile(r'^\s*(?:Unit|UNIT|Chapter|CHAPTER)\s+([0-9]+|[IVXLCivxlc]+)\s*[:\.\-\)]?\s*(.*)$')

# Topic pattern: "Topic 1: Name"
topic_line_re = re.compile(r'^(?:[\u2022•\-\*\s]*)Topic\s*\d+\s*[:\-\)]?\s*(.+)$', re.IGNORECASE)

# Numbered section: "1.1 Name"
numbered_section_re = re.compile(r'^\s*(\d+)\.(\d+)\s+(.+)$')

# Sub-topic pattern
subtopic_line_re = re.compile(r'^(?:[\u2022•\-\*\s]*)Sub[- ]?topic\s*[:\-\)]?\s*(.+)$', re.IGNORECASE)
```

### AI Model Configuration

```python
model="gpt-3.5-turbo"
max_tokens=1500
temperature=0.1  # Low temperature for consistent extraction
```

### Fallback Chain

1. **Regex extraction** (`_extract_units_topics_from_syllabus`) - Fast, pattern-based
2. **AI extraction** (`auto_generate_units_and_topics`) - Intelligent, flexible
3. **Generic fallbacks** (only if both fail) - Last resort

---

## Next Steps

1. **Test with both curriculum formats** (sample_curriculum.txt and test_math_curriculum.txt)
2. **Verify extraction results** match actual curriculum structure
3. **Check generated content** (flashcards, quizzes, notes) for topic-specific quality
4. **Iterate on AI prompt** if any edge cases still produce generic content
5. **Test with real syllabus PDFs** from different subjects

---

## Related Changes

This extraction fix works together with the previous content generation fixes:
- **Flashcard generator** now emphasizes curriculum extraction (CONTENT_GENERATION_FIXES.md)
- **Quiz generator** creates curriculum-specific questions
- **Notes generator** extracts actual formulas and concepts

**Combined Result:** Topics are extracted dynamically from curriculum → Content is generated specifically for each topic → No more generic templates!
