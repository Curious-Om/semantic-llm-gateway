import json
import logging
from collections import defaultdict
from typing import Any

from app.config import settings

try:
	import redis
except ImportError:  # pragma: no cover - optional dependency
	redis = None

logger = logging.getLogger(__name__)


class CacheStorage:
	"""
	Generic persistence storage abstraction supporting Redis storage
	with seamless in-memory fallback for key-value dictionary lists.
	"""

	def __init__(self) -> None:
		self._memory_store: dict[str, list[dict[str, Any]]] = defaultdict(list)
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

	@property
	def is_redis_available(self) -> bool:
		return self._redis_available

	def append(self, key: str, value: dict[str, Any]) -> None:
		"""
		Append a JSON-serializable dictionary payload to the specified storage key.
		"""
		self._memory_store[key].append(value)

		if self._redis_client is None or not self._redis_available:
			logger.info("Redis store skipped; saved to in-memory fallback")
			return

		try:
			payload = json.dumps(value, separators=(",", ":"))
			self._redis_client.rpush(key, payload)
			logger.info("Redis store success")
		except Exception as exc:  # pragma: no cover - network/runtime dependent
			self._redis_available = False
			logger.warning("Redis store failed; kept entry in memory fallback: %s", exc)

	def read_all(self, key: str) -> list[dict[str, Any]]:
		"""
		Retrieve all dictionary payloads associated with the specified storage key.
		"""
		if self._redis_client is None or not self._redis_available:
			return list(self._memory_store.get(key, []))

		try:
			raw_entries = self._redis_client.lrange(key, 0, -1)
		except Exception as exc:  # pragma: no cover - network/runtime dependent
			self._redis_available = False
			logger.warning("Redis lookup failed; falling back to memory: %s", exc)
			return list(self._memory_store.get(key, []))

		entries: list[dict[str, Any]] = []
		for raw_entry in raw_entries:
			try:
				payload = json.loads(raw_entry)
				if isinstance(payload, dict):
					entries.append(payload)
			except (TypeError, json.JSONDecodeError):
				continue

		return entries

	def delete(self, key: str) -> None:
		"""
		Delete the specified storage key from memory and Redis.
		"""
		self._memory_store.pop(key, None)

		if self._redis_client is None or not self._redis_available:
			return

		try:
			self._redis_client.delete(key)
		except Exception as exc:  # pragma: no cover - network/runtime dependent
			self._redis_available = False
			logger.warning("Redis delete failed: %s", exc)

	def set_all(self, key: str, values: list[dict[str, Any]]) -> None:
		"""
		Overwrite the storage payload list for the specified storage key.
		"""
		self._memory_store[key] = list(values)

		if self._redis_client is None or not self._redis_available:
			return

		try:
			self._redis_client.delete(key)
			if values:
				payloads = [json.dumps(val, separators=(",", ":")) for val in values]
				self._redis_client.rpush(key, *payloads)
		except Exception as exc:  # pragma: no cover - network/runtime dependent
			self._redis_available = False
			logger.warning("Redis set_all failed: %s", exc)
