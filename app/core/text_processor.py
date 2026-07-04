import os
from PyPDF2 import PdfReader
import docx

class TextProcessor:
	def extract_text(self, file_path):
		ext = os.path.splitext(file_path)[1].lower()
		if ext == '.pdf':
			return self._extract_pdf(file_path)
		elif ext in ['.docx', '.doc']:
			return self._extract_docx(file_path)
		elif ext == '.txt':
			return self._extract_txt(file_path)
		else:
			raise ValueError(f'Unsupported file type: {ext}')

	def _extract_pdf(self, file_path):
		reader = PdfReader(file_path)
		text = "\n".join(page.extract_text() or '' for page in reader.pages)
		return text

	def _extract_docx(self, file_path):
		doc = docx.Document(file_path)
		text = "\n".join([para.text for para in doc.paragraphs])
		return text

	def _extract_txt(self, file_path):
		with open(file_path, 'r', encoding='utf-8') as f:
			return f.read()

	def chunk_text(self, text, chunk_size=500):
		words = text.split()
		return [" ".join(words[i:i+chunk_size]) for i in range(0, len(words), chunk_size)]