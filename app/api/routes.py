import logging

from fastapi import APIRouter, HTTPException

from app.embeddings import EmbeddingModelError
from app.metrics import collector
from app.models import QueryRequest, QueryResponse
from app.providers.base import ProviderError
from app.services import InferencePipeline
from app.services.health import check_health

from app.services.logging_config import log_event

logger = logging.getLogger(__name__)

router = APIRouter()
pipeline = InferencePipeline()


@router.get("/")
def root():
	return {"message": "Semantic LLM Gateway Running"}


@router.get("/metrics")
def get_metrics():
	return collector.snapshot()


@router.get("/health")
def health():
	result = check_health()
	return result



@router.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
	log_event("incoming_request", question=request.question)
	try:
		result = pipeline.run_query(request.question)
	except EmbeddingModelError as exc:
		log_event("embedding_error", level="ERROR", error=str(exc))
		raise HTTPException(status_code=500, detail=str(exc)) from exc
	except ProviderError as exc:
		log_event("provider_error", level="ERROR", error=str(exc))
		raise HTTPException(status_code=502, detail=str(exc)) from exc

	is_cache_hit = result.cache_hit in ("exact", "semantic")
	source = "cache" if is_cache_hit else "llm"

	return QueryResponse(
		answer=result.answer,
		cache_hit=is_cache_hit,
		similarity_score=result.similarity_score,
		source=source,
	)
