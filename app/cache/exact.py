import hashlib
import time
from typing import Optional

from app.cache.storage import CacheStorage
from app.config import settings
from app.models import CacheEntry


class ExactCache:
	"""
	Exact-match cache for O(1) constant-time lookup on normalized requests.
	Does not perform embedding generation or vector similarity searches.
	Enforces TTL expiration and hit_count updates.
	"""

	def __init__(self, storage: Optional[CacheStorage] = None) -> None:
		self._storage = storage if storage is not None else CacheStorage()

	def get(self, normalized_request: str) -> Optional[CacheEntry]:
		"""
		Retrieve an exact match CacheEntry for the normalized request string.
		Returns None if no exact match exists or if the entry has expired.
		Increments hit_count on a successful hit.
		"""
		key = self._redis_key(normalized_request)
		entries = self._storage.read_all(key)
		if not entries:
			return None

		raw_payload = dict(entries[-1])
		now = time.time()
		expires_at = float(raw_payload.get("expires_at", 0.0))

		# Enforce expiration
		if expires_at > 0.0 and now > expires_at:
			# Lazy purge expired key
			self._storage.delete(key)
			return None

		# Increment hit_count on successful hit
		hit_count = int(raw_payload.get("hit_count", 0)) + 1
		raw_payload["hit_count"] = hit_count

		# Persist updated entry with incremented hit_count
		self._storage.set_all(key, [raw_payload])

		return CacheEntry(
			question=raw_payload.get("question", ""),
			answer=raw_payload.get("answer", ""),
			embedding=raw_payload.get("embedding", []),
			created_at=float(raw_payload.get("created_at", 0.0)),
			expires_at=expires_at,
			hit_count=hit_count,
		)

	def set(self, normalized_request: str, entry: CacheEntry) -> None:
		"""
		Store an exact match CacheEntry for the normalized request string.
		Calculates creation and expiration timestamps if missing.
		"""
		key = self._redis_key(normalized_request)
		now = time.time()
		created_at = entry.created_at if entry.created_at > 0.0 else now
		expires_at = (
			entry.expires_at
			if entry.expires_at > 0.0
			else (now + settings.cache_ttl_seconds if settings.cache_ttl_seconds > 0 else 0.0)
		)

		payload = {
			"question": entry.question,
			"answer": entry.answer,
			"embedding": entry.embedding,
			"created_at": created_at,
			"expires_at": expires_at,
			"hit_count": entry.hit_count,
		}
		self._storage.set_all(key, [payload])

	def _redis_key(self, normalized_request: str) -> str:
		request_hash = hashlib.sha256(normalized_request.encode("utf-8")).hexdigest()
		return f"{settings.cache_namespace}:exact:{request_hash}"
