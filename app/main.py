import logging

from fastapi import FastAPI, HTTPException

from app.cache import SemanticCache
from app.config import settings
from app.embeddings import EmbeddingModelError, embed_text, initialize_model
from app.llm import GeminiLLMError, generate_answer
from app.models import QueryRequest, QueryResponse

logger = logging.getLogger("semantic_cache")

app = FastAPI()
cache = SemanticCache()


@app.on_event("startup")
def load_embedding_model() -> None:
	try:
		initialize_model()
	except EmbeddingModelError as exc:
		raise RuntimeError("Embedding model failed to load") from exc


@app.get("/")
def root():
	return {"message": "Semantic LLM Gateway Running"}


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
	logger.info("Incoming question: %s", request.question)
	try:
		embedding = embed_text(request.question)
	except EmbeddingModelError as exc:
		raise HTTPException(status_code=500, detail=str(exc)) from exc
	cached_entry, score = cache.search(embedding)
	logger.info("Similarity score: %.4f", score)
	if cached_entry is not None:
		logger.info("Matched cached question: %s", cached_entry.question)

	if cached_entry and score >= settings.similarity_threshold:
		logger.info("Cache hit")
		return QueryResponse(
			answer=cached_entry.answer,
			cache_hit=True,
			similarity_score=score,
			source="cache",
		)

	logger.info("Cache miss")

	try:
		answer = generate_answer(request.question)
	except GeminiLLMError as exc:
		raise HTTPException(status_code=502, detail=str(exc)) from exc

	cache.save(request.question, answer, embedding)
	return QueryResponse(
		answer=answer,
		cache_hit=False,
		similarity_score=score,
		source="llm",
	)
