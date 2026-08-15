from pydantic import BaseModel


class QueryResponse(BaseModel):
	answer: str
	cache_hit: bool
	similarity_score: float
	source: str
