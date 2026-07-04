from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

class QuizResultQuestionModel(BaseModel):
    questionId: str  # ObjectId as string
    selectedAnswer: int
    correctAnswer: int
    isCorrect: bool
    points: int

class QuizResultModel(BaseModel):
    user: str  # ObjectId as string
    subject: str  # ObjectId as string
    unit: str  # ObjectId as string
    topic: str  # ObjectId as string
    quiz: str  # ObjectId as string
    questions: List[QuizResultQuestionModel]
    totalQuestions: int
    attempted: int
    correct: int
    wrong: int
    score: float
    timeTaken: int  # in seconds
    finishedBy: str  # enum: ["user", "timeout"]
    createdAt: datetime = Field(default_factory=datetime.utcnow)
