import os

class Config:
	MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
	DB_NAME = os.getenv('DB_NAME', 'studypal')
	OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
	AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID', '')
	AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY', '')
	AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
