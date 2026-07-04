# Enhanced TextExtractor for mathematical and educational content
import os
import re
from typing import Optional, Dict, List

class TextExtractor:
	@staticmethod
	def extract_text(file_path: str) -> Optional[str]:
		"""Extract text with enhanced mathematical content preservation"""
		ext = os.path.splitext(file_path)[1].lower()
		if ext == ".pdf":
			return TextExtractor._extract_pdf(file_path)
		elif ext == ".docx":
			return TextExtractor._extract_docx(file_path)
		elif ext == ".txt":
			return TextExtractor._extract_txt(file_path)
		else:
			return None

	@staticmethod
	def _extract_pdf(file_path: str) -> Optional[str]:
		"""Enhanced PDF extraction that preserves mathematical structure"""
		try:
			import PyPDF2
			text = ""
			with open(file_path, "rb") as f:
				reader = PyPDF2.PdfReader(f)
				for page_num, page in enumerate(reader.pages):
					page_text = page.extract_text() or ""
					# Add page markers for better context
					text += f"\n--- PAGE {page_num + 1} ---\n{page_text}\n"
			
			# Post-process to enhance mathematical content
			return TextExtractor._enhance_mathematical_content(text)
		except Exception as e:
			print(f"PDF extraction error: {e}")
			return None

	@staticmethod
	def _extract_docx(file_path: str) -> Optional[str]:
		"""Enhanced DOCX extraction that preserves mathematical structure"""
		try:
			import docx
			doc = docx.Document(file_path)
			text = ""
			
			# Extract paragraphs with better structure preservation
			for para in doc.paragraphs:
				para_text = para.text.strip()
				if para_text:
					# Identify headers, formulas, and special content
					if TextExtractor._is_header(para_text):
						text += f"\n\n### {para_text} ###\n"
					elif TextExtractor._contains_formula(para_text):
						text += f"\n[FORMULA] {para_text}\n"
					else:
						text += f"{para_text}\n"
			
			# Extract tables (often contain important data)
			for table in doc.tables:
				text += "\n[TABLE DATA]\n"
				for row in table.rows:
					row_text = " | ".join([cell.text.strip() for cell in row.cells])
					if row_text.strip():
						text += f"{row_text}\n"
				text += "[END TABLE]\n"
			
			return TextExtractor._enhance_mathematical_content(text)
		except Exception as e:
			print(f"DOCX extraction error: {e}")
			return None

	@staticmethod
	def _extract_txt(file_path: str) -> Optional[str]:
		"""Enhanced TXT extraction with encoding detection"""
		try:
			# Try multiple encodings
			encodings = ['utf-8', 'utf-16', 'latin-1', 'cp1252']
			for encoding in encodings:
				try:
					with open(file_path, "r", encoding=encoding) as f:
						text = f.read()
					return TextExtractor._enhance_mathematical_content(text)
				except UnicodeDecodeError:
					continue
			return None
		except Exception as e:
			print(f"TXT extraction error: {e}")
			return None

	@staticmethod
	def _enhance_mathematical_content(text: str) -> str:
		"""Post-process text to enhance mathematical content recognition"""
		if not text:
			return text
			
		# Normalize mathematical symbols and expressions
		text = re.sub(r'\s*[×]\s*', ' × ', text)  # Multiplication
		text = re.sub(r'\s*[÷]\s*', ' ÷ ', text)  # Division
		text = re.sub(r'\s*[±]\s*', ' ± ', text)  # Plus-minus
		text = re.sub(r'\s*[≤]\s*', ' ≤ ', text)  # Less than or equal
		text = re.sub(r'\s*[≥]\s*', ' ≥ ', text)  # Greater than or equal
		text = re.sub(r'\s*[≠]\s*', ' ≠ ', text)  # Not equal
		
		# Preserve mathematical expressions
		text = re.sub(r'([a-zA-Z])\s*(\^)\s*([0-9\-\+])', r'\1^\3', text)  # x^2, x^-1
		text = re.sub(r'([a-zA-Z])\s*(\^)\s*\(([^)]+)\)', r'\1^(\3)', text)  # x^(n+1)
		
		# Mark mathematical formulas and equations
		formula_patterns = [
			r'[a-zA-Z]\s*=\s*[^=\n]{1,50}',  # Basic equations like f(x) = 2x + 1
			r'd[a-zA-Z]/d[a-zA-Z]',  # Derivatives like dy/dx
			r'∫.*?d[a-zA-Z]',  # Integrals
			r'lim\s*[a-zA-Z]→[^=\n]{1,30}',  # Limits
			r'[a-zA-Z]\([a-zA-Z,\s]*\)',  # Functions like f(x), g(x,y)
			r'[A-Z]\s*=\s*{[^}]*}',  # Sets
			r'P\([^)]*\)\s*=\s*[^=\n]{1,20}',  # Probability
		]
		
		for pattern in formula_patterns:
			text = re.sub(f'({pattern})', r'[MATH] \1 [/MATH]', text, flags=re.IGNORECASE)
		
		# Identify and mark chapter/section headers
		text = re.sub(r'^(Chapter\s+\d+[:\.]?\s*.*)$', r'\n### \1 ###\n', text, flags=re.MULTILINE | re.IGNORECASE)
		text = re.sub(r'^(Unit\s+\d+[:\.]?\s*.*)$', r'\n### \1 ###\n', text, flags=re.MULTILINE | re.IGNORECASE)
		text = re.sub(r'^(\d+\.\d+\s+.*)$', r'\n## \1 ##\n', text, flags=re.MULTILINE)
		
		# Mark important mathematical terms
		math_terms = [
			'theorem', 'lemma', 'proof', 'definition', 'corollary', 'axiom',
			'derivative', 'integral', 'limit', 'function', 'equation', 'formula',
			'probability', 'statistics', 'mean', 'median', 'variance', 'standard deviation',
			'matrix', 'vector', 'determinant', 'eigenvalue', 'logarithm', 'exponential'
		]
		
		for term in math_terms:
			text = re.sub(f'\\b({term})\\b', r'[TERM] \1 [/TERM]', text, flags=re.IGNORECASE)
		
		return text

	@staticmethod
	def _is_header(text: str) -> bool:
		"""Detect if text is likely a header"""
		# Check for common header patterns
		header_patterns = [
			r'^(Chapter|Unit|Section|Part)\s+\d+',
			r'^\d+\.\d+\s+[A-Z]',
			r'^[A-Z][A-Z\s]{10,50}$',  # ALL CAPS headers
			r'^[0-9]+\.[0-9]+.*[A-Za-z]{5,}$'  # Numbered sections
		]
		
		for pattern in header_patterns:
			if re.match(pattern, text.strip(), re.IGNORECASE):
				return True
		return False

	@staticmethod
	def _contains_formula(text: str) -> bool:
		"""Detect if text contains mathematical formulas"""
		formula_indicators = [
			r'[a-zA-Z]\s*=\s*[^=]',  # Equations
			r'd[a-zA-Z]/d[a-zA-Z]',  # Derivatives
			r'∫.*?d[a-zA-Z]',  # Integrals
			r'[a-zA-Z]\^[0-9\-\+]',  # Powers
			r'[a-zA-Z]\([a-zA-Z,\s]*\)',  # Functions
			r'[±×÷≤≥≠∞∑∏√]',  # Mathematical symbols
		]
		
		for pattern in formula_indicators:
			if re.search(pattern, text):
				return True
		return False

	@staticmethod
	def extract_mathematical_structure(file_path: str) -> Dict[str, List[str]]:
		"""Extract and categorize mathematical content structure"""
		text = TextExtractor.extract_text(file_path)
		if not text:
			return {}
		
		structure = {
			'chapters': [],
			'sections': [],
			'formulas': [],
			'definitions': [],
			'examples': [],
			'problems': []
		}
		
		# Extract chapters and units
		chapter_matches = re.findall(r'###\s*(Chapter|Unit)\s+\d+[:\.]?\s*(.*?)\s*###', text, re.IGNORECASE)
		structure['chapters'] = [f"{match[0]} {match[1]}" for match in chapter_matches]
		
		# Extract sections
		section_matches = re.findall(r'##\s*(\d+\.\d+\s+.*?)\s*##', text)
		structure['sections'] = [match.strip() for match in section_matches]
		
		# Extract mathematical formulas
		formula_matches = re.findall(r'\[MATH\]\s*(.*?)\s*\[/MATH\]', text)
		structure['formulas'] = [match.strip() for match in formula_matches]
		
		# Extract definitions
		definition_matches = re.findall(r'[Dd]efinition[:\.]?\s*(.*?)(?=\n|$)', text)
		structure['definitions'] = [match.strip() for match in definition_matches]
		
		# Extract examples
		example_matches = re.findall(r'[Ee]xample[:\.]?\s*(.*?)(?=\n|$)', text)
		structure['examples'] = [match.strip() for match in example_matches]
		
		# Extract problems/exercises
		problem_matches = re.findall(r'[Pp]roblem\s*\d*[:\.]?\s*(.*?)(?=\n|$)', text)
		exercise_matches = re.findall(r'[Ee]xercise\s*\d*[:\.]?\s*(.*?)(?=\n|$)', text)
		structure['problems'] = [match.strip() for match in problem_matches + exercise_matches]
		
		return structure
