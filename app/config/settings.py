import os

from dotenv import load_dotenv


load_dotenv()


class Settings:
	def __init__(self) -> None:
		self.redis_enabled = os.getenv("REDIS_ENABLED", "true").lower() in {"1", "true", "yes", "on"}
		self.redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
		self.redis_connect_timeout_seconds = float(os.getenv("REDIS_CONNECT_TIMEOUT_SECONDS", "2"))
		self.redis_socket_timeout_seconds = float(os.getenv("REDIS_SOCKET_TIMEOUT_SECONDS", "2"))
		self.embedding_model = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
		self.embedding_dim = int(os.getenv("EMBEDDING_DIM", "384"))
		self.gemini_api_key = os.getenv("GEMINI_API_KEY", os.getenv("LLM_API_KEY", ""))
		self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
		self.gemini_timeout_seconds = float(os.getenv("GEMINI_TIMEOUT_SECONDS", "15"))
		self.gemini_temperature = float(os.getenv("GEMINI_TEMPERATURE", "0.2"))
		self.gemini_max_output_tokens = int(os.getenv("GEMINI_MAX_OUTPUT_TOKENS", "256"))
		self.similarity_threshold = float(os.getenv("SIMILARITY_THRESHOLD", "0.85"))
		self.cache_namespace = os.getenv("CACHE_NAMESPACE", "semantic-llm-gateway")
		self.active_provider = os.getenv("ACTIVE_PROVIDER", "gemini")
		self.provider_retry_max_attempts = int(os.getenv("PROVIDER_RETRY_MAX_ATTEMPTS", "3"))
		self.provider_retry_base_delay_seconds = float(os.getenv("PROVIDER_RETRY_BASE_DELAY_SECONDS", "1.0"))
		self.cache_ttl_seconds = float(os.getenv("CACHE_TTL_SECONDS", "86400"))
		self.normalize_strip_punctuation = os.getenv("NORMALIZE_STRIP_PUNCTUATION", "false").lower() in {"1", "true", "yes", "on"}



settings = Settings()
