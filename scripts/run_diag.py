import asyncio
import sys
import os
# Ensure project root is on sys.path so top-level modules can be imported when running this script
PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import types

# Inject simple stubs for app and app.services to avoid importing heavy modules
# like pymongo during diagnostics. These stubs are only used when running this
# script locally for extraction verification.
if 'app' not in sys.modules:
    app_mod = types.ModuleType('app')
    app_mod.__path__ = [os.path.join(PROJECT_ROOT, 'app')]
    sys.modules['app'] = app_mod

if 'app.services' not in sys.modules:
    services_mod = types.ModuleType('app.services')
    services_mod.__path__ = [os.path.join(PROJECT_ROOT, 'app', 'services')]
    sys.modules['app.services'] = services_mod

    # flashcard generator stub
    fg_mod = types.ModuleType('app.services.flashcard_generator')
    class _FG:
        def generate(self, context, topic_name, num_cards=10):
            return []
    fg_mod.FlashcardGenerator = _FG
    sys.modules['app.services.flashcard_generator'] = fg_mod

    # quiz generator stub
    qg_mod = types.ModuleType('app.services.quiz_generator')
    class _QG:
        def generate(self, context, subject_type, topic_name, num_questions=10):
            return []
    qg_mod.QuizGenerator = _QG
    sys.modules['app.services.quiz_generator'] = qg_mod

    # notes generator stub
    ng_mod = types.ModuleType('app.services.notes_generator')
    class _NG:
        def generate(self, context, topic_name, note_type='topic_wise'):
            return ""
    ng_mod.NotesGenerator = _NG
    sys.modules['app.services.notes_generator'] = ng_mod

    # database_service stub
    dbs_mod = types.ModuleType('app.services.database_service')
    dbs_mod.database_service = None
    sys.modules['app.services.database_service'] = dbs_mod

    # vector_store stub to prevent imports that touch pymongo/faiss
    vs_mod = types.ModuleType('app.services.vector_store')
    class _VS:
        def add_document_chunks(self, chunks):
            return []
    vs_mod.VectorStore = _VS
    sys.modules['app.services.vector_store'] = vs_mod

from content_generation_api import post_generate_units_topics, ContentGenerationRequest

async def main():
    req = ContentGenerationRequest(
        subject_name='Mathematical Methods',
        subject_description='Senior Mathematical Methods syllabus and resources for comprehensive content generation.',
        curriculum='C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_25_syll.pdf',
        notes=['C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Casio Units 1-2 problems.pdf','C:/AK PROJECTS/UPLOAD FILE STUDY PAL/math books/Casio Units 3-4 problems.pdf'],
        exam_papers=['C:/AK PROJECTS/UPLOAD FILE STUDY PAL/snr_maths_methods_24_ea_p2_question_response.pdf']
    )

    res = await post_generate_units_topics(req)
    units = res.generated_content.get('units', []) if res and res.generated_content else []
    print('units:', len(units))
    for u in units:
        print(' -', u.get('name'))
        for t in u.get('topics', []):
            print('    *', t.get('name'))

if __name__ == '__main__':
    asyncio.run(main())
