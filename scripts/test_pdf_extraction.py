"""Small test script: extract text from a provided PDF path, run the project's extractor and postprocessor,
and save outputs to generated_content/test_extraction_{timestamp}.json. Prints a concise preview.

Usage (PowerShell):
    C:/AK PROJECTS/Studypal22/Studypal/studypal_env/Scripts/python.exe .\scripts\test_pdf_extraction.py "C:\\AK PROJECTS\\UPLOAD FILE STUDY PAL\\snr_maths_methods_25_syll.pdf"
"""

import sys
import os
import json
from datetime import datetime

if len(sys.argv) < 2:
    print('Usage: test_pdf_extraction.py <pdf-path>')
    sys.exit(1)

pdf_path = sys.argv[1]
if not os.path.exists(pdf_path):
    print(f'File not found: {pdf_path}')
    sys.exit(1)

# Ensure project root is on path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from content_generation_api import _extract_structure_with_regex, _postprocess_units_for_duplicates
from app.core.text_processor import TextProcessor

processor = TextProcessor()
print(f'Extracting text from: {pdf_path}')
raw = processor._extract_pdf(pdf_path)

print('\n--- RAW TEXT PREVIEW (first 2000 chars) ---')
print(raw[:2000])
print('\n--- RAW TEXT STATS ---')
print('length:', len(raw))
print('lines:', len(raw.splitlines()))

units = _extract_structure_with_regex(raw)
post = _postprocess_units_for_duplicates(units)

out_dir = os.path.join('generated_content', 'test_extraction')
os.makedirs(out_dir, exist_ok=True)
name = datetime.utcnow().strftime('%Y%m%dT%H%M%SZ')
with open(os.path.join(out_dir, f'raw_{name}.txt'), 'w', encoding='utf-8') as f:
    f.write(raw)
with open(os.path.join(out_dir, f'regex_{name}.json'), 'w', encoding='utf-8') as f:
    json.dump(units, f, indent=2, ensure_ascii=False)
with open(os.path.join(out_dir, f'post_{name}.json'), 'w', encoding='utf-8') as f:
    json.dump(post, f, indent=2, ensure_ascii=False)

print(f'Wrote outputs to {out_dir}')
print('\n--- REGEX UNITS PREVIEW ---')
print(json.dumps(units[:6], indent=2, ensure_ascii=False))
print('\n--- POSTPROCESSED UNITS PREVIEW ---')
print(json.dumps(post[:6], indent=2, ensure_ascii=False))
