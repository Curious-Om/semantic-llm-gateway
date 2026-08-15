import time
from dataclasses import dataclass, field


@dataclass
class CacheEntry:
	question: str
	answer: str
	embedding: list[float]
	created_at: float = field(default_factory=time.time)
	expires_at: float = 0.0
	hit_count: int = 0
