# Design Decisions Log

This document tracks granular design decisions and Architecture Decision Records (ADRs) made during the implementation of the **Semantic LLM Gateway**.

---

## 1. Top-Level Architectural Decisions

The baseline architectural decisions that define the gateway identity are established in [docs/ARCHITECTURE.md](ARCHITECTURE.md) §15 ("Architecture Decision Summary"):

1. **Inference Optimization Focus**: The gateway is an inference optimization service, not an end-user application.
2. **Central Orchestration Pipeline**: All request processing flows through a single unified inference pipeline.
3. **Thin API Layer**: HTTP handlers perform input validation and delegate business logic to underlying services.
4. **Layered Optimization Strategy**: Normalization → Exact Cache → Semantic Cache → Provider Execution → Persistence.
5. **Provider Abstraction**: Provider implementations are hidden behind a uniform interface (`Provider`).
6. **Caching-First Strategy**: Prioritizes eliminating redundant LLM inference before adding complex speculative optimizations.
7. **First-Class Observability**: Request tracing, metrics, and structured logging are core components.
8. **Modularity over Complexity**: Clean separation of concerns is favored over feature bloat.
9. **Measurable Optimizations**: All performance claims must be empirically verified through benchmarks.
10. **Production-Inspired Scope**: Demonstrates enterprise engineering patterns without unnecessary infrastructure overhead.

---

## 2. Architecture Decision Records (ADRs)

Implementation-level decisions and granular technical trade-offs made during development are recorded as individual ADRs in the [docs/adr/](adr/) directory:

- [ADR 0001: Record Architecture Decisions](adr/0001-record-architecture-decisions.md) — Meta-ADR establishing the ADR process and template for Version 2 implementation.

---

## 3. Decision Status & Future Scope

### Established Decisions (Established in `PROJECT_SPEC.md` & `ARCHITECTURE.md`)
- **Transport & Web Framework**: FastAPI with Uvicorn for asynchronous HTTP request handling.
- **Embedding Model**: SentenceTransformers with `BAAI/bge-small-en-v1.5` producing normalized 384-dimensional vectors.
- **Similarity Metric**: Dot product over normalized vectors for cosine similarity matching against configurable threshold (`0.85`).
- **Persistence & Caching**: Redis as primary cache storage with fallback to In-Memory data structures when Redis is unavailable.
- **LLM Provider Abstraction**: Google Gemini as the primary live LLM provider, with a zero-cost deterministic `MockProvider` for testing and benchmarking.

### Future / Pending Implementation Decisions (Deferred to Milestones 2–5)
- **ADR for Cache Storage Key Names**: Specific key naming conventions for exact cache vs. semantic cache (Milestone 2).
- **ADR for Exponential Backoff Retry Parameters**: Retry attempt bounds and delay curves for provider HTTP retries (Milestone 2).
- **ADR for In-Memory Metrics Synchronization**: Lock mechanisms and thread safety for `/metrics` aggregate storage (Milestone 3).
- **ADR for Benchmark Workload Category Distribution**: Exact query ratios for repeated vs. paraphrase vs. unique workload evaluation (Milestone 4).

### Notable Deviations from Original Architecture (Milestones 2-4)
- **API Exception Handling:** While the API module strictly delegates orchestration to the Inference Pipeline, it directly imports EmbeddingModelError and ProviderError from lower modules to accurately map business exceptions to HTTP 500/502 status codes. This violates a strict interpretation of "Never Depends On: Providers, Embeddings" but is necessary for robust HTTP semantics.
- **Semantic Cache Redis Schema:** Instead of mapping individual vector entries to unique Redis keys, SemanticCache currently persists all semantic entries as a single JSON list under the global key (settings.cache_namespace:entries). This allows O(1) retrieval of the entire dataset for linear cosine similarity scanning, but restricts horizontal scaling of the cache.
- **Metrics Synchronization:** The in-memory metrics collector utilizes thread-safe locking during updates and snapshots, avoiding race conditions in Uvicorn's concurrent request environment without needing a separate Redis instance for simple metric aggregation.
