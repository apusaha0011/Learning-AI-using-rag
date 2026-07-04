from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

class UserProgressModel(BaseModel):
    studyTime: int = 0  # in seconds
    avgScore: float = 0.0
    topicsDone: int = 0
    totalTopics: int = 0

class UserModel(BaseModel):
    name: str
    email: str
    password: str  # hashed
    role: str = "student"  # enum: ["student", "admin"]
    year: int
    progress: UserProgressModel = Field(default_factory=UserProgressModel)
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    updatedAt: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        arbitrary_types_allowed = True
