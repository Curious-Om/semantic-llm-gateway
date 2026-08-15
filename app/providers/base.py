from abc import ABC, abstractmethod


class ProviderError(RuntimeError):
	"""Base exception class for all LLM provider errors."""
	pass


class Provider(ABC):
	"""Abstract base class representing an LLM provider interface."""

	@abstractmethod
	def generate(self, prompt: str) -> str:
		"""
		Generate a response from the LLM provider for the given prompt.
		"""
		pass
