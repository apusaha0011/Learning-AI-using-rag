from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

class FlashcardModel(BaseModel):
	topic: str  # ObjectId as string
	unit: str  # ObjectId as string
	subject: str  # ObjectId as string
	question: str
	answer: str
	createdBy: str  # admin ObjectId as string
	createdAt: datetime = Field(default_factory=datetime.utcnow)
	updatedAt: datetime = Field(default_factory=datetime.utcnow)
