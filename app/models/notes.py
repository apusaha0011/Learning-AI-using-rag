from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

class NotesModel(BaseModel):
	topic: str  # ObjectId as string
	unit: str  # ObjectId as string
	subject: str  # ObjectId as string
	title: str
	content: str  # or file reference
	createdBy: str  # admin ObjectId as string
	createdAt: datetime = Field(default_factory=datetime.utcnow)
	updatedAt: datetime = Field(default_factory=datetime.utcnow)
