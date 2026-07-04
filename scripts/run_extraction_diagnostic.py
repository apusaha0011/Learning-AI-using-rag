"""Run only extraction/postprocessing diagnostic and print the units/topics found.

This calls the existing FastAPI function `generate_educational_content` with
generation_config._diagnostic_only=True so it returns cleaned units without
calling the generators or writing to the database.
"""
import sys
from pathlib import Path
import json

ROOT = Path(r"C:/AK PROJECTS/Studypal22/Studypal").resolve()
sys.path.insert(0, str(ROOT))

from content_generation_api import generate_educational_content, ContentGenerationRequest


def build_request():
    return ContentGenerationRequest(
        subject_name="Mathematical Methods",
        subject_description="Syllabus diagnostic",
        curriculum=r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_25_syll.pdf",
        notes=[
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
        exam_papers=[
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p2_question_response.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p2_mc_question.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p1_question_response.pdf",
            r"C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p1_mc_question.pdf"
        ],
        units=[],
        generation_config={"_diagnostic_only": True}
    )


def main():
    req = build_request()
    import asyncio
    res = asyncio.run(generate_educational_content(req))

    # res is a Pydantic model ContentGenerationResponse — dump dict
    try:
        data = res.dict()
    except Exception:
        data = res

    out = ROOT / 'generated_content' / 'extraction_diagnostic.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')

    # Print a concise summary: units and topic counts
    units = data.get('generated_content', {}).get('units', [])
    print(f"Extracted {len(units)} units.\n")
    for i, u in enumerate(units, start=1):
        name = u.get('name')
        topics = u.get('topics', [])
        print(f"{i}. {name} — {len(topics)} topics")
        for t in topics:
            print(f"   - {t.get('name')}")

    print('\nWrote diagnostic JSON to', out)


if __name__ == '__main__':
    main()
