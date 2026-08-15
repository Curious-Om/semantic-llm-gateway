from typing import Optional

from app.config import settings
from app.providers.base import Provider
from app.providers.gemini import GeminiProvider
from app.providers.mock import MockProvider

_PROVIDER_INSTANCE: Optional[Provider] = None


def get_provider() -> Provider:
	"""
	Select and return the active Provider instance based on configuration.
	Caches the provider instance after initial resolution.
	"""
	global _PROVIDER_INSTANCE
	if _PROVIDER_INSTANCE is not None:
		return _PROVIDER_INSTANCE

	provider_name = settings.active_provider.lower().strip()
	if provider_name == "gemini":
		_PROVIDER_INSTANCE = GeminiProvider()
	elif provider_name == "mock":
		_PROVIDER_INSTANCE = MockProvider()
	else:
		raise ValueError(
			f"Unsupported active provider '{settings.active_provider}'. "
			"Supported values are 'gemini' or 'mock'."
		)

	return _PROVIDER_INSTANCE


def reset_provider_cache() -> None:
	"""
	Reset the cached provider instance. Intended for testing or dynamic configuration updates.
	"""
	global _PROVIDER_INSTANCE
	_PROVIDER_INSTANCE = None
