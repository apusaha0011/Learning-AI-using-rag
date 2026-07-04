"""
Minimal test for database flow with one flashcard, one quiz, and one note per topic
"""
from app.utils.robust_json_parser import RobustJSONParser
from app.services.database_service import database_service

parser = RobustJSONParser()
sample = parser.static_test_sample()

subject_data = {
    "name": "Test Subject",
    "description": "Test subject for database flow",
    "icon": "test-icon",
    "curriculums": "Test curriculum",
    "notes": [],
    "pastExamPapers": [],
    "units": [
        {
            "name": "Test Unit",
            "description": "Test unit description",
            "topics": [
                {"name": "Test Topic", "description": "Test topic description"}
            ]
        }
    ],
    "content": {
        "topics": [
            {
                "name": "Test Topic",
                "description": "Test topic description",
                "flashcards": sample['flashcards'],
                "quizzes": [{"title": "Test Quiz", "questions": sample['quizzes']}],
                "notes": sample['notes']
            }
        ]
    }
}

result = database_service.save_complete_subject_data(subject_data)
print(result)
