import logging
from typing import Any, Dict

from app.config import settings

logger = logging.getLogger(__name__)


def check_health() -> Dict[str, Any]:
	"""
	Aggregate health status of major gateway subsystems.

	Returns per-component status plus an overall status.
	- "healthy": all components operational
	- "degraded": gateway is serving but a non-critical component (e.g. Redis) is unavailable
	- "unhealthy": gateway cannot serve requests (e.g. embedding model not loaded)
	"""
	components: Dict[str, Any] = {}

	# (a) Application status — trivially true if this code is executing
	components["application"] = {"status": "healthy"}

	# (b) Redis connectivity — reuse CacheStorage's existing connection state
	try:
		from app.cache.storage import CacheStorage
		storage = CacheStorage()
		if storage.is_redis_available:
			components["redis"] = {"status": "healthy"}
		else:
			components["redis"] = {"status": "unavailable", "detail": "using in-memory fallback"}
	except Exception as exc:
		components["redis"] = {"status": "unavailable", "detail": str(exc)}

	# (c) Embedding model loaded
	try:
		from app.embeddings.model import _MODEL
		if _MODEL is not None:
			components["embedding_model"] = {"status": "healthy", "model": settings.embedding_model}
		else:
			components["embedding_model"] = {"status": "unavailable", "detail": "model not initialized"}
	except Exception as exc:
		components["embedding_model"] = {"status": "unavailable", "detail": str(exc)}

	# (d) Active provider configured
	provider_name = settings.active_provider
	if provider_name == "mock":
		components["provider"] = {"status": "healthy", "provider": provider_name}
	elif provider_name == "gemini":
		if settings.gemini_api_key:
			components["provider"] = {"status": "healthy", "provider": provider_name}
		else:
			components["provider"] = {"status": "unavailable", "provider": provider_name, "detail": "API key not configured"}
	else:
		components["provider"] = {"status": "unavailable", "provider": provider_name, "detail": "unknown provider"}

	# Determine overall status
	statuses = [c["status"] for c in components.values()]
	# Unhealthy only if embedding model is unavailable (cannot serve requests)
	if components["embedding_model"]["status"] != "healthy":
		overall = "unhealthy"
	elif all(s == "healthy" for s in statuses):
		overall = "healthy"
	else:
		overall = "degraded"

	return {
		"status": overall,
		"components": components,
	}
