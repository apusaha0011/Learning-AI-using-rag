"""Run full content generation (no DB writes) using the project's generation function.

This script imports the generate_educational_content function from
`content_generation_api` and calls it with a sample payload. It sets a
diagnostic flag to avoid database writes but allows generators to run.

Note: This will use the OPENAI_API_KEY from your .env if available and may
incur API charges.
"""
import os
import sys
import json
from pathlib import Path

ROOT = Path(r"C:/AK PROJECTS/Studypal22/Studypal").resolve()
sys.path.insert(0, str(ROOT))

from content_generation_api import generate_educational_content, ContentGenerationRequest


def load_sample_request():
    # Try to load a sample payload if present in workspace
    samples = list(ROOT.glob('**/sample_curriculum.txt'))
    # If there is a JSON sample file, prefer it
    json_samples = list(ROOT.glob('**/*.sample.json'))
    if json_samples:
        p = json_samples[0]
        return json.loads(p.read_text(encoding='utf-8'))

    # Minimal request fallback — adapt fields to your API's request schema
    return {
        "subject_name": "Mathematical Methods",
        "subject_description": "Syllabus for Mathematical Methods",
        "curriculum": r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_25_syll.pdf",
        "notes": [
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Casio Units 1-2 problems.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Casio Units 3-4 problems.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Derivative of a function answers.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Derivative of a function questions.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Differentiation for beginners.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Double Derivative and Points of Inflection - University of Sydney.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Jacaranda Maths Methods - 11.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Jacaranda Maths Methods - 12.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Math Methods Year 11 Cambridge.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/snr_maths_methods_25_formula_book.pdf"
        ],
        "exam_papers": [
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p2_question_response.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p2_mc_question.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p1_question_response.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p1_mc_question.pdf"
        ],
        "units": [],
        "generation_config": {
            # ensure diagnostic-only is False so generators run
            "_diagnostic_only": False,
            # flag to avoid any DB writes if generation function honors it
            "_no_db_write": True,
            # keep quotas unchanged (these will be overwritten by the API to 15/20/1)
            "flashcards_per_topic": 15,
            "quiz_questions_per_topic": 20,
            "notes_per_topic": 1
        }
    }


def main():
    req = load_sample_request()
    # Build Pydantic request model expected by the API function
    try:
        req_model = ContentGenerationRequest(**req)
    except Exception as e:
        print('Failed to construct ContentGenerationRequest:', e)
        raise
    print('Running full generation with request:')
    print(json.dumps(req, indent=2)[:2000])

    # Call generate_educational_content (async) using asyncio.run
    import asyncio
    res = asyncio.run(generate_educational_content(req_model))

    out_path = ROOT / 'generated_content' / 'full_generation_output.json'
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # If response is a Pydantic model, convert to dict
    try:
        if hasattr(res, 'dict') and callable(res.dict):
            data = res.dict()
        else:
            data = res
        out_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
        print('Wrote output to', out_path)
    except Exception as e:
        print('Failed to serialize response to JSON:', e)
        # As a fallback, print the repr
        print(repr(res))


if __name__ == '__main__':
    main()
