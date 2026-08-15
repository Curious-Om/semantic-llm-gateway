import logging
import time
from typing import Optional

from app.cache.storage import CacheStorage
from app.config import settings
from app.embeddings import cosine_similarity
from app.models import CacheEntry

logger = logging.getLogger(__name__)


class SemanticCache:
	"""
	Semantic cache performing best-match vector similarity retrieval over persistent storage.
	Enforces TTL expiration, lazy purging of expired entries, and hit_count updates.
	"""

	def __init__(self, storage: Optional[CacheStorage] = None) -> None:
		self._storage = storage if storage is not None else CacheStorage()

	def search(self, embedding: list[float]) -> tuple[Optional[CacheEntry], float]:
		"""
		Perform a linear best-match vector similarity search over valid, non-expired cached entries.
		Lazily purges expired entries encountered during search.
		Increments hit_count on a successful hit.
		Returns (best_entry, best_score).
		"""
		key = self._redis_key()
		raw_entries = self._storage.read_all(key)
		now = time.time()

		valid_raw_entries: list[dict] = []
		valid_entries: list[CacheEntry] = []
		expired_count = 0

		# Filter out expired entries
		for raw_entry in raw_entries:
			expires_at = float(raw_entry.get("expires_at", 0.0))
			if expires_at > 0.0 and now > expires_at:
				expired_count += 1
				continue
			valid_raw_entries.append(raw_entry)
			valid_entries.append(
				CacheEntry(
					question=raw_entry.get("question", ""),
					answer=raw_entry.get("answer", ""),
					embedding=raw_entry.get("embedding", []),
					created_at=float(raw_entry.get("created_at", 0.0)),
					expires_at=expires_at,
					hit_count=int(raw_entry.get("hit_count", 0)),
				)
			)

		best_index = -1
		best_score = 0.0

		for idx, entry in enumerate(valid_entries):
			score = cosine_similarity(embedding, entry.embedding)
			if score > best_score:
				best_index = idx
				best_score = score

		best_entry: Optional[CacheEntry] = None
		if best_index >= 0:
			best_entry = valid_entries[best_index]
			# Increment hit_count
			best_entry.hit_count += 1
			valid_raw_entries[best_index]["hit_count"] = best_entry.hit_count

		# If any entries expired or a hit count was incremented, persist updated list
		if expired_count > 0 or best_index >= 0:
			self._storage.set_all(key, valid_raw_entries)

		if self._storage.is_redis_available:
			logger.info(
				"Redis cache lookup complete: entries_scanned=%s expired_purged=%s best_score=%.4f",
				len(raw_entries),
				expired_count,
				best_score,
			)
		else:
			logger.info(
				"Memory cache lookup complete: entries_scanned=%s expired_purged=%s best_score=%.4f",
				len(raw_entries),
				expired_count,
				best_score,
			)

		return best_entry, best_score

	def save(self, question: str, answer: str, embedding: list[float]) -> None:
		"""
		Save a new question, answer, and embedding to the semantic cache.
		Calculates creation and expiration timestamps automatically.
		"""
		now = time.time()
		expires_at = now + settings.cache_ttl_seconds if settings.cache_ttl_seconds > 0 else 0.0
		entry = CacheEntry(
			question=question,
			answer=answer,
			embedding=embedding,
			created_at=now,
			expires_at=expires_at,
			hit_count=0,
		)
		payload = {
			"question": entry.question,
			"answer": entry.answer,
			"embedding": entry.embedding,
			"created_at": entry.created_at,
			"expires_at": entry.expires_at,
			"hit_count": entry.hit_count,
		}
		self._storage.append(self._redis_key(), payload)

	def _redis_key(self) -> str:
		return f"{settings.cache_namespace}:entries"
