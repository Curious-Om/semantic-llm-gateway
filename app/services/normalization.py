import re
import unicodedata

from app.config import settings


def normalize(text: str) -> str:
	"""
	Normalize the input request text to a canonical form to maximize cache efficiency.
	- Unicode NFKC normalization
	- Lowercase conversion
	- Trim leading/trailing whitespace
	- Collapse repeated internal whitespace to a single space
	- Configurable trailing sentence punctuation stripping (?, ., !)
	"""
	if not isinstance(text, str):
		return ""

	# 1. Apply Unicode NFKC normalization to handle different character representations
	normalized = unicodedata.normalize("NFKC", text)

	# 2. Lowercase the text
	normalized = normalized.lower()

	# 3. Trim leading/trailing whitespace
	normalized = normalized.strip()

	# 4. Collapse repeated internal whitespace characters to a single space
	normalized = re.sub(r"\s+", " ", normalized)

	# 5. Optionally strip trailing sentence punctuation (?, ., !) if configured
	if settings.normalize_strip_punctuation:
		# Regex [?.!]+$ matches one or more trailing question marks, periods, or exclamation marks
		normalized = re.sub(r"[?.!]+$", "", normalized)
		# Re-trim in case stripping trailing punctuation leaves trailing whitespace
		normalized = normalized.strip()

	return normalized
