import logging
from typing import Callable

from fastapi import FastAPI, Request, Response

from app.api.routes import router
from app.embeddings import EmbeddingModelError, initialize_model
from app.services.logging_config import configure_logging
from app.services.request_context import (
	clear_request_id,
	generate_request_id,
	set_request_id,
)

logger = logging.getLogger("semantic_cache")

app = FastAPI()


@app.middleware("http")
async def request_context_middleware(request: Request, call_next: Callable) -> Response:
	request_id = generate_request_id()
	token = set_request_id(request_id)
	try:
		response: Response = await call_next(request)
		response.headers["X-Request-ID"] = request_id
		return response
	finally:
		clear_request_id(token)


app.include_router(router)


@app.on_event("startup")
def startup_event() -> None:
	configure_logging()
	try:
		initialize_model()
	except EmbeddingModelError as exc:
		raise RuntimeError("Embedding model failed to load") from exc
