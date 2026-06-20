from app.embeddings import cosine_similarity, embed_text, initialize_model


def main() -> None:
    initialize_model()

    similar_a = "How do I reset my password?"
    similar_b = "How can I change my login credentials?"
    unrelated = "What's the capital of France?"

    emb_a = embed_text(similar_a)
    emb_b = embed_text(similar_b)
    emb_c = embed_text(unrelated)

    sim_score = cosine_similarity(emb_a, emb_b)
    unrelated_score = cosine_similarity(emb_a, emb_c)

    print("Similarity (related):", sim_score)
    print("Similarity (unrelated):", unrelated_score)


if __name__ == "__main__":
    main()
