import faiss
import numpy as np
import os
import logging

logger = logging.getLogger(__name__)

class FAISSManager:
	def __init__(self, dim, index_path):
		self.dim = dim
		self.index_path = index_path
		self.current_index_size = 0
		
		# Ensure directory exists for index file
		index_dir = os.path.dirname(index_path)
		if index_dir and not os.path.exists(index_dir):
			os.makedirs(index_dir, exist_ok=True)
			logger.info(f"Created index directory: {index_dir}")
		
		# Load existing index or create new one
		if os.path.exists(index_path):
			try:
				self.index = faiss.read_index(index_path)
				self.current_index_size = self.index.ntotal
				logger.info(f"Loaded existing FAISS index from {index_path} with {self.current_index_size} vectors")
			except Exception as e:
				logger.error(f"Failed to load FAISS index from {index_path}: {e}. Creating new index.")
				self.index = faiss.IndexFlatL2(dim)
				self.current_index_size = 0
		else:
			self.index = faiss.IndexFlatL2(dim)
			self.current_index_size = 0
			logger.info(f"Created new FAISS index at {index_path}")

	def add_vectors(self, vectors, ids=None):
		"""Add vectors to FAISS index and persist to disk"""
		vectors = np.array(vectors).astype('float32')
		if len(vectors.shape) == 1:
			vectors = vectors.reshape(1, -1)
		
		self.index.add(vectors)
		self.current_index_size += vectors.shape[0]
		
		# Always save after adding vectors
		self.save()
		logger.info(f"Added {vectors.shape[0]} vectors to FAISS index. Total: {self.current_index_size}")

	def search(self, query_vector, top_k=5):
		"""Search for similar vectors in the index"""
		if self.index.ntotal == 0:
			logger.warning("FAISS index is empty, returning empty results")
			return np.array([]), np.array([])
		
		query_vector = np.array(query_vector).astype('float32').reshape(1, -1)
		# Limit top_k to available vectors
		actual_k = min(top_k, self.index.ntotal)
		D, I = self.index.search(query_vector, actual_k)
		return I[0], D[0]

	def save(self):
		"""Persist FAISS index to disk"""
		try:
			faiss.write_index(self.index, self.index_path)
			logger.info(f"Successfully saved FAISS index to {self.index_path} with {self.index.ntotal} vectors")
		except Exception as e:
			logger.error(f"Failed to save FAISS index to {self.index_path}: {e}")
			raise
	
	def get_vector_count(self):
		"""Get the number of vectors in the index"""
		return self.index.ntotal
