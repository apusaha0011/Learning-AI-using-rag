# StudyPal RAG Platform

StudyPal is an AI-powered educational content platform built with FastAPI, MongoDB, OpenAI, FAISS, and LangChain. It processes curriculum documents, exam papers, and reference books to generate quizzes, flashcards, and notes for students in a structured, subject-aware way.

## Features

- Upload and process curriculum, exam papers, and reference books
- Extract curriculum structure such as units and topics
- Generate topic-wise and comprehensive quizzes
- Generate flashcards and notes from educational content
- Use a Retrieval-Augmented Generation (RAG) pipeline for better content quality
- Expose REST APIs for admin and student workflows

## Tech Stack

- Python 3.10+
- FastAPI
- MongoDB
- OpenAI API
- FAISS
- LangChain
- PyPDF2 and python-docx for document parsing

## Project Structure

- app/api: FastAPI routers for admin and student endpoints
- app/core: RAG, OpenAI, FAISS, and text processing components
- app/services: document processing and content generation services
- app/models: data models for documents, quizzes, flashcards, and notes
- scripts: utility scripts for indexing, diagnostics, and content generation
- tests: automated tests for the pipeline and content generation flow

## Prerequisites

- Python 3.10 or later
- MongoDB running locally or remotely
- An OpenAI API key
- Optional: AWS credentials if OCR-based document processing is used

## Installation

1. Clone the repository
2. Create and activate a virtual environment
3. Install dependencies

```bash
pip install -r requirements.txt
```

## Environment Configuration

Create a .env file in the project root with the following values:

```env
OPENAI_API_KEY=your_openai_api_key
MONGODB_URL=mongodb://localhost:27017
MONGODB_DATABASE=studypal
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_REGION=us-east-1
```

## Running the Application

Start the application locally:

```bash
python startup.py
```

The API will be available at:

- http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Main API Endpoints

### Admin endpoints

- POST /admin/upload
- POST /admin/auto-generate/{subject_id}
- GET /admin/curriculum-structure/{subject_id}
- GET /admin/exam-patterns/{subject_id}

### Student endpoints

- GET /student/subjects/{class_id}
- GET /student/content/{subject_id}
- GET /student/quiz/{quiz_id}
- POST /student/quiz/{quiz_id}/submit
- GET /student/flashcards/{flashcard_set_id}
- GET /student/notes/{note_id}

## Example Workflow

1. Upload a curriculum document
2. Upload exam papers and reference books
3. Trigger auto-generation for a subject
4. Retrieve generated quizzes, flashcards, and notes through the student APIs

## Testing

Run the test suite with:

```bash
pytest
```

## Notes

- Ensure MongoDB is running before starting the server.
- Large document files and generated indexes are ignored by Git through the existing .gitignore configuration.
- The project is designed for local development and experimentation, and can be extended for production deployment.

## License

This project is provided as-is for educational and development purposes.
