import json
import logging
from urllib import error, request

from app.config import settings
from app.providers.base import Provider, ProviderError
from app.providers.retry import TransientProviderError, execute_with_retry

logger = logging.getLogger(__name__)


class GeminiProvider(Provider):
	"""
	Google Gemini API provider implementation with exponential backoff retries.
	"""

	def generate(self, prompt: str) -> str:
		"""
		Call Gemini for cache misses with exponential backoff retries on transient errors.
		"""
		return execute_with_retry(lambda: self._raw_generate(prompt))

	def _raw_generate(self, prompt: str) -> str:
		if not settings.gemini_api_key:
			raise ProviderError("GEMINI_API_KEY is not configured")

		payload = {
			"contents": [
				{
					"role": "user",
					"parts": [
						{
							"text": (
								"You are a helpful support assistant for a semantic cache demo. "
								"Answer the user clearly and concisely.\n\n"
								f"Question: {prompt}"
							)
						}
					],
				}
			],
			"generationConfig": {
				"temperature": settings.gemini_temperature,
				"maxOutputTokens": settings.gemini_max_output_tokens,
			},
		}

		url = (
			f"https://generativelanguage.googleapis.com/v1beta/models/"
			f"{settings.gemini_model}:generateContent?key={settings.gemini_api_key}"
		)
		req = request.Request(
			url,
			data=json.dumps(payload).encode("utf-8"),
			headers={"Content-Type": "application/json"},
			method="POST",
		)

		try:
			with request.urlopen(req, timeout=settings.gemini_timeout_seconds) as response:
				response_text = response.read().decode("utf-8")
		except error.HTTPError as exc:
			detail = exc.read().decode("utf-8", errors="replace") if hasattr(exc, "read") else ""
			logger.error("Gemini request failed with HTTP %s: %s", exc.code, detail)
			if exc.code in (429, 503):
				raise TransientProviderError(f"Gemini request failed with HTTP {exc.code}") from exc
			raise ProviderError(f"Gemini request failed with HTTP {exc.code}") from exc
		except error.URLError as exc:
			logger.error("Gemini request failed: %s", exc)
			raise TransientProviderError(f"Gemini request failed: {exc}") from exc
		except Exception as exc:  # pragma: no cover - defensive
			logger.exception("Gemini request failed unexpectedly")
			raise ProviderError("Gemini request failed unexpectedly") from exc

		try:
			data = json.loads(response_text)
			candidates = data.get("candidates", [])
			if not candidates:
				raise ProviderError("Gemini response did not contain any candidates")

			content = candidates[0].get("content", {})
			parts = content.get("parts", [])
			answer = "".join(part.get("text", "") for part in parts).strip()
			if not answer:
				raise ProviderError("Gemini response did not contain answer text")
		except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
			logger.exception("Failed to parse Gemini response")
			raise ProviderError("Failed to parse Gemini response") from exc

		from app.services.logging_config import log_event

		log_event("gemini_request_success")
		return answer
