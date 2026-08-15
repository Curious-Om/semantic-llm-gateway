import logging
import time
from typing import Callable, TypeVar

from app.config import settings
from app.providers.base import ProviderError

logger = logging.getLogger(__name__)

T = TypeVar("T")


class TransientProviderError(ProviderError):
	"""
	Exception raised for classified transient failures (HTTP 429, 503, connection timeouts).
	"""
	pass


def is_transient_error(exc: Exception) -> bool:
	"""
	Determine if an exception is classified as a transient, retryable failure.
	"""
	if isinstance(exc, TransientProviderError):
		return True
	msg = str(exc)
	if "HTTP 429" in msg or "HTTP 503" in msg or "timeout" in msg.lower():
		return True
	return False


def execute_with_retry(
	func: Callable[[], T],
	max_attempts: int = None,
	base_delay: float = None,
) -> T:
	"""
	Executes a synchronous function with exponential backoff retries on transient errors.
	Non-transient errors or exhausted retry attempts raise immediately.
	"""
	if max_attempts is None:
		max_attempts = settings.provider_retry_max_attempts
	if base_delay is None:
		base_delay = settings.provider_retry_base_delay_seconds

	attempt = 1
	while True:
		try:
			return func()
		except Exception as exc:
			if attempt >= max_attempts or not is_transient_error(exc):
				raise
			delay = base_delay * (2 ** (attempt - 1))
			logger.warning(
				"Transient provider error encountered (attempt %d/%d): %s. Retrying in %.2fs...",
				attempt,
				max_attempts,
				exc,
				delay,
			)
			try:
				from app.services.logging_config import log_event
				log_event("provider_retry", attempt=attempt, max_attempts=max_attempts, delay_seconds=delay, error=str(exc))
			except Exception:
				pass
			time.sleep(delay)
			attempt += 1
