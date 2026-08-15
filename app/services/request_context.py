import contextvars
import uuid
from typing import Optional

_request_id_ctx: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
	"request_id", default=None
)


def generate_request_id() -> str:
	"""Generates a unique request identifier (UUID4 string)."""
	return str(uuid.uuid4())


def get_request_id() -> Optional[str]:
	"""Retrieves the request identifier from the current context."""
	return _request_id_ctx.get()


def set_request_id(request_id: str) -> contextvars.Token:
	"""Sets the request identifier in the current context and returns a token."""
	return _request_id_ctx.set(request_id)


def clear_request_id(token: contextvars.Token) -> None:
	"""Resets the context using the provided token."""
	_request_id_ctx.reset(token)
