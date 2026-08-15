import logging

from fastapi import FastAPI

from app.api.routes import router
from app.embeddings import EmbeddingModelError, initialize_model

logger = logging.getLogger("semantic_cache")

app = FastAPI()
app.include_router(router)


@app.on_event("startup")
def load_embedding_model() -> None:
	try:
		initialize_model()
	except EmbeddingModelError as exc:
		raise RuntimeError("Embedding model failed to load") from exc
