
# LangChain integration for advanced RAG
from .faiss_manager import FAISSManager
from .openai_client import OpenAIClient

from langchain_openai import OpenAIEmbeddings, OpenAI
from langchain_community.vectorstores.faiss import FAISS
from langchain.chains import RetrievalQA
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.prompts import PromptTemplate

class RAGPipeline:
	def __init__(self, faiss_manager: FAISSManager, openai_client: OpenAIClient):
		self.faiss_manager = faiss_manager
		self.openai_client = openai_client
		self.embeddings = OpenAIEmbeddings()
		self.llm = OpenAI()
		self.vectorstore = None


	def build_vectorstore(self, texts, metadatas=None, chunk_size=1024, chunk_overlap=100):
		# Use advanced semantic chunking
		splitter = RecursiveCharacterTextSplitter(
			chunk_size=chunk_size,
			chunk_overlap=chunk_overlap
		)
		docs = splitter.create_documents(texts, metadatas=metadatas)
		self.vectorstore = FAISS.from_documents(docs, self.embeddings)
		return self.vectorstore


	def retrieve(self, query, top_k=5, metadata_filter=None):
		if not self.vectorstore:
			raise ValueError("Vectorstore not built. Call build_vectorstore first.")
		if metadata_filter:
			docs = self.vectorstore.similarity_search_with_score(query, k=top_k, filter=metadata_filter)
		else:
			docs = self.vectorstore.similarity_search(query, k=top_k)
		return docs


	def generate(self, query, context=None, prompt_type="default"):
		if not self.vectorstore:
			raise ValueError("Vectorstore not built. Call build_vectorstore first.")
		# Custom prompt templates for best output
		if prompt_type == "quiz":
			template = PromptTemplate(
				input_variables=["context", "query"],
				template="""
				Role: Expert educational content creator
				Task: Generate high-quality quiz questions for the following query.
				Context: {context}
				Query: {query}
				Requirements:
				- Follow curriculum objectives strictly
				- Use appropriate question types and difficulty
				- Include step-by-step solutions and Bloom's taxonomy
				Output: JSON with question, options, answer, explanation, difficulty, points
				"""
			)
		elif prompt_type == "notes":
			template = PromptTemplate(
				input_variables=["context", "query"],
				template="""
				Role: Educational content specialist
				Task: Create comprehensive notes for the following query.
				Context: {context}
				Query: {query}
				Requirements:
				- Academic writing style
				- Clear section organization
				- Key concept highlighting
				- Cross-references to related topics
				- Learning objective alignment
				- Examples and applications
				Output: Structured markdown with metadata
				"""
			)
		else:
			template = PromptTemplate(
				input_variables=["context", "query"],
				template="""
				Context: {context}
				Question: {query}
				Answer:
				"""
			)
		chain = RetrievalQA.from_chain_type(
			llm=self.llm,
			retriever=self.vectorstore.as_retriever(),
			return_source_documents=True,
			chain_type_kwargs={"prompt": template}
		)
		result = chain({"query": query, "context": context or ""})
		return result['result']
