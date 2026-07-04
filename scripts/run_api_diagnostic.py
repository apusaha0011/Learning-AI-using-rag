import asyncio
import json
import sys
import os

# Ensure repo root is on sys.path so local modules can be imported
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from content_generation_api import ContentGenerationRequest, generate_educational_content

async def main():
    req = ContentGenerationRequest(
        subject_name="Mathematical Methods",
        subject_description="Queensland senior syllabus",
        curriculum=r"C:\AK PROJECTS\UPLOAD FILE STUDY PAL\snr_maths_methods_25_syll.pdf",
        notes=[],
        exam_papers=[],
        units=[],
        generation_config={"_diagnostic_only": True}
    )

    resp = await generate_educational_content(req)
    # resp is a Pydantic model; convert to dict for printing
    print(json.dumps(resp.dict(), indent=2))

if __name__ == '__main__':
    asyncio.run(main())
