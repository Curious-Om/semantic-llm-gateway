import pytest
from app.embeddings.similarity import cosine_similarity

def test_cosine_similarity_identical():
    """Verify identical vectors have similarity of 1.0."""
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == 1.0

def test_cosine_similarity_orthogonal():
    """Verify orthogonal vectors have similarity of 0.0."""
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0

def test_cosine_similarity_opposite():
    """Verify completely opposite vectors have similarity of -1.0."""
    assert cosine_similarity([1.0, 0.0], [-1.0, 0.0]) == -1.0

def test_cosine_similarity_similar():
    """Verify clearly similar vectors."""
    # [1.0, 0.0] and [0.8, 0.6] -> 1.0 * 0.8 + 0.0 * 0.6 = 0.8
    score = cosine_similarity([1.0, 0.0], [0.8, 0.6])
    assert abs(score - 0.8) < 1e-6

def test_cosine_similarity_degenerate():
    """Verify zero-vector/degenerate input behavior."""
    assert cosine_similarity([], []) == 0.0
    assert cosine_similarity([1.0], [1.0, 0.0]) == 0.0
    assert cosine_similarity(None, [1.0]) == 0.0
    assert cosine_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0
