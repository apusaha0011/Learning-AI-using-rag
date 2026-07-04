# StudyPal Content Generation API Documentation

## Overview
The StudyPal Content Generation API is a robust FastAPI service that generates educational content (flashcards, quizzes, and notes) from uploaded file paths. It processes curriculum documents, reference books/notes, and exam papers to create comprehensive learning materials.

## Base URL
```
http://localhost:8000
```

## Authentication
Currently, no authentication is required. This may be added in future versions.

## Endpoints

### POST /generate-content
Generates educational content from provided file paths.

#### Request Body
```json
{
  "subject_name": "Mathematics",
  "subject_description": "Advanced Mathematics for Grade 12",
  "curriculum": "/path/to/curriculum.pdf",
  "notes": [
    "/path/to/textbook1.pdf",
    "/path/to/reference_book.docx",
    "/path/to/study_notes.txt"
  ],
  "exam_papers": [
    "/path/to/exam1.pdf",
    "/path/to/exam2.pdf"
  ],
  "units": [
    {
      "name": "Algebra",
      "description": "Advanced algebraic concepts",
      "topics": [
        {
          "name": "Quadratic Functions",
          "description": "Study of quadratic functions and their properties"
        },
        {
          "name": "Polynomial Functions",
          "description": "Understanding polynomial functions and operations"
        }
      ]
    },
    {
      "name": "Calculus",
      "description": "Introduction to calculus",
      "topics": [
        {
          "name": "Derivatives",
          "description": "Basic concepts of derivatives"
        },
        {
          "name": "Integrals",
          "description": "Introduction to integration"
        }
      ]
    }
  ],
  "generation_config": {
    "flashcards_per_topic": 15,
    "quiz_questions_per_topic": 20,
    "generate_notes": true,
    "generate_flashcards": true,
    "generate_quizzes": true
  }
}
```

#### Request Parameters

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `subject_name` | string | Yes | Name of the subject |
| `subject_description` | string | No | Description of the subject |
| `curriculum` | string | No | Single curriculum file path |
| `notes` | array[string] | No | Array of notes/book file paths |
| `exam_papers` | array[string] | No | Array of exam paper file paths |
| `units` | array[object] | Yes | Units and topics structure |
| `generation_config` | object | No | Content generation configuration |

#### Units Structure
Each unit should contain:
- `name`: Unit name
- `description`: Unit description
- `topics`: Array of topics with `name` and `description`

#### Generation Config Options
- `flashcards_per_topic`: Number of flashcards to generate per topic (default: 15)
- `quiz_questions_per_topic`: Number of quiz questions per topic (default: 20)
- `generate_notes`: Whether to generate notes (default: true)
- `generate_flashcards`: Whether to generate flashcards (default: true)
- `generate_quizzes`: Whether to generate quizzes (default: true)

#### Response
```json
{
  "success": true,
  "message": "Content generation completed successfully for Mathematics",
  "subject_id": "507f1f77bcf86cd799439011",
  "content_summary": {
    "flashcards": 60,
    "quizzes": 80,
    "notes": 4
  },
  "processing_stats": {
    "total_topics": 4,
    "successful_topics": 4,
    "failed_topics": 0,
    "total_flashcards": 60,
    "total_quiz_questions": 80,
    "total_notes": 4,
    "processing_errors": []
  },
  "errors": null
}
```

#### Error Response
```json
{
  "success": false,
  "message": "Content generation failed: Invalid file format",
  "subject_id": null,
  "content_summary": null,
  "processing_stats": {
    "total_topics": 4,
    "successful_topics": 2,
    "failed_topics": 2,
    "total_flashcards": 30,
    "total_quiz_questions": 40,
    "total_notes": 2,
    "processing_errors": [
      "Failed to extract text from /invalid/path.pdf",
      "Quiz generation failed for Advanced Topics"
    ]
  },
  "errors": [
    "Failed to extract text from /invalid/path.pdf",
    "Quiz generation failed for Advanced Topics"
  ]
}
```

### GET /health
Health check endpoint to verify API status.

#### Response
```json
{
  "status": "healthy",
  "timestamp": "2025-09-22T03:45:30.123456"
}
```

## Supported File Types
- **PDF**: `.pdf` files
- **Word Documents**: `.docx` files
- **Text Files**: `.txt` files

## File Processing Logic

### Content Extraction
1. **Curriculum**: Single file processed as main curriculum content
2. **Notes/Books**: Multiple files combined with section headers
3. **Exam Papers**: Multiple files combined with section headers

### Content Generation
For each topic in each unit:
1. **Flashcards**: Generated based on topic context and extracted materials
2. **Quiz Questions**: Multiple choice questions with 5 options each
3. **Notes**: Comprehensive study notes covering key concepts

### Database Storage
Generated content is automatically saved to MongoDB with the following structure:
- Subject information
- Unit and topic hierarchy
- Generated flashcards, quizzes, and notes
- Metadata and creation timestamps

## Error Handling

### Common Error Codes
- `400 Bad Request`: Invalid request parameters or file paths
- `404 Not Found`: File paths that don't exist
- `500 Internal Server Error`: Generation or database errors

### Error Recovery
- Individual topic failures don't stop the entire process
- Partial success is reported with detailed error information
- Failed content generation attempts are logged for debugging

## Rate Limiting
Currently, no rate limiting is implemented. Consider implementing rate limiting for production use.

## Usage Examples

