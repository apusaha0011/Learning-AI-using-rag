from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

class QuizQuestionModel(BaseModel):
	question: str
	options: List[str]
	correctAnswer: int  # index of correct option
	points: int

class QuizModel(BaseModel):
	topic: str  # ObjectId as string
	unit: str  # ObjectId as string
	subject: str  # ObjectId as string
	title: str
	questions: List[QuizQuestionModel]
	createdBy: str  # admin ObjectId as string
	createdAt: datetime = Field(default_factory=datetime.utcnow)
	updatedAt: datetime = Field(default_factory=datetime.utcnow)
