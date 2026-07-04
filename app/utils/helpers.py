def get_file_extension(filename: str) -> str:
    return filename.split('.')[-1].lower()

def is_supported_filetype(ext: str) -> bool:
    return ext in ['pdf', 'docx', 'doc']

def validate_content_quality(content: dict) -> dict:
    # Basic checks for curriculum alignment, difficulty, duplication, etc.
    issues = []
    if 'questions' in content:
        if len(content['questions']) < 5:
            issues.append('Too few questions generated.')
        # Check for duplicate questions
        texts = [q['questionText'] for q in content['questions']]
        if len(set(texts)) < len(texts):
            issues.append('Duplicate questions detected.')
    if 'notes' in content and len(content['notes']) < 1:
        issues.append('No notes generated.')
    return {'valid': len(issues) == 0, 'issues': issues}
