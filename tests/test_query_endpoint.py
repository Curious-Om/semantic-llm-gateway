import pytest

def test_query_validation_error(client):
    response = client.post("/query", json={"invalid_field": "data"})
    assert response.status_code == 422

def test_query_empty_string(client):
    response = client.post("/query", json={"question": ""})
    assert response.status_code == 422

def test_query_end_to_end_flow(client, monkeypatch):
    # Mock the embedding model to avoid slow ML inference in unit tests
    def fake_embed(text: str):
        # We'll use [1.0, 0.0] for our test cluster
        # and [0.0, 1.0] for an orthogonal cluster
        if "orthogonal" in text:
            return [0.0, 1.0]
        return [1.0, 0.0]

    from app.services import pipeline
    monkeypatch.setattr(pipeline, "embed_text", fake_embed)
    
    # 1. Cache Miss
    question_1 = "what is the capital of France?"
    resp_1 = client.post("/query", json={"question": question_1})
    
    assert resp_1.status_code == 200
    data_1 = resp_1.json()
    assert data_1["cache_hit"] is False
    assert data_1["source"] == "llm"
    assert "answer" in data_1
    assert data_1["similarity_score"] == 0.0
    
    # 2. Exact Cache Hit
    # Exact identical question string
    resp_2 = client.post("/query", json={"question": question_1})
    assert resp_2.status_code == 200
    data_2 = resp_2.json()
    
    assert data_2["cache_hit"] is True
    assert data_2["source"] == "cache"
    assert data_2["similarity_score"] == 1.0
    assert data_2["answer"] == data_1["answer"]
    
    # 3. Semantic Cache Hit
    # Different string, but mocked to return identical vector
    question_3 = "tell me the capital of France"
    resp_3 = client.post("/query", json={"question": question_3})
    assert resp_3.status_code == 200
    data_3 = resp_3.json()
    
    assert data_3["cache_hit"] is True
    assert data_3["source"] == "cache"
    assert data_3["similarity_score"] >= 0.85 # threshold
    assert data_3["answer"] == data_1["answer"]
    
    # 4. Another Cache Miss (Orthogonal vector)
    question_4 = "orthogonal query entirely different"
    resp_4 = client.post("/query", json={"question": question_4})
    assert resp_4.status_code == 200
    data_4 = resp_4.json()
    
    assert data_4["cache_hit"] is False
    assert data_4["source"] == "llm"
    assert data_4["similarity_score"] == 0.0
