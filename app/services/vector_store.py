from app.core.faiss_manager import FAISSManager
from app.core.openai_client import OpenAIClient
from app.models.document import ChunkModel
from app.database import db
import numpy as np
import hashlib
import logging

logger = logging.getLogger(__name__)


class VectorStore:
    def __init__(self, dim=1536, index_path="./vector_indexes/default.index"):
        self.manager = FAISSManager(dim, index_path)
        self.openai_client = OpenAIClient()
        self.chunks_collection = db.chunks
        self.index_path = index_path

    def _fingerprint(self, text: str) -> str:
        return hashlib.sha256(text.encode('utf-8')).hexdigest()

    def add_document_chunks(self, chunks: list[ChunkModel]):
        """
        Add document chunks with embeddings to vector store and MongoDB.

        This method is idempotent: it computes a fingerprint for each chunk's text
        and skips insertion for chunks that already exist in MongoDB. Only new
        chunks are embedded and added to FAISS.
        
        CRITICAL: Maintains proper mapping between FAISS index positions and MongoDB chunk_order.
        """
        new_docs = []
        new_embeddings = []
        new_chunks = []

        # Get current FAISS index size to assign proper indices
        current_faiss_index = self.manager.get_vector_count()
        logger.info(f"Current FAISS index size: {current_faiss_index}")

        # First check existing fingerprints and prepare new documents
        for chunk in chunks:
            fp = self._fingerprint(chunk.chunkText)
            existing = self.chunks_collection.find_one({"fingerprint": fp})
            if existing:
                # Populate metadata from existing record
                chunk.mongodb_id = str(existing.get("_id"))
                chunk.indexedInFaiss = bool(existing.get("indexedInFaiss", True))
                chunk.chunk_order = existing.get("chunk_order", -1)
                # If embedding already stored in DB record, attach it for return
                if existing.get('vectorEmbedding'):
                    chunk.vectorEmbedding = existing.get('vectorEmbedding')
                logger.debug(f"Chunk already exists with fingerprint {fp[:16]}...")
                continue

            # Need to create embedding for this new chunk
            embedding = self.openai_client.get_embedding(chunk.chunkText)
            chunk.vectorEmbedding = embedding
            
            # Assign FAISS index position
            chunk.chunk_order = current_faiss_index + len(new_embeddings)

            doc = chunk.dict()
            doc['fingerprint'] = fp
            # Remove empty mongodb_id if present
            doc.pop('mongodb_id', None)

            new_docs.append(doc)
            new_embeddings.append(embedding)
            new_chunks.append(chunk)

        # Add new embeddings to FAISS (if any)
        if new_embeddings:
            embeddings_array = np.array(new_embeddings).astype('float32')
            self.manager.add_vectors(embeddings_array)
            logger.info(f"Added {len(new_embeddings)} new vectors to FAISS index")

        # Insert new docs into MongoDB
        if new_docs:
            result = self.chunks_collection.insert_many(new_docs)
            for i, chunk in enumerate(new_chunks):
                chunk.mongodb_id = str(result.inserted_ids[i])
                chunk.indexedInFaiss = True
            logger.info(f"Inserted {len(new_docs)} new chunks into MongoDB")

        return chunks

    def search_similar(self, query_text, top_k=5, metadata_filter=None):
        """
        Search for similar chunks using text query.
        
        IMPROVED: Better chunk retrieval using FAISS index positions.
        If chunks not found (index/DB mismatch), returns empty to trigger fallback.
        """
        query_embedding = self.openai_client.get_embedding(query_text)
        indices, distances = self.manager.search(query_embedding, top_k)
        
        if len(indices) == 0:
            logger.warning("No results from FAISS search")
            return [], []
        
        # Retrieve chunk metadata from MongoDB using chunk_order (FAISS index position)
        chunks = []
        not_found_count = 0
        
        for idx, distance in zip(indices, distances):
            query_filter = {"chunk_order": int(idx)}
            if metadata_filter:
                query_filter.update(metadata_filter)
            
            chunk = self.chunks_collection.find_one(query_filter)
            
            if chunk:
                chunk['similarity_distance'] = float(distance)
                chunks.append(chunk)
            else:
                not_found_count += 1
                logger.debug(f"No chunk found for FAISS index {idx} with filter {query_filter}")
        
        # If more than half the chunks not found, FAISS index is likely stale
        if not_found_count > top_k / 2:
            logger.warning(f"⚠️ FAISS index appears stale ({not_found_count}/{top_k} chunks not found). Consider rebuilding index.")
            logger.warning(f"💡 Falling back to keyword search instead of vector search.")
            return [], []  # Return empty to trigger fallback
        
        logger.info(f"Retrieved {len(chunks)} chunks from vector search (requested top_k={top_k})")
        return chunks, distances

    def rebuild_index_from_mongodb(self):
        """
        Rebuild FAISS index from MongoDB chunks.
        Useful for recovery if index file is corrupted or lost.
        """
        logger.info("Rebuilding FAISS index from MongoDB...")
        
        # Get all chunks ordered by chunk_order
        all_chunks = list(self.chunks_collection.find(
            {"vectorEmbedding": {"$exists": True}},
            sort=[("chunk_order", 1)]
        ))
        
        if not all_chunks:
            logger.warning("No chunks with embeddings found in MongoDB")
            return 0
        
        # Extract embeddings and rebuild index
        embeddings = []
        for chunk in all_chunks:
            if chunk.get('vectorEmbedding'):
                embeddings.append(chunk['vectorEmbedding'])
        
        if embeddings:
            embeddings_array = np.array(embeddings).astype('float32')
            # Reset index
            self.manager.index.reset()
            self.manager.add_vectors(embeddings_array)
            logger.info(f"Rebuilt FAISS index with {len(embeddings)} vectors")
            return len(embeddings)
        
        return 0

    def add(self, vectors):
        self.manager.add_vectors(vectors)

    def search(self, query_vector, top_k=5):
        return self.manager.search(query_vector, top_k)