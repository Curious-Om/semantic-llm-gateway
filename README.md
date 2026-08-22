# Semantic LLM Gateway

A high-performance LLM Inference Gateway featuring an intelligent semantic caching layer, request normalization, provider routing, and full operational observability.

> **Project Status:** Under Active Development (Milestone 1 — Repository Foundation).  
> Canonical specifications: [PROJECT_SPEC.md](docs/PROJECT_SPEC.md) | [ARCHITECTURE.md](docs/ARCHITECTURE.md) | [TASKS.md](docs/TASKS.md)

---

## Overview

The Semantic LLM Gateway sits between client applications and Large Language Model (LLM) providers (such as Google Gemini). By computing vector embeddings for incoming prompts and performing semantic similarity matching against previously answered queries, the gateway eliminates redundant LLM inference calls, reduces response latency, and minimizes API costs.

### Current Status (Milestone 0 Baseline)
- **Proof-of-Concept Baseline**: A working FastAPI service (`app/main.py`) exposing `GET /` and `POST /query`.
- **Semantic Caching**: In-memory and Redis-backed semantic similarity matching via SentenceTransformers (`BAAI/bge-small-en-v1.5`).
- **LLM Integration**: Direct Gemini API call integration on cache misses.

---

## Architecture Summary

The target architecture is structured as a five-layer modular pipeline:

1. **API Layer (`app/api/`)**: HTTP endpoints and input validation.
2. **Inference Pipeline (`app/services/pipeline.py`)**: Central orchestrator managing normalization, exact cache, semantic cache, and provider execution.
3. **Caching Subsystem (`app/cache/`)**: O(1) Exact-match cache, Redis/Memory semantic vector search, and TTL lifecycle management.
4. **Provider Subsystem (`app/providers/`)**: Provider abstraction supporting Google Gemini and a zero-credit `MockProvider` with exponential backoff retries.
5. **Observability Subsystem (`app/metrics/`)**: Ambient request tracing (Request IDs), structured JSON logging, metrics collector (`/metrics`), and health checks (`/health`).

> *TODO: Full modular pipeline refactoring will be completed in Milestone 2 (Gateway Core).*  
> *For complete design details, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).*

---

## Quickstart

> *TODO: Docker Compose launch configuration will be finalized in Milestone 1 (M1-T5/M1-T7).*

### Local Development Setup

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd semantic-llm-gateway
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:
   Create a `.env` file in the root directory (see [Configuration](#configuration)).

5. **Run the gateway server**:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

---

## Configuration

> *TODO: Complete environment variable template (`.env.example`) will be authored in Milestone 1 (M1-T6).*

The application reads configuration from environment variables (or `.env` file):

| Variable | Description | Default |
| :--- | :--- | :--- |
| `GEMINI_API_KEY` | Google Gemini API Key | Required for live LLM inference |
| `GEMINI_MODEL` | Gemini Model identifier | `gemini-1.5-flash` |
| `REDIS_ENABLED` | Enable Redis cache storage | `true` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` |
| `SIMILARITY_THRESHOLD` | Cosine similarity threshold for cache hits | `0.85` |

---

## API Reference

### `GET /`
Health check and basic gateway status message.

**Response**:
```json
{
  "message": "Semantic LLM Gateway Running"
}
```

### `POST /query`
Submit a prompt to the gateway.

**Request Body**:
```json
{
  "question": "What is semantic caching?"
}
```

**Response Body**:
```json
{
  "answer": "Semantic caching stores and retrieves LLM responses...",
  "cache_hit": false,
  "similarity_score": 0.0,
  "source": "llm"
}
```

> *TODO: `GET /health` and `GET /metrics` endpoints will be implemented in Milestone 3 (Observability).*

---

## Benchmarks

The gateway's performance baseline and cache efficiency are evaluated using a deterministic workload dataset.

Read the latest baseline performance report: [Baseline Benchmark Report](benchmarks/reports/baseline.md)

---

## Development

- **Automated Tests**:
  > *TODO: Test suite infrastructure (`pytest`) will be introduced in Milestone 5 (Production Polish).*
- **Specification References**:
  - Functional & System Requirements: [PROJECT_SPEC.md](docs/PROJECT_SPEC.md)
  - Modular Architecture & Data Flow: [ARCHITECTURE.md](docs/ARCHITECTURE.md)
  - Task Roadmap & Implementation Plan: [TASKS.md](docs/TASKS.md)
  - Design Decisions & ADR Log: [DESIGN_DECISIONS.md](docs/DESIGN_DECISIONS.md)

---

## License

MIT License
