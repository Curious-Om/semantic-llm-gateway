import pytest
from app.services.normalization import normalize
from app.config import settings

def test_non_string_input():
    assert normalize(None) == ""
    assert normalize(123) == ""

def test_leading_trailing_whitespace():
    assert normalize("  hello world  ") == "hello world"
    assert normalize("\t\nhello\t") == "hello"

def test_internal_whitespace_collapsed():
    assert normalize("hello   world") == "hello world"
    assert normalize("hello\n\tworld") == "hello world"
    assert normalize("  hello  \t  world  ") == "hello world"

def test_case_conversion():
    assert normalize("HeLLo WoRlD") == "hello world"
    assert normalize("HELLO") == "hello"

def test_unicode_normalization():
    # Composed vs decomposed equivalents
    composed = "café" # \u00e9
    decomposed = "cafe\u0301" # e + combining acute accent
    assert normalize(composed) == normalize(decomposed)
    assert normalize(decomposed) == "café" # NFKC gives composed 'café'

def test_punctuation_stripping_disabled(monkeypatch):
    monkeypatch.setattr(settings, 'normalize_strip_punctuation', False)
    assert normalize("hello world!") == "hello world!"
    assert normalize("hello world.") == "hello world."
    assert normalize("what's up?") == "what's up?"

def test_punctuation_stripping_enabled(monkeypatch):
    monkeypatch.setattr(settings, 'normalize_strip_punctuation', True)
    assert normalize("hello world!") == "hello world"
    assert normalize("hello world.") == "hello world"
    assert normalize("what's up?") == "what's up"
    # Combinations of trailing punctuation
    assert normalize("wait?!.") == "wait"
    
def test_internal_punctuation_preserved(monkeypatch):
    monkeypatch.setattr(settings, 'normalize_strip_punctuation', True)
    assert normalize("hello, world!") == "hello, world"
    assert normalize("don't stop.") == "don't stop"
    assert normalize("user-agent is test") == "user-agent is test"

def test_trailing_punctuation_leaves_whitespace(monkeypatch):
    monkeypatch.setattr(settings, 'normalize_strip_punctuation', True)
    # "test ! " -> lowercase -> trim -> "test !" -> strip punctuation -> "test " -> trim -> "test"
    assert normalize("test ! ") == "test"
