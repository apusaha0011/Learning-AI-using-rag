"""Load parsed curriculum JSON, clean/dedupe, and run full content generation (no DB writes).
Writes output to generated_content/full_generation_from_parsed.json
"""
import json
from pathlib import Path
import asyncio

from content_generation_api import ContentGenerationRequest, generate_educational_content

# Load parsed curriculum
p = Path('generated_content/pasted_curriculum_parsed.json')
if not p.exists():
    print('Parsed curriculum JSON not found. Run scripts/parse_pasted_curriculum.py first.')
    raise SystemExit(1)

data = json.loads(p.read_text())
units = data.get('units', [])

# Deduplicate unit names (keep first occurrence)
seen = set()
cleaned_units = []
for u in units:
    name = u.get('name','').strip()
    key = name.lower()
    if key in seen:
        continue
    seen.add(key)
    # Ensure topics exist
    topics = u.get('topics', [])
    if not topics:
        # create default placeholders if none
        topics = [{'name': u.get('name','') + ' - Overview', 'description': ''}]
    cleaned_units.append({'name': name, 'description': u.get('description',''), 'topics': topics})

# Build request
req = ContentGenerationRequest(
    subject_name='Mathematical Methods',
    subject_description='Parsed from syllabus PDF',
    curriculum='C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_25_syll.pdf',
    notes=[
        # keep existing notes used previously for RAG
        'C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Casio Units 1-2 problems.pdf',
        'C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Casio Units 3-4 problems.pdf',
        'C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Jacaranda Maths Methods - 11.pdf',
        'C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Jacaranda Maths Methods - 12.pdf',
        'C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Math Methods Year 11 Cambridge.pdf'
    ],
    exam_papers=[
        'C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p2_question_response.pdf',
        'C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p2_mc_question.pdf',
        'C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p1_question_response.pdf',
        'C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p1_mc_question.pdf'
    ],
    units=cleaned_units,
    generation_config={
        '_diagnostic_only': False
    }
)

# Run generation
res = asyncio.run(generate_educational_content(req))
outp = Path('generated_content/full_generation_from_parsed.json')
# write with explicit UTF-8 encoding to avoid cp1252 UnicodeEncodeError on Windows
with outp.open("w", encoding="utf-8") as f:
    f.write(json.dumps(res.model_dump(), indent=2, ensure_ascii=False))
print('Wrote', outp)
