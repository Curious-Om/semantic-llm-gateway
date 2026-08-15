import time

from app.providers.base import Provider


class MockProvider(Provider):
	"""
	Deterministic zero-cost Mock Provider for testing, CI, and benchmarking.
	Requires no network access or external credentials.
	"""

	def __init__(self, latency_seconds: float = 0.0) -> None:
		self.latency_seconds = latency_seconds

	def generate(self, prompt: str) -> str:
		"""
		Return a deterministic response derived from the input prompt.
		"""
		if self.latency_seconds > 0:
			time.sleep(self.latency_seconds)

		return f"Mock response to: {prompt}"
