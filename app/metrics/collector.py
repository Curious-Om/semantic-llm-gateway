import threading
from typing import Any, Dict


class MetricsCollector:
	"""
	Thread-safe in-process metrics collector that aggregates gateway operations.
	"""

	def __init__(self) -> None:
		self._lock = threading.Lock()

		# Initialize metrics
		self._total_requests = 0
		self._successful_requests = 0
		self._failed_requests = 0

		self._exact_cache_hits = 0
		self._semantic_cache_hits = 0
		self._cache_misses = 0

		self._provider_requests = 0
		self._provider_failures = 0
		self._retry_count = 0

		# Latency statistics
		self._request_latencies = []

		# Optimization metrics
		self._provider_calls_avoided = 0

	def record_request(self, success: bool, latency_ms: float) -> None:
		"""
		Record total request outcome and execution latency.
		"""
		with self._lock:
			self._total_requests += 1
			if success:
				self._successful_requests += 1
			else:
				self._failed_requests += 1
			self._request_latencies.append(latency_ms)

	def record_cache_result(self, layer: str, hit: bool) -> None:
		"""
		Record cache lookup results (exact or semantic layers).
		"""
		with self._lock:
			if layer == "exact":
				if hit:
					self._exact_cache_hits += 1
					self._provider_calls_avoided += 1
			elif layer == "semantic":
				if hit:
					self._semantic_cache_hits += 1
					self._provider_calls_avoided += 1
				else:
					self._cache_misses += 1

	def record_provider_call(
		self, provider: str, latency_ms: float, success: bool, retries: int
	) -> None:
		"""
		Record provider invocation outcome, latency, and retries.
		"""
		with self._lock:
			self._provider_requests += 1
			if not success:
				self._provider_failures += 1
			self._retry_count += retries

	def snapshot(self) -> Dict[str, Any]:
		"""
		Return a copy of the current aggregate metric values.
		"""
		with self._lock:
			total_lat = len(self._request_latencies)
			if total_lat > 0:
				min_lat = min(self._request_latencies)
				max_lat = max(self._request_latencies)
				avg_lat = sum(self._request_latencies) / total_lat
			else:
				min_lat = 0.0
				max_lat = 0.0
				avg_lat = 0.0

			# Calculate cache hit rate safely
			total_cache_lookups = (
				self._exact_cache_hits + self._semantic_cache_hits + self._cache_misses
			)
			cache_hit_rate = (
				(self._exact_cache_hits + self._semantic_cache_hits) / total_cache_lookups
				if total_cache_lookups > 0
				else 0.0
			)

			return {
				"total_requests": self._total_requests,
				"successful_requests": self._successful_requests,
				"failed_requests": self._failed_requests,
				"exact_cache_hits": self._exact_cache_hits,
				"semantic_cache_hits": self._semantic_cache_hits,
				"cache_misses": self._cache_misses,
				"cache_hit_rate": cache_hit_rate,
				"provider_requests": self._provider_requests,
				"provider_failures": self._provider_failures,
				"retry_count": self._retry_count,
				"latency_ms": {
					"min": min_lat,
					"max": max_lat,
					"avg": avg_lat,
				},
				"provider_calls_avoided": self._provider_calls_avoided,
			}


# Singleton instance
collector = MetricsCollector()
