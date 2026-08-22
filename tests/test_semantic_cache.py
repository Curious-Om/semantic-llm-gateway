import time
import pytest
from app.cache.semantic import SemanticCache
from app.services.pipeline import InferencePipeline
from app.config import settings

@pytest.fixture
def semantic_cache():
    return SemanticCache()

def test_semantic_cache_empty_miss(semantic_cache):
    best_entry, best_score = semantic_cache.search([1.0, 0.0])
    assert best_entry is None
    assert best_score == 0.0

def test_semantic_cache_save_and_match(semantic_cache):
    semantic_cache.save("question", "answer", [1.0, 0.0])
    best_entry, best_score = semantic_cache.search([1.0, 0.0])
    assert best_entry is not None
    assert best_entry.question == "question"
    assert best_score == 1.0

def test_semantic_cache_best_match_selection(semantic_cache):
    semantic_cache.save("q1", "a1", [0.0, 1.0])
    semantic_cache.save("q2", "a2", [0.8, 0.6])
    semantic_cache.save("q3", "a3", [1.0, 0.0])
    
    best_entry, best_score = semantic_cache.search([1.0, 0.0])
    assert best_entry.question == "q3"
    assert best_score == 1.0

    best_entry, best_score = semantic_cache.search([0.8, 0.6])
    assert best_entry.question == "q2"

def test_semantic_cache_hit_count(semantic_cache):
    semantic_cache.save("q", "a", [1.0])
    best_entry, _ = semantic_cache.search([1.0])
    assert best_entry.hit_count == 1
    best_entry, _ = semantic_cache.search([1.0])
    assert best_entry.hit_count == 2

def test_semantic_cache_expiration(semantic_cache, monkeypatch):
    current_time = 1000.0
    monkeypatch.setattr(time, "time", lambda: current_time)
    monkeypatch.setattr(settings, "cache_ttl_seconds", 5.0)
    
    semantic_cache.save("q", "a", [1.0])
    
    # Fast forward 3 seconds (within TTL)
    monkeypatch.setattr(time, "time", lambda: current_time + 3.0)
    best_entry, _ = semantic_cache.search([1.0])
    assert best_entry is not None
    
    # Fast forward past TTL
    monkeypatch.setattr(time, "time", lambda: current_time + 6.0)
    best_entry, best_score = semantic_cache.search([1.0])
    assert best_entry is None
    assert best_score == 0.0

def test_semantic_cache_storage_roundtrip(semantic_cache):
    semantic_cache.save("q_roundtrip", "a_roundtrip", [0.1, 0.2])
    new_cache = SemanticCache(storage=semantic_cache._storage)
    best_entry, _ = new_cache.search([0.1, 0.2])
    assert best_entry.question == "q_roundtrip"

def test_semantic_threshold_boundary_and_miss(monkeypatch):
    monkeypatch.setattr(settings, "similarity_threshold", 0.90)
    from app.services import pipeline
    monkeypatch.setattr(pipeline, "embed_text", lambda x: [1.0, 0.0])
    from app.providers.mock import MockProvider
    monkeypatch.setattr(pipeline, "get_provider", lambda: MockProvider())

    pipe1 = InferencePipeline()
    pipe1.semantic_cache.save("cached_question", "cached_answer", [0.8, 0.6])
    res_miss = pipe1.run_query("query below threshold")
    assert res_miss.cache_hit == "none"
    
    pipe2 = InferencePipeline()
    pipe2.semantic_cache.save("cached_question_2", "cached_answer_2", [0.9, 0.0])
    res_hit = pipe2.run_query("query at threshold")
    assert res_hit.cache_hit == "semantic"
    assert res_hit.similarity_score == 0.90
