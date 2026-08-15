from datetime import datetime, timezone
import json
import logging
import sys
from typing import Any, Dict, Optional

from app.services.request_context import get_request_id


class StructuredJsonFormatter(logging.Formatter):
	"""
	Formatter that outputs logs as single-line JSON strings,
	automatically including the active request_id from contextvars.
	"""

	def format(self, record: logging.LogRecord) -> str:
		message = record.getMessage()

		# Check if message is already a JSON string (e.g. produced by log_event)
		if message.startswith("{") and message.endswith("}"):
			try:
				data = json.loads(message)
				if isinstance(data, dict):
					# Ensure request_id is present if available
					if "request_id" not in data or data["request_id"] is None:
						data["request_id"] = get_request_id()
					return json.dumps(data)
			except json.JSONDecodeError:
				pass

		payload: Dict[str, Any] = {
			"timestamp": datetime.now(timezone.utc).isoformat(),
			"level": record.levelname,
			"logger": record.name,
			"request_id": get_request_id(),
			"message": message,
		}
		if record.exc_info:
			payload["exception"] = self.formatException(record.exc_info)

		return json.dumps(payload)


def configure_logging(level: int = logging.INFO) -> None:
	"""
	Configures root logging handler with StructuredJsonFormatter.
	"""
	root_logger = logging.getLogger()
	root_logger.setLevel(level)

	# Remove existing handlers to avoid duplicate output
	for handler in list(root_logger.handlers):
		root_logger.removeHandler(handler)

	handler = logging.StreamHandler(sys.stdout)
	handler.setFormatter(StructuredJsonFormatter())
	root_logger.addHandler(handler)


def log_event(event: str, level: str = "INFO", **fields: Any) -> None:
	"""
	Logs a structured lifecycle event carrying the active request_id.
	"""
	logger = logging.getLogger("app.event")
	log_level = getattr(logging, level.upper(), logging.INFO)

	payload: Dict[str, Any] = {
		"timestamp": datetime.now(timezone.utc).isoformat(),
		"level": level.upper(),
		"request_id": get_request_id(),
		"event": event,
		**fields,
	}

	logger.log(log_level, json.dumps(payload))
