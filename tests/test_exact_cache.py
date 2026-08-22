import time
import pytest
from app.cache.exact import ExactCache
from app.models.cache import CacheEntry
from app.config import settings

@pytest.fixture
def exact_cache():
    """Provides a fresh ExactCache instance using isolated in-memory storage."""
    return ExactCache()

@pytest.fixture
def sample_entry():
    return CacheEntry(
        question="test question",
        answer="test answer",
        embedding=[0.1, 0.2, 0.3]
    )

def test_exact_cache_miss_on_empty(exact_cache):
    """Verify cache misses correctly when key is unknown."""
    assert exact_cache.get("unknown_request") is None

def test_exact_cache_hit(exact_cache, sample_entry):
    """Verify cache hit on identical normalized request string."""
    exact_cache.set("normalized request string", sample_entry)
    
    cached = exact_cache.get("normalized request string")
    assert cached is not None
    assert cached.question == "test question"
    assert cached.answer == "test answer"
    assert cached.embedding == [0.1, 0.2, 0.3]

def test_exact_cache_different_strings_dont_match(exact_cache, sample_entry):
    """Verify that different strings do not match, proving deterministic keying."""
    exact_cache.set("request a", sample_entry)
    assert exact_cache.get("request b") is None

def test_exact_cache_hit_count_increments(exact_cache, sample_entry):
    """Verify hit_count property increments across multiple successful gets."""
    exact_cache.set("count test", sample_entry)
    
    # First hit
    first_hit = exact_cache.get("count test")
    assert first_hit.hit_count == 1
    
    # Second hit
    second_hit = exact_cache.get("count test")
    assert second_hit.hit_count == 2
    
    # Third hit
    third_hit = exact_cache.get("count test")
    assert third_hit.hit_count == 3

def test_exact_cache_expiration(exact_cache, sample_entry, monkeypatch):
    """Verify that expired entries are lazily purged and return None."""
    # Mock time to a specific point
    current_time = 1000.0
    monkeypatch.setattr(time, "time", lambda: current_time)
    
    # Set TTL to 5 seconds
    monkeypatch.setattr(settings, "cache_ttl_seconds", 5.0)
    
    # Set the entry
    exact_cache.set("expiring string", sample_entry)
    
    # Fast-forward time by 3 seconds (within TTL)
    monkeypatch.setattr(time, "time", lambda: current_time + 3.0)
    hit = exact_cache.get("expiring string")
    assert hit is not None
    assert hit.answer == "test answer"
    
    # Fast-forward time past TTL (e.g. 6 seconds total)
    monkeypatch.setattr(time, "time", lambda: current_time + 6.0)
    miss = exact_cache.get("expiring string")
    assert miss is None

def test_exact_cache_deterministic_key(exact_cache):
    """Verify that key generation relies on sha256 hash of the normalized request."""
    key1 = exact_cache._redis_key("test request")
    key2 = exact_cache._redis_key("test request")
    key3 = exact_cache._redis_key("test request different")
    
    assert key1 == key2
    assert key1 != key3
    assert "exact" in key1
