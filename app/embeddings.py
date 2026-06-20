import logging
import math
from typing import Optional

from sentence_transformers import SentenceTransformer

from app.config import settings


logger = logging.getLogger(__name__)
_MODEL: Optional[SentenceTransformer] = None


class EmbeddingModelError(RuntimeError):
	pass


def initialize_model() -> None:
	"""
	Load the embedding model once during application startup.
	"""
	global _MODEL
	if _MODEL is not None:
		return

	try:
		_MODEL = SentenceTransformer(settings.embedding_model)
	except Exception as exc:  # pragma: no cover - defensive
		logger.exception("Failed to load embedding model: %s", settings.embedding_model)
		raise EmbeddingModelError("Failed to load embedding model") from exc


def embed_text(text: str) -> list[float]:
	"""
	Embed a single text into a normalized vector.
	The model produces an embedding which is normalized so cosine similarity
	can be computed via dot product.
	"""
	if _MODEL is None:
		raise EmbeddingModelError("Embedding model is not initialized")

	# Encode a single sentence and normalize embeddings for cosine similarity.
	embedding = _MODEL.encode([text], normalize_embeddings=True)
	return embedding[0].tolist()


def cosine_similarity(left: list[float], right: list[float]) -> float:
	if not left or not right or len(left) != len(right):
		return 0.0
	dot = sum(l * r for l, r in zip(left, right))
	return dot
