import json
import logging
from dataclasses import dataclass
from typing import Optional

from app.config import settings
from app.embeddings import cosine_similarity

try:
	import redis
except ImportError:  # pragma: no cover - optional dependency
	redis = None


logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
	question: str
	answer: str
	embedding: list[float]


class SemanticCache:
	def __init__(self) -> None:
		self._memory_store: list[CacheEntry] = []
		self._redis_client = None
		self._redis_available = False

		if redis is not None and settings.redis_enabled and settings.redis_url:
			try:
				self._redis_client = redis.from_url(
					settings.redis_url,
					decode_responses=True,
					socket_connect_timeout=settings.redis_connect_timeout_seconds,
					socket_timeout=settings.redis_socket_timeout_seconds,
				)
				self._redis_client.ping()
				self._redis_available = True
				logger.info("Redis cache connected")
			except Exception as exc:  # pragma: no cover - network/runtime dependent
				self._redis_client = None
				self._redis_available = False
				logger.warning("Redis cache unavailable; using in-memory fallback: %s", exc)

	def search(self, embedding: list[float]) -> tuple[Optional[CacheEntry], float]:
		best_entry = None
		best_score = 0.0
		entries = self._iter_entries()

		for entry in entries:
			score = cosine_similarity(embedding, entry.embedding)
			if score > best_score:
				best_entry = entry
				best_score = score

		if self._redis_available:
			logger.info("Redis cache lookup complete: entries_scanned=%s best_score=%.4f", len(entries), best_score)
		else:
			logger.info("Memory cache lookup complete: entries_scanned=%s best_score=%.4f", len(entries), best_score)

		return best_entry, best_score

	def save(self, question: str, answer: str, embedding: list[float]) -> None:
		entry = CacheEntry(question=question, answer=answer, embedding=embedding)
		self._memory_store.append(entry)

		if self._redis_client is None or not self._redis_available:
			logger.info("Redis store skipped; saved to in-memory fallback")
			return

		payload = json.dumps(
			{"question": question, "answer": answer, "embedding": embedding},
			separators=(",", ":"),
		)
		try:
			self._redis_client.rpush(self._redis_key(), payload)
			logger.info("Redis store success")
		except Exception as exc:  # pragma: no cover - network/runtime dependent
			self._redis_available = False
			logger.warning("Redis store failed; kept entry in memory fallback: %s", exc)

	def _iter_entries(self) -> list[CacheEntry]:
		if self._redis_client is None or not self._redis_available:
			return list(self._memory_store)

		entries: list[CacheEntry] = []

		try:
			raw_entries = self._redis_client.lrange(self._redis_key(), 0, -1)
		except Exception as exc:  # pragma: no cover - network/runtime dependent
			self._redis_available = False
			logger.warning("Redis lookup failed; falling back to memory: %s", exc)
			return list(self._memory_store)

		for raw_entry in raw_entries:
			try:
				payload = json.loads(raw_entry)
				entries.append(
					CacheEntry(
						question=payload.get("question", ""),
						answer=payload.get("answer", ""),
						embedding=payload.get("embedding", []),
					)
				)
			except (TypeError, json.JSONDecodeError):
				continue

		return entries

	def _redis_key(self) -> str:
		return f"{settings.cache_namespace}:entries"
