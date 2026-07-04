from app.core.text_processor import TextProcessor
from app.utils.aws_textract import extract_text_from_image_pdf
from app.models.document import ChunkModel
import os

class DocumentProcessor:
    def __init__(self):
        self.text_processor = TextProcessor()

    def process_document(self, file_path, file_type=None, metadata=None):
        ext = os.path.splitext(file_path)[1].lower()
        if ext == '.pdf' and file_type == 'image_pdf':
            text = extract_text_from_image_pdf(file_path)
        else:
            text = self.text_processor.extract_text(file_path)
        
        chunks = self.text_processor.chunk_text(text)
        chunk_models = []
        for i, chunk in enumerate(chunks):
            chunk_id = f"chunk_{i}_{os.path.basename(file_path)}"
            chunk_model = ChunkModel(
                chunk_id=chunk_id,
                mongodb_id="",
                chunkText=chunk,  # Add the actual text content
                document_type=file_type or "unknown",
                class_id=metadata.get('class_id', "") if metadata else "",
                subject_id=metadata.get('subject_id', "") if metadata else "",
                unit_id=metadata.get('unit_id', "") if metadata else "",
                topic_id=metadata.get('topic_id', "") if metadata else "",
                content_type=metadata.get('content_type', "") if metadata else "",
                page_number=metadata.get('page_number', 0) if metadata else 0,
                chunk_order=i,
                source_priority=metadata.get('source_priority', 1) if metadata else 1,
                importance_score=metadata.get('importance_score', 1.0) if metadata else 1.0,
                vector_dimension=1536,
                vectorEmbedding=[],
                indexedInFaiss=False,
                metadata=metadata or {},
            )
            chunk_models.append(chunk_model)
        return chunk_models