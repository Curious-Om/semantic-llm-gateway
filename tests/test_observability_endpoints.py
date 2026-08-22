import pytest
from app.metrics import collector
from app.cache.storage import CacheStorage

def test_metrics_endpoint_reflects_activity(client):
    # Snapshot before request
    resp_before = client.get("/metrics")
    assert resp_before.status_code == 200
    metrics_before = resp_before.json()
    
    # Trigger some activity (we expect this to hit the MockProvider and increment total_requests)
    client.post("/query", json={"question": "observability test query"})
    
    # Snapshot after request
    resp_after = client.get("/metrics")
    assert resp_after.status_code == 200
    metrics_after = resp_after.json()
    
    assert metrics_after["total_requests"] > metrics_before["total_requests"]
    assert metrics_after["successful_requests"] > metrics_before["successful_requests"]
    assert metrics_after["provider_requests"] > metrics_before["provider_requests"]

def test_health_endpoint_redis_unavailable(client):
    # In our test environment (conftest.py), REDIS_ENABLED is false, so it should be unavailable
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    
    # The exact status might be 'degraded' or 'unhealthy' depending on the embedding model
    # but the redis component should explicitly say 'unavailable'
    assert "components" in data
    assert "redis" in data["components"]
    assert data["components"]["redis"]["status"] == "unavailable"
    assert "using in-memory fallback" in data["components"]["redis"]["detail"]

def test_health_endpoint_redis_available(client, monkeypatch):
    # Mock CacheStorage.is_redis_available to return True
    monkeypatch.setattr(CacheStorage, "is_redis_available", property(lambda self: True))
    
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    
    assert data["components"]["redis"]["status"] == "healthy"
