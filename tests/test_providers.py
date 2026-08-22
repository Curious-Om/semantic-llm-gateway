import time
import pytest

from app.config import settings
from app.providers.router import get_provider, reset_provider_cache
from app.providers.gemini import GeminiProvider
from app.providers.mock import MockProvider
from app.providers.retry import execute_with_retry, TransientProviderError
from app.providers.base import ProviderError

@pytest.fixture(autouse=True)
def reset_router_cache():
    reset_provider_cache()
    yield
    reset_provider_cache()

def test_router_selects_mock(monkeypatch):
    monkeypatch.setattr(settings, "active_provider", "mock")
    provider = get_provider()
    assert isinstance(provider, MockProvider)

def test_router_selects_gemini(monkeypatch):
    monkeypatch.setattr(settings, "active_provider", "gemini")
    provider = get_provider()
    assert isinstance(provider, GeminiProvider)

def test_router_unknown_provider(monkeypatch):
    monkeypatch.setattr(settings, "active_provider", "unknown-fake")
    with pytest.raises(ValueError, match="Unsupported active provider"):
        get_provider()

def test_mock_provider_determinism():
    provider = MockProvider()
    assert provider.generate("hello world") == "Mock response to: hello world"
    assert provider.generate("test 123") == "Mock response to: test 123"

def test_retry_success_after_transient(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda x: None)
    
    attempts = 0
    def fake_call():
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise TransientProviderError("HTTP 429 Too Many Requests")
        return "success"
    
    result = execute_with_retry(fake_call, max_attempts=3, base_delay=0.1)
    assert result == "success"
    assert attempts == 2

def test_retry_exhausted_then_fail(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda x: None)
    
    attempts = 0
    def fake_call():
        nonlocal attempts
        attempts += 1
        raise TransientProviderError("HTTP 503 Service Unavailable")
        
    with pytest.raises(TransientProviderError, match="HTTP 503"):
        execute_with_retry(fake_call, max_attempts=3, base_delay=0.1)
        
    assert attempts == 3

def test_retry_fails_immediately_on_non_transient(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda x: None)
    
    attempts = 0
    def fake_call():
        nonlocal attempts
        attempts += 1
        raise ValueError("Bad input format")
        
    with pytest.raises(ValueError, match="Bad input format"):
        execute_with_retry(fake_call, max_attempts=3, base_delay=0.1)
        
    assert attempts == 1
