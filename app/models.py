from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
	question: str = Field(..., min_length=1, description="User question")


class QueryResponse(BaseModel):
	answer: str
	cache_hit: bool
	similarity_score: float
	source: str
