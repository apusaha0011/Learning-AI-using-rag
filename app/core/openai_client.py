from openai import OpenAI
import os
import time
import logging

logger = logging.getLogger(__name__)

class OpenAIClient:
	def __init__(self, api_key=None):
		self.api_key = api_key or os.getenv('OPENAI_API_KEY')
		if not self.api_key:
			raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable.")
		self.client = OpenAI(api_key=self.api_key)

	def get_embedding(self, text, model="text-embedding-ada-002"):
		response = self.client.embeddings.create(input=text, model=model)
		return response.data[0].embedding

	def generate_content(self, prompt, model="gpt-4", max_tokens=512, temperature=0.7):
		response = self.client.chat.completions.create(
			model=model,
			messages=[{"role": "user", "content": prompt}],
			max_tokens=max_tokens,
			temperature=temperature
		)
		return response.choices[0].message.content

	def chat_completion(self, messages, model="gpt-3.5-turbo", max_tokens=2000, temperature=0.1, retries=3):
		"""
		Create chat completion with cost optimization and rate limiting
		Uses cheaper models by default for cost efficiency
		"""
		for attempt in range(retries):
			try:
				response = self.client.chat.completions.create(
					model=model,
					messages=messages,
					max_tokens=max_tokens,
					temperature=temperature
				)
				return response.choices[0].message.content
			except Exception as e:
				if "rate_limit_exceeded" in str(e) or "429" in str(e):
					wait_time = min(30, (2 ** attempt) * 2)  # Reduced wait time
					logger.warning(f"Rate limit hit, waiting {wait_time} seconds... (attempt {attempt + 1})")
					time.sleep(wait_time)
					continue
				elif "Request too large" in str(e):
					logger.error(f"Request too large: {e}")
					raise Exception("Content too large for processing. Please use RAG chunking.")
				else:
					logger.error(f"OpenAI API error: {e}")
					raise e
		
		raise Exception(f"Failed to complete request after {retries} attempts")

	def generate_with_chunked_context(self, base_prompt, context_chunks, max_context_tokens=4000, model="gpt-3.5-turbo"):
		"""
		Generate content using chunked context with cost optimization
		Uses gpt-3.5-turbo by default (20x cheaper than GPT-4)
		"""
		# Combine chunks up to token limit (smaller for cost efficiency)
		combined_context = ""
		estimated_tokens = 0
		
		for chunk in context_chunks:
			chunk_tokens = len(chunk.split()) * 1.3  # Rough token estimation
			if estimated_tokens + chunk_tokens > max_context_tokens:
				break
			combined_context += chunk + "\n\n"
			estimated_tokens += chunk_tokens
		
		final_prompt = base_prompt.replace("{context}", combined_context[:max_context_tokens*3])  # Reduced character limit
		
		return self.chat_completion([
			{"role": "system", "content": "You are an expert educational content creator. Generate accurate, comprehensive content based on the provided context."},
			{"role": "user", "content": final_prompt}
		], max_tokens=1500, temperature=0.1, model=model)  # Reduced max tokens

	def generate_cheap_content(self, prompt, model="gpt-3.5-turbo", max_tokens=1000, temperature=0.1):
		"""
		Generate content using the cheapest model available
		"""
		response = self.client.chat.completions.create(
			model=model,
			messages=[{"role": "user", "content": prompt}],
			max_tokens=max_tokens,
			temperature=temperature
		)
		return response.choices[0].message.content
