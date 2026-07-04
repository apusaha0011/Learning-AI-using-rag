from fastapi import FastAPI
from dotenv import load_dotenv
from app.api import admin, student, content

# Load environment variables from .env file
load_dotenv()

app = FastAPI(title="StudyPal RAG Platform")

app.include_router(admin.router, prefix="/admin")
app.include_router(student.router, prefix="/student")
app.include_router(content.router, prefix="/content")
