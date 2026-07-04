from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

# MongoDB Models (Pydantic for structure, can be used with ODMs like Motor or MongoEngine)

class ClassModel(BaseModel):
	className: str
	classCode: str
	description: Optional[str] = None
	active: bool = True
	createdAt: datetime = Field(default_factory=datetime.utcnow)
	updatedAt: datetime = Field(default_factory=datetime.utcnow)

class SubjectModel(BaseModel):
	name: str
	description: Optional[str] = None
	icon: Optional[str] = None  # URL or file reference
	curriculum: Optional[str] = None  # URL or file reference
	pastExamPapers: List[str] = []  # Array of URLs or file references
	units: List[str] = []  # references to Unit ObjectIds as strings
	createdBy: str  # admin user ObjectId as string
	createdAt: datetime = Field(default_factory=datetime.utcnow)
	updatedAt: datetime = Field(default_factory=datetime.utcnow)

class UnitModel(BaseModel):
	subject: str  # reference to Subject ObjectId as string
	name: str
	description: Optional[str] = None
	topics: List[str] = []  # references to Topic ObjectIds as strings
	createdAt: datetime = Field(default_factory=datetime.utcnow)
	updatedAt: datetime = Field(default_factory=datetime.utcnow)

class TopicModel(BaseModel):
	unit: str  # reference to Unit ObjectId as string
	subject: str  # reference to Subject ObjectId as string (for easier queries)
	name: str
	description: Optional[str] = None
	notes: List[str] = []  # references to Note ObjectIds as strings
	flashcards: List[str] = []  # references to Flashcard ObjectIds as strings
	quizzes: List[str] = []  # references to Quiz ObjectIds as strings
	createdAt: datetime = Field(default_factory=datetime.utcnow)
	updatedAt: datetime = Field(default_factory=datetime.utcnow)

class DocumentModel(BaseModel):
	documentType: str  # curriculum|reference|exam
	subjectId: str  # ObjectId as string
	filePath: str
	originalFileName: str
	uploadDate: datetime = Field(default_factory=datetime.utcnow)
	processed: bool = False
	metadata: Optional[dict] = None

class ChunkModel(BaseModel):
	chunk_id: str
	mongodb_id: str
	chunkText: str  # The actual text content
	document_type: str
	class_id: str
	subject_id: str
	unit_id: str
	topic_id: str
	content_type: str
	page_number: int
	chunk_order: int
	source_priority: float
	importance_score: float
	vector_dimension: int
	vectorEmbedding: List[float] = []
	indexedInFaiss: bool = False
	metadata: Dict[str, Any] = {}
	created_at: datetime = Field(default_factory=datetime.utcnow)

class ContentStatusModel(BaseModel):
	classId: str
	subjectId: str
	contentStatus: Dict[str, Any]
	autoGenerateEnabled: bool = False
	lastContentUpdate: Optional[datetime] = None
	generationStatus: Dict[str, Any] = {}
	statistics: Dict[str, Any] = {}
	createdAt: datetime = Field(default_factory=datetime.utcnow)
	updatedAt: datetime = Field(default_factory=datetime.utcnow)
	updatedAt: datetime = Field(default_factory=datetime.utcnow)
