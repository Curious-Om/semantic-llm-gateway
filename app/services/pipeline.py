import logging
import time
from dataclasses import dataclass
from typing import Optional

from app.config import settings
from app.services.logging_config import log_event
from app.services.normalization import normalize
from app.cache.exact import ExactCache
from app.cache.semantic import SemanticCache
from app.cache.storage import CacheStorage
from app.embeddings import embed_text
from app.providers.router import get_provider
from app.models import CacheEntry


@dataclass
class PipelineResult:
	answer: str
	cache_hit: str  # "exact", "semantic", or "none"
	similarity_score: float
	provider_used: Optional[str] = None


class InferencePipeline:
	"""
	Central orchestrator coordinating request normalization, exact cache,
	semantic cache, embedding generation, provider routing, and persistence.
	"""

	def __init__(
		self,
		storage: Optional[CacheStorage] = None,
		exact_cache: Optional[ExactCache] = None,
		semantic_cache: Optional[SemanticCache] = None,
	) -> None:
		self.storage = storage if storage is not None else CacheStorage()
		self.exact_cache = exact_cache if exact_cache is not None else ExactCache(self.storage)
		self.semantic_cache = semantic_cache if semantic_cache is not None else SemanticCache(self.storage)

	def run_query(self, question: str, on_event_callback=None) -> PipelineResult:
		"""
		Executes the full 10-step request flow:
		1. Accept question.
		2. Normalize.
		3. Check exact cache.
		4. Embed if exact cache misses.
		5. Check semantic cache.
		6. Resolve provider on cache miss.
		7. Call provider with retry.
		8. Persist to exact & semantic caches.
		9. Milestone 3 hook point.
		10. Return result.
		"""
		_logger = logging.getLogger(__name__)
		request_start = time.time()
		from app.metrics import collector

		# Step 1: Accept request question
		log_event("request_received", question=question)

		# Step 2: Request Normalization
		normalized_question = normalize(question)
		log_event("normalization_complete", original_question=question, normalized_question=normalized_question)

		# Step 3: Exact Cache Lookup
		exact_entry = self.exact_cache.get(normalized_question)
		is_exact_hit = exact_entry is not None
		log_event("exact_cache_lookup", hit=is_exact_hit)

		if is_exact_hit and exact_entry is not None:
			# Milestone 3 Hook (Exact Cache Hit)
			if on_event_callback:
				on_event_callback("exact_hit", normalized_question=normalized_question)
			elapsed_ms = (time.time() - request_start) * 1000
			log_event("request_completed", cache_hit="exact", source="cache", similarity_score=1.0)
			try:
				collector.record_cache_result(layer="exact", hit=True)
				collector.record_request(success=True, latency_ms=elapsed_ms)
			except Exception:
				_logger.debug("Metrics recording error", exc_info=True)
			return PipelineResult(
				answer=exact_entry.answer,
				cache_hit="exact",
				similarity_score=1.0,
				provider_used=None,
			)

		# Step 4: Generate Embedding (only on exact cache miss)
		embedding = embed_text(normalized_question)

		# Step 5: Semantic Cache Lookup
		semantic_entry, score = self.semantic_cache.search(embedding)
		is_semantic_hit = semantic_entry is not None and score >= settings.similarity_threshold
		log_event("semantic_cache_lookup", hit=is_semantic_hit, similarity_score=score)

		if is_semantic_hit and semantic_entry is not None:
			# Optimization: Write to exact cache for future identical hits
			exact_entry_from_semantic = CacheEntry(
				question=question,
				answer=semantic_entry.answer,
				embedding=embedding,
				created_at=semantic_entry.created_at,
				expires_at=semantic_entry.expires_at,
				hit_count=semantic_entry.hit_count,
			)
			self.exact_cache.set(normalized_question, exact_entry_from_semantic)

			# Milestone 3 Hook (Semantic Cache Hit)
			if on_event_callback:
				on_event_callback("semantic_hit", normalized_question=normalized_question, score=score)

			elapsed_ms = (time.time() - request_start) * 1000
			log_event("request_completed", cache_hit="semantic", source="cache", similarity_score=score)
			try:
				collector.record_cache_result(layer="semantic", hit=True)
				collector.record_request(success=True, latency_ms=elapsed_ms)
			except Exception:
				_logger.debug("Metrics recording error", exc_info=True)
			return PipelineResult(
				answer=semantic_entry.answer,
				cache_hit="semantic",
				similarity_score=score,
				provider_used=None,
			)

		# Step 6: Provider Router (on cache miss)
		provider = get_provider()
		provider_name = settings.active_provider
		log_event("provider_request", provider=provider_name)

		# Step 7: Provider Inference (with retry)
		provider_start = time.time()
		provider_success = False
		try:
			answer = provider.generate(question)
			provider_success = True
		except Exception:
			elapsed_ms = (time.time() - request_start) * 1000
			provider_latency_ms = (time.time() - provider_start) * 1000
			try:
				collector.record_cache_result(layer="semantic", hit=False)
				collector.record_provider_call(provider=provider_name, latency_ms=provider_latency_ms, success=False, retries=0)
				collector.record_request(success=False, latency_ms=elapsed_ms)
			except Exception:
				_logger.debug("Metrics recording error", exc_info=True)
			raise
		provider_latency_ms = (time.time() - provider_start) * 1000

		# Step 8: Cache Persistence (both exact and semantic caches)
		# 8a: Persist to Exact Cache
		now = time.time()
		ttl_seconds = settings.cache_ttl_seconds
		expires_at = now + ttl_seconds if ttl_seconds > 0 else 0.0

		new_exact_entry = CacheEntry(
			question=question,
			answer=answer,
			embedding=embedding,
			created_at=now,
			expires_at=expires_at,
			hit_count=0,
		)
		self.exact_cache.set(normalized_question, new_exact_entry)

		# 8b: Persist to Semantic Cache
		self.semantic_cache.save(question, answer, embedding)
		log_event("cache_persistence", exact=True, semantic=True)

		# Milestone 3 Hook (Provider Inference / Cache Miss)
		if on_event_callback:
			on_event_callback("cache_miss", provider=provider_name)

		# Step 10: Return Result
		elapsed_ms = (time.time() - request_start) * 1000
		log_event("request_completed", cache_hit="none", source="llm", provider_used=provider_name, similarity_score=score)
		try:
			collector.record_cache_result(layer="semantic", hit=False)
			collector.record_provider_call(provider=provider_name, latency_ms=provider_latency_ms, success=True, retries=0)
			collector.record_request(success=True, latency_ms=elapsed_ms)
		except Exception:
			_logger.debug("Metrics recording error", exc_info=True)
		return PipelineResult(
			answer=answer,
			cache_hit="none",
			similarity_score=score,
			provider_used=provider_name,
		)