### Basic Usage
```bash
curl -X POST "http://localhost:8000/generate-content" \
  -H "Content-Type: application/json" \
  -d '{
    "subject_name": "Physics",
    "notes": ["/path/to/physics_textbook.pdf"],
    "units": [
      {
        "name": "Mechanics",
        "topics": [
          {"name": "Motion", "description": "Linear and circular motion"}
        ]
      }
    ]
  }'
```

### Advanced Usage with All Options
```bash
curl -X POST "http://localhost:8000/generate-content" \
  -H "Content-Type: application/json" \
  -d '{
    "subject_name": "Advanced Chemistry",
    "subject_description": "Comprehensive chemistry curriculum",
    "curriculum": "/curriculum/chemistry_syllabus.pdf",
    "notes": [
      "/books/organic_chemistry.pdf",
      "/books/inorganic_chemistry.pdf"
    ],
    "exam_papers": [
      "/exams/2023_midterm.pdf",
      "/exams/2023_final.pdf"
    ],
    "units": [
      {
        "name": "Organic Chemistry",
        "description": "Study of carbon compounds",
        "topics": [
          {
            "name": "Hydrocarbons",
            "description": "Alkanes, alkenes, and alkynes"
          }
        ]
      }
    ],
    "generation_config": {
      "flashcards_per_topic": 20,
      "quiz_questions_per_topic": 25,
      "generate_notes": true,
      "generate_flashcards": true,
      "generate_quizzes": true
    }
  }'
```

## Performance Considerations
- Large files may take longer to process
- Multiple topics are processed sequentially
- Database operations are performed after all content generation
- Consider implementing background processing for large requests

## Future Enhancements
- Authentication and authorization
- Background task processing
- File upload endpoints
- Content regeneration options
- Export functionality
- Batch processing capabilities

---

## Previous API Endpoints (For Reference)

### POST `/admin/generate-complete-content`
**Description**: Generate complete educational content for a subject including all topics, flashcards, quizzes, and study notes.

**Parameters** (Form Data):
- `subject_name` (required): Name of the subject (e.g., "Mathematics", "Physics")
- `class_id` (optional): Class identifier (e.g., "grade10", "year12")
- `additional_context` (optional): Additional context or specific requirements
- `difficulty_level` (optional): "easy", "medium", "hard", or "mixed" (default: "mixed")
- `questions_per_topic` (optional): Number of quiz questions per topic (default: 20, min: 5, max: 50)
- `flashcards_per_topic` (optional): Number of flashcards per topic (default: 15, min: 5, max: 30)

### GET `/admin/content-generation-status/{subject_id}`
**Description**: Check the status of content generation for a subject.

**Parameters**:
- `subject_id` (path): Subject ID to check status

**Response**:
```json
{
  "subject_id": "string",
  "status": "completed|in_progress|failed",
  "results": [
    {
      "topic_id": "string",
      "name": "Topic Name",
      "flashcards_count": 15,
      "quiz_questions_count": 20,
      "notes_generated": true,
      "status": "completed"
    }
  ],
  "totals": {
    "topics": 5,
    "flashcards": 75,
    "quizzes": 5,
    "notes": 5
  }
}
```

---

### 3. **GET** `/admin/subject-complete-content/{subject_id}`
**Description**: Get all generated content for a subject including topics, flashcards, quizzes, and study notes.

**Parameters**:
- `subject_id` (path): Subject ID
- `include_content` (query, optional): Whether to include full content (default: true)

**Response**:
```json
{
  "subject_id": "string",
  "subject_name": "string",
  "topics": [
    {
      "topic_id": "string",
      "name": "Topic Name",
      "description": "Topic description",
      "difficulty": "medium",
      "flashcards": [
        {
          "_id": "string",
          "question": "Question text",
          "answer": "Answer text",
          "difficulty": "medium"
        }
      ],
      "quizzes": [
        {
          "_id": "string",
          "title": "Quiz Title",
          "questions": [
            {
              "questionText": "Question text",
              "options": ["A", "B", "C", "D"],
              "correctAnswer": "A",
              "points": 3
            }
          ]
        }
      ],
      "notes": [
        {
          "_id": "string",
          "title": "Study Notes Title",
          "content": "Detailed study notes content"
        }
      ]
    }
  ],
  "summary": {
    "total_topics": 5,
    "total_flashcards": 75,
    "total_quizzes": 5,
    "total_notes": 5
  }
}
```

---

## Frontend Integration

### Updated Admin Auto-Generate Component
The frontend now includes a comprehensive interface with:

1. **Basic Generation**: Original functionality for subject ID-based generation
2. **Complete Generation**: New enhanced form with:
   - Subject name input
   - Class ID (optional)
   - Additional context text area
   - Difficulty level selector
   - Configurable questions per topic (5-50)
   - Configurable flashcards per topic (5-30)
   - Real-time progress indicator
   - Status checking functionality

### API Functions Added to admin.ts
```typescript
// Generate complete content
generateCompleteContent(data: {...})

// Check generation status  
getContentGenerationStatus(subjectId: string)

// Get complete subject content
getSubjectCompleteContent(subjectId: string, includeContent?: boolean)
```

---

## Usage Workflow

1. **Upload curriculum documents** using the upload endpoint
2. **Generate complete content** by providing subject name and preferences
3. **Monitor progress** using the status endpoint
4. **Retrieve all content** using the complete content endpoint
5. **Use generated content** in student learning interfaces

## Guarantees

✅ **Minimum 20 quiz questions per topic** (configurable 5-50)  
✅ **Minimum 15 flashcards per topic** (configurable 5-30)  
✅ **Complete study notes for each topic**  
✅ **Background processing** for large content generation  
✅ **Status tracking** and progress monitoring  
✅ **Comprehensive API documentation** in FastAPI docs at `/docs`
