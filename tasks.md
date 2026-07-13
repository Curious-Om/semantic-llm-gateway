# tasks.md

# LLM Inference Gateway — Implementation Roadmap

Version: 2.0
Status: Implementation Plan
Source of Truth: `docs/PROJECT_SPEC.md`, `docs/ARCHITECTURE.md`

---

## How to Use This Document

This roadmap decomposes Version 2 into six milestones, each matching the
milestone definitions in `PROJECT_SPEC.md` §11. Tasks within a milestone are
ordered by dependency — completing them in order keeps the repository
functional at every step.

Every task is:

- exactly one responsibility
- independently implementable, testable, reviewable, and committable
- non-breaking with respect to previously completed tasks

**Rules for every task:**

- Implement only what is described. Do not anticipate future tasks.
- Preserve existing externally observable behavior unless the task explicitly
  says otherwise.
- Commit each task separately with a message scoped to that task
  (e.g. `feat(cache): implement exact cache lookup`).
- A task is not done until its Verification Steps pass and any required
  documentation has been updated.

**Current baseline (as audited):** a working FastAPI proof-of-concept exists
(`app/main.py`, `app/cache.py`, `app/config.py`, `app/embeddings.py`,
`app/llm.py`, `app/models.py`) implementing semantic-cache-only behavior
against Gemini, with Redis-or-memory persistence. There is no exact cache, no
Mock provider, no request normalization, no cache expiration, no metrics, no
health endpoint, no benchmark framework, no Dockerfile, no CI, and
`README.md` / `docker-compose.yml` are empty placeholders. This roadmap
carries that baseline to the full Version 2 architecture.

---

# Milestone 0 — Environment & Baseline Verification

**Objective:** Establish a known-good development environment and verify the
existing proof-of-concept before any refactoring begins.

**Deliverable:** A stable, documented baseline from which Version 2
development begins.

This milestone is verification-only. No production code changes are
expected other than committing the two untracked specification documents
already present in the working tree.

---

### M0-T1 — Verify Python Environment Reproducibility

**Goal:** Confirm the project can be set up from a clean virtual environment
using only `requirements.txt`.

**Background:** A `.venv` already exists locally, but reproducibility from
`requirements.txt` alone has not been verified. Version 2 depends on this
being true before further work is planned around it.

**Files expected to change:** None (verification only). If any missing
dependency is discovered, add it to `requirements.txt`.

**Implementation requirements:**
- Create a fresh virtual environment separate from the existing `.venv`.
- Install dependencies solely from `requirements.txt`.
- Confirm the application module imports without error.

**Verification steps:**
- `python -m venv .venv-check && .venv-check/Scripts/pip install -r requirements.txt`
- `python -c "import app.main"` succeeds with no `ModuleNotFoundError`.
- Remove the temporary environment after verification.

**Acceptance criteria:**
- A clean install from `requirements.txt` succeeds and the app imports
  successfully.

**Dependencies:** None.

**Estimated complexity:** Small.

---

### M0-T2 — Verify Redis Connectivity

**Goal:** Confirm a local Redis instance is reachable using the existing
`REDIS_URL` configuration and that the app's fallback-to-memory path works
when Redis is absent.

**Background:** `app/cache.py` already implements a Redis-with-in-memory-
fallback pattern. This must be verified before it is refactored in
Milestone 2, so any pre-existing defect is known and not attributed to the
refactor.

**Files expected to change:** None.

**Implementation requirements:**
- Start a local Redis container (e.g. `docker run -p 6379:6379 redis`).
- Boot the app with `REDIS_ENABLED=true` and confirm log output shows
  `"Redis cache connected"`.
- Stop Redis and reboot the app; confirm log output shows the in-memory
  fallback warning instead of a startup crash.

**Verification steps:**
- Manual boot with Redis running → check logs for successful connection.
- Manual boot with Redis stopped → check logs for graceful fallback, app
  still serves `/query`.

**Acceptance criteria:**
- Both Redis-available and Redis-unavailable startup paths behave as
  currently coded, with no crash in either case.

**Dependencies:** None.

**Estimated complexity:** Small.

---

### M0-T3 — Verify End-to-End Gemini and Semantic Cache Behavior

**Goal:** Confirm the existing `/query` endpoint correctly round-trips
through embedding generation, semantic cache lookup, and Gemini inference.

**Background:** This is the core behavior that Milestone 2 must not
regress. It must be captured as a known-good baseline first.

**Files expected to change:** None.

**Implementation requirements:**
- Boot the app locally with a valid `GEMINI_API_KEY`.
- Send a first request with a novel question → confirm `cache_hit: false`,
  `source: "llm"`.
- Send the exact same question again → confirm `cache_hit: true`,
  `source: "cache"`, `similarity_score` at or near `1.0`.
- Send a semantically similar but textually different question → confirm a
  cache hit if similarity exceeds `SIMILARITY_THRESHOLD`.

**Verification steps:**
- Three manual `curl`/HTTP calls against `POST /query` as described above,
  with recorded responses.

**Acceptance criteria:**
- All three scenarios behave as described. Any deviation is documented as a
  known pre-existing issue, not silently fixed in this milestone.

**Dependencies:** M0-T2.

**Estimated complexity:** Small.

---

### M0-T4 — Milestone 0 Checkpoint: Baseline Confirmed & Repository Clean

**Goal:** Close out the baseline milestone with a clean, committed
repository state.

**Background:** `Project_spec.md` and `ARCHITECTURE.md` are currently
untracked in git. `PROJECT_SPEC.md` and `ARCHITECTURE.md` are the
canonical source-of-truth documents referenced throughout this roadmap and
must be committed before Milestone 1 restructures the docs layout.

**Files expected to change:**
- `Project_spec.md` (git add, no content change)
- `ARCHITECTURE.md` (git add, no content change)

**Implementation requirements:**
- `git add Project_spec.md ARCHITECTURE.md` and commit.
- Confirm `git status` is clean afterward.

**Verification steps:**
- `git status` shows no untracked or modified files after the commit.
- M0-T1, M0-T2, M0-T3 all passed.

**Acceptance criteria:**
- Repository is committed and clean; baseline behavior is confirmed and
  documented (in the commit message or PR description).

**Dependencies:** M0-T1, M0-T2, M0-T3.

**Estimated complexity:** Small.

---

# Milestone 1 — Repository Foundation

**Objective:** Transform the repository into a professionally structured
software project, per `ARCHITECTURE.md` §5, without yet touching application
logic.

**Deliverable:** A reproducible development environment and professionally
organized repository, deployable via Docker Compose.

---

### M1-T1 — Establish `docs/` Directory and Relocate Specifications

**Goal:** Move the specification documents into the canonical `docs/`
location defined by the architecture's directory structure.

**Background:** `ARCHITECTURE.md` §5 specifies `docs/PROJECT_SPEC.md`,
`docs/ARCHITECTURE.md`, `docs/DESIGN_DECISIONS.md`, and `docs/adr/`.
Currently, `Project_spec.md` and `ARCHITECTURE.md` sit at repository root.

**Files expected to change:**
- `Project_spec.md` → `docs/PROJECT_SPEC.md` (moved, filename cased to match spec)
- `ARCHITECTURE.md` → `docs/ARCHITECTURE.md` (moved)
- `README.md` (update any relative links, if present)

**Implementation requirements:**
- `git mv Project_spec.md docs/PROJECT_SPEC.md`
- `git mv ARCHITECTURE.md docs/ARCHITECTURE.md`
- Do not edit document contents beyond the rename.

**Verification steps:**
- `git status` shows renames, not delete+add-untracked.
- Files open correctly at their new paths with unchanged content.

**Acceptance criteria:**
- `docs/PROJECT_SPEC.md` and `docs/ARCHITECTURE.md` exist; nothing remains
  at the old root paths.

**Dependencies:** M0-T4.

**Estimated complexity:** Small.

---

### M1-T2 — Author `README.md` Skeleton

**Goal:** Replace the empty `README.md` with a skeleton covering the
sections a reviewer needs, to be filled in fully during Milestone 5.

**Background:** `README.md` is currently a 0-byte placeholder. `PROJECT_SPEC.md`
§9 requires the repository to let a developer understand, run, extend, and
benchmark the project without external explanation.

**Files expected to change:**
- `README.md`

**Implementation requirements:**
- Add section headers (content may be placeholder text pointing to a later
  milestone) for: Overview, Architecture Summary, Quickstart, Configuration,
  API Reference, Benchmarks, Development, License.
- Link to `docs/PROJECT_SPEC.md` and `docs/ARCHITECTURE.md`.
- Do not fabricate benchmark numbers or finished instructions yet — mark
  incomplete sections clearly (e.g. `> TODO: completed in Milestone 5`).

**Verification steps:**
- Render `README.md` locally (e.g. via a Markdown previewer) and confirm
  all links resolve to existing files.

**Acceptance criteria:**
- README skeleton exists with correct structure and working links.

**Dependencies:** M1-T1.

**Estimated complexity:** Small.

---

### M1-T3 — Initialize `DESIGN_DECISIONS.md` and ADR Directory

**Goal:** Create the design-decision tracking artifacts required by the
architecture's documentation layout.

**Background:** `ARCHITECTURE.md` §5 requires `docs/DESIGN_DECISIONS.md`
and `docs/adr/`. These record decisions made *during implementation* that
are more granular than the architecture document itself (e.g. "why retry
uses exponential backoff with jitter").

**Files expected to change:**
- `docs/DESIGN_DECISIONS.md` (new)
- `docs/adr/0001-record-architecture-decisions.md` (new, meta-ADR describing
  the ADR process itself)

**Implementation requirements:**
- `DESIGN_DECISIONS.md` should reference `docs/ARCHITECTURE.md` §15
  ("Architecture Decision Summary") as the top-level decisions, and state
  that implementation-level decisions will be appended here as ADRs are
  written during Milestones 2–5.
- The meta-ADR should use a minimal ADR template (Context / Decision /
  Consequences).

**Verification steps:**
- Files exist, are valid Markdown, and are linked from `README.md`.

**Acceptance criteria:**
- `docs/DESIGN_DECISIONS.md` and `docs/adr/` exist with initial content.

**Dependencies:** M1-T1.

**Estimated complexity:** Small.

---

### M1-T4 — Create `Dockerfile` for the Gateway Service

**Goal:** Package the FastAPI application as a container image.

**Background:** No `Dockerfile` currently exists anywhere in the
repository. `docker-compose.yml` is present but empty. This is required by
`PROJECT_SPEC.md` §5 ("Docker deployment") and §11 M1 acceptance criteria.

**Files expected to change:**
- `Dockerfile` (new)
- `.dockerignore` (new)

**Implementation requirements:**
- Use a slim official Python base image matching the version used in local
  development.
- Install dependencies from `requirements.txt` in a way that leverages
  Docker layer caching (copy `requirements.txt` before copying source).
- Copy `app/` into the image; set `CMD` to run via `uvicorn app.main:app`
  bound to `0.0.0.0` on a configurable port (default `8000`).
- Add a `.dockerignore` excluding `.venv/`, `.git/`, `tests/`, `docs/`,
  `benchmarks/` (once they exist), and local env files.
- Do not bake secrets (API keys) into the image; they must come from
  environment variables at runtime.

**Verification steps:**
- `docker build -t semantic-llm-gateway .` succeeds.
- `docker run --rm -p 8000:8000 -e GEMINI_API_KEY=... semantic-llm-gateway`
  and `curl http://localhost:8000/` returns the existing root message.

**Acceptance criteria:**
- Image builds successfully and serves the existing API when run standalone.

**Dependencies:** M0-T4.

**Estimated complexity:** Medium.

---

### M1-T5 — Complete `docker-compose.yml` (Gateway + Redis)

**Goal:** Provide a one-command local stack: gateway container + Redis
container, matching `ARCHITECTURE.md` §13 deployment architecture.

**Background:** `docker-compose.yml` currently exists but is empty (0
bytes).

**Files expected to change:**
- `docker-compose.yml`

**Implementation requirements:**
- Define a `redis` service using the official `redis` image with a named
  volume for persistence and no exposed business logic (per architecture:
  "Redis should not contain business logic").
- Define a `gateway` service built from the `Dockerfile` (M1-T4), depending
  on `redis`, with `REDIS_URL` pointing at the `redis` service name, and
  environment variables sourced from an `.env` file (see M1-T6).
- Expose the gateway port to the host (default `8000:8000`).
- Add a healthcheck for the `redis` service (`redis-cli ping`).

**Verification steps:**
- `docker compose up --build` starts both containers without error.
- `curl http://localhost:8000/` succeeds while the stack is running.
- `docker compose down` cleans up without leaving orphaned containers.

**Acceptance criteria:**
- Full stack launches via a single `docker compose up --build` command.

**Dependencies:** M1-T4.

**Estimated complexity:** Small.

---

### M1-T6 — Create `.env.example`

**Goal:** Document every environment variable the application currently
reads, as a copyable template.

**Background:** `app/config.py` reads nine environment variables today.
None are documented in a template file, so onboarding requires reading
source code. `PROJECT_SPEC.md` §11 M1 explicitly requires `.env.example`.

**Files expected to change:**
- `.env.example` (new)

**Implementation requirements:**
- Enumerate every variable currently read in `app/config.py`
  (`REDIS_ENABLED`, `REDIS_URL`, `REDIS_CONNECT_TIMEOUT_SECONDS`,
  `REDIS_SOCKET_TIMEOUT_SECONDS`, `EMBEDDING_MODEL`, `EMBEDDING_DIM`,
  `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`,
  `GEMINI_TEMPERATURE`, `GEMINI_MAX_OUTPUT_TOKENS`, `SIMILARITY_THRESHOLD`,
  `CACHE_NAMESPACE`), each with its current default as a comment and an
  empty or placeholder value where secrets are required.
- Add a one-line comment above each variable explaining its purpose.
- Confirm `.env` (the real file) remains in `.gitignore` (already the case
  per current `.gitignore`).

**Verification steps:**
- Diff every key in `.env.example` against every `os.getenv(...)` call in
  `app/config.py` — the sets must match exactly.

**Acceptance criteria:**
- `.env.example` exists and is a complete, accurate template for current
  configuration.

**Dependencies:** M0-T4.

**Estimated complexity:** Small.

---

### M1-T7 — Milestone 1 Checkpoint: Docker Launch Verification

**Goal:** Confirm the repository foundation is complete and the project is
launchable purely via Docker, closing out Milestone 1.

**Background:** This is the milestone-level verification gate required
before Milestone 2 begins refactoring application code.

**Files expected to change:** None (verification + tag only).

**Implementation requirements:**
- Fresh clone (or clean checkout) → copy `.env.example` to `.env` and fill
  in a real `GEMINI_API_KEY` → `docker compose up --build`.
- Exercise `POST /query` against the running stack exactly as in M0-T3.

**Verification steps:**
- All M1 acceptance criteria from `PROJECT_SPEC.md` §11 are checked off:
  structure finalized, README skeleton, PROJECT_SPEC/ARCHITECTURE in
  `docs/`, DESIGN_DECISIONS initialized, Dockerfile created, Compose
  completed, `.env.example` created, project launches via Docker.
- Tag the commit (e.g. `git tag v2-m1-complete`).

**Acceptance criteria:**
- Project launches end-to-end via Docker Compose with no manual
  intervention beyond populating `.env`.

**Dependencies:** M1-T2, M1-T3, M1-T5, M1-T6.

**Estimated complexity:** Small.

---

# Milestone 2 — Gateway Core

**Objective:** Refactor the proof-of-concept into the modular inference
gateway defined by `ARCHITECTURE.md` §4/§6, without regressing existing
behavior, while adding the currently-missing FR-2 (normalization), FR-3
(exact cache), FR-5 Mock provider, and FR-6 (cache lifecycle) capabilities
required by the specification.

**Deliverable:** A modular gateway capable of optimized inference,
matching the target `app/` package layout.

Tasks in this milestone are ordered so that each new package is introduced
and proven before the next module depends on it, and the legacy flat
modules (`app/cache.py`, `app/llm.py`) are only deleted once nothing
references them (M2-T14).

---

### M2-T1 — Convert `app/config.py` into `app/config/` Package

**Goal:** Relocate configuration into its own package per the target
directory structure, with zero behavior change.

**Background:** `ARCHITECTURE.md` §5/§6 defines `config/` as a dedicated
module owning all environment-variable access, with the rule "No module
should define operational constants internally" and "Subsystems should
never read environment variables directly." Today, `app/config.py` already
centralizes this correctly — this task only relocates it into package form
so later tasks (e.g. adding cache-lifecycle or retry settings) have a
natural home.

**Files expected to change:**
- `app/config.py` → `app/config/settings.py` (moved)
- `app/config/__init__.py` (new, re-exports `settings`)

**Implementation requirements:**
- Move the existing `Settings` class and `settings` singleton verbatim into
  `app/config/settings.py`.
- `app/config/__init__.py` must contain `from app.config.settings import settings`
  so that every existing `from app.config import settings` import elsewhere
  in the codebase keeps working unchanged.
- Do not add, remove, or rename any setting in this task.

**Verification steps:**
- `grep -r "from app.config import" app/` — all call sites still resolve.
- App boots successfully; behavior identical to before the move.

**Acceptance criteria:**
- `app/config.py` no longer exists; `app/config/` package exists;
  no import site elsewhere in `app/` required a change.

**Dependencies:** M1-T7.

**Estimated complexity:** Small.

---

### M2-T2 — Convert `app/embeddings.py` into `app/embeddings/` Package

**Goal:** Relocate embedding generation and similarity computation into a
dedicated package, splitting model loading from similarity math.

**Background:** `ARCHITECTURE.md` §6 "Embedding Module" states it should
own "loading embedding model, generating vectors, similarity computation"
and "should never communicate directly with providers" (already true
today).

**Files expected to change:**
- `app/embeddings.py` → deleted
- `app/embeddings/__init__.py` (new, re-exports public API)
- `app/embeddings/model.py` (new: `initialize_model`, `embed_text`,
  `EmbeddingModelError`, the module-level `_MODEL` singleton)
- `app/embeddings/similarity.py` (new: `cosine_similarity`)

**Implementation requirements:**
- Move code verbatim; do not change the normalization behavior or
  similarity formula (`normalize_embeddings=True` + dot product).
- `app/embeddings/__init__.py` re-exports `initialize_model`, `embed_text`,
  `cosine_similarity`, `EmbeddingModelError` so `from app.embeddings import ...`
  keeps working for all current and pending call sites.

**Verification steps:**
- `python -c "from app.embeddings import embed_text, initialize_model, cosine_similarity, EmbeddingModelError"` succeeds.
- `tests/embedding_demo.py` (unchanged for now) still runs and prints
  similarity scores consistent with pre-refactor output.

**Acceptance criteria:**
- Package exists with split responsibilities; all existing embedding
  behavior is bit-for-bit unchanged.

**Dependencies:** M2-T1.

**Estimated complexity:** Small.

---

### M2-T3 — Define Provider Interface and Migrate Gemini into `app/providers/`

**Goal:** Introduce the provider abstraction required by FR-5, and migrate
the existing Gemini implementation behind it.

**Background:** `ARCHITECTURE.md` §9 requires a common `Provider Interface`
that the pipeline depends on exclusively — "The pipeline communicates only
with the Provider Interface. It never communicates directly with provider
implementations." Today `app/llm.py` hardcodes Gemini directly with no
interface. This task creates the seam that M2-T4 (Mock) and future
providers plug into.

**Files expected to change:**
- `app/providers/__init__.py` (new)
- `app/providers/base.py` (new: abstract `Provider` interface, e.g. an ABC
  with a single method `generate(prompt: str) -> str`, and a shared
  `ProviderError` exception)
- `app/providers/gemini.py` (new: `GeminiProvider` class implementing
  `Provider`, containing the HTTP call logic currently in `app/llm.py`)
- `app/llm.py` — left in place but unused by new code (removed in M2-T14
  once `app/main.py` no longer imports it)

**Implementation requirements:**
- `GeminiLLMError` becomes (or subclasses) `ProviderError` — preserve the
  exact request payload, URL construction, timeout, and error-handling
  behavior from the current `generate_answer` function; only the calling
  convention changes (method on a class instead of a bare function).
- `GeminiProvider.__init__` should read its own settings (API key, model,
  timeout, temperature, max tokens) from `app.config.settings`, matching
  current behavior.
- Do not wire this into `app/main.py` yet — that happens in M2-T14. This
  task only introduces and unit-verifies the new provider module in
  isolation.

**Verification steps:**
- Instantiate `GeminiProvider()` and call `.generate("test question")`
  manually against a real or stubbed Gemini endpoint; confirm output
  matches what `app.llm.generate_answer` would have returned for the same
  input.

**Acceptance criteria:**
- `Provider` interface exists; `GeminiProvider` implements it with
  behavior identical to the current `app/llm.py`.

**Dependencies:** M2-T1.

**Estimated complexity:** Medium.

---

### M2-T4 — Implement Mock Provider

**Goal:** Add the Mock Provider required by `PROJECT_SPEC.md` §5 and
`ARCHITECTURE.md` §9, currently entirely absent from the codebase.

**Background:** The Mock Provider exists "primarily for testing,
benchmarking, development, CI" and "allows the gateway to be evaluated
without consuming external API credits." It is a hard requirement for
Milestone 4 (benchmarking) and Milestone 5 (CI), since neither should
depend on a real Gemini API key.

**Files expected to change:**
- `app/providers/mock.py` (new: `MockProvider` implementing `Provider`)

**Implementation requirements:**
- `MockProvider.generate(prompt)` returns a deterministic response derived
  from the input (e.g. `f"Mock response to: {prompt}"`), with no network
  I/O and no sleep/delay beyond what's needed to look realistic in
  benchmarks (if any artificial latency is added, it must be a fixed,
  configurable constant — not random — to keep benchmarks reproducible).
- Must never raise `ProviderError` under normal operation, since it has no
  external dependency that can fail.

**Verification steps:**
- Unit-style manual check: `MockProvider().generate("hello")` returns a
  non-empty, deterministic string; calling it twice with the same input
  returns the same output.

**Acceptance criteria:**
- `MockProvider` implements `Provider` and requires no external
  credentials or network access.

**Dependencies:** M2-T3.

**Estimated complexity:** Small.

---

### M2-T5 — Implement Provider Router

**Goal:** Select the active provider implementation based on configuration,
so the pipeline (built in M2-T13) never imports a concrete provider class.

**Background:** `ARCHITECTURE.md` §4 "Provider Router" — "Selects the
appropriate LLM provider... hides provider-specific implementation details
from the pipeline." `PROJECT_SPEC.md` FR-5 requires this abstraction.

**Files expected to change:**
- `app/providers/router.py` (new: `get_provider() -> Provider`)
- `app/config/settings.py` (add `active_provider` setting, default
  `"gemini"`, reading `ACTIVE_PROVIDER` env var)
- `.env.example` (add `ACTIVE_PROVIDER` with a comment)

**Implementation requirements:**
- `get_provider()` returns a `GeminiProvider` or `MockProvider` instance
  based on `settings.active_provider` (case-insensitive `"gemini"` /
  `"mock"`); raise a clear configuration error for unknown values at
  startup rather than at first request (fail-fast, per
  `ARCHITECTURE.md` §13 "If critical components fail initialization,
  startup should fail immediately").
- Provider instances may be cached/singleton after first resolution to
  avoid repeated construction cost.

**Verification steps:**
- Set `ACTIVE_PROVIDER=mock`, call `get_provider()`, confirm a
  `MockProvider` instance is returned.
- Set `ACTIVE_PROVIDER=gemini`, confirm a `GeminiProvider` instance is
  returned.
- Set `ACTIVE_PROVIDER=unknown`, confirm a clear exception is raised.

**Acceptance criteria:**
- Provider selection is entirely configuration-driven; no code change is
  needed to switch providers.

**Dependencies:** M2-T3, M2-T4.

**Estimated complexity:** Small.

---

### M2-T6 — Add Retry Handling with Exponential Backoff to Provider Calls

**Goal:** Satisfy FR-5/§9 "Retry Strategy" — recover from transient
provider failures (HTTP 429, 503, connection timeout) using exponential
backoff, currently entirely absent.

**Background:** `ARCHITECTURE.md` §9 states retryable failures should use
exponential backoff while permanent failures return immediately.
`PROJECT_SPEC.md` §7 "Reliability" requires this. Today, any Gemini failure
propagates immediately as a `502`.

**Files expected to change:**
- `app/providers/retry.py` (new: a small retry decorator/wrapper,
  e.g. `with_retry(provider: Provider, max_attempts, base_delay) -> Provider`
  or a mixin applied inside `GeminiProvider`)
- `app/providers/gemini.py` (apply retry wrapper around the network call)
- `app/config/settings.py` (add `provider_retry_max_attempts`,
  `provider_retry_base_delay_seconds`)
- `.env.example` (document the two new settings)

**Implementation requirements:**
- Retry only on classified-transient errors (HTTP 429/503, connection
  timeout); do not retry on 4xx errors other than 429, or on response
  parsing failures.
- Use exponential backoff (`base_delay * 2^attempt`), with an upper bound
  on attempts from configuration.
- `MockProvider` is unaffected (no network calls to retry).
- Retries must be synchronous and bounded — no unbounded retry loops.

**Verification steps:**
- Simulate a transient failure (e.g. temporarily point `GEMINI_MODEL`/URL
  at an endpoint returning 503, or use a test double) and confirm multiple
  attempts occur with increasing delay before ultimately succeeding or
  exhausting attempts.
- Confirm a non-retryable error (e.g. HTTP 400) fails immediately without
  retrying.

**Acceptance criteria:**
- Transient provider failures are retried with exponential backoff up to a
  configurable limit; permanent failures fail fast.

**Dependencies:** M2-T3.

**Estimated complexity:** Medium.

---

### M2-T7 — Extract Cache Storage Abstraction

**Goal:** Separate the Redis-vs-memory persistence mechanics currently
embedded in `SemanticCache` into a standalone, reusable storage layer, so
both the exact cache (M2-T8) and semantic cache (M2-T9) can share it.

**Background:** `ARCHITECTURE.md` §6 "Persistence Module" — "writing cache
entries, reading cache entries... Storage implementation should remain
replaceable." Today, Redis connection handling, fallback logic, and
serialization live inline inside `SemanticCache` in `app/cache.py`, coupled
to the semantic-specific `CacheEntry` shape.

**Files expected to change:**
- `app/cache/__init__.py` (new)
- `app/cache/storage.py` (new: a generic `CacheStorage` class wrapping the
  current Redis-connect-with-fallback logic, exposing generic
  `append(key: str, value: dict) -> None` and `read_all(key: str) -> list[dict]`
  operations over JSON-serializable dicts, keyed by a caller-supplied Redis
  key rather than a hardcoded namespace)

**Implementation requirements:**
- Preserve current behavior exactly: attempt Redis connection at
  construction (respecting `redis_enabled`, timeouts), `ping()` to confirm,
  fall back to an in-memory list per key on any connection or runtime
  error, log the same warning/info messages as today.
- Do not yet delete `app/cache.py` — this task only introduces the new
  shared storage module; migration of `SemanticCache` onto it happens in
  M2-T9.

**Verification steps:**
- With Redis running: `CacheStorage().append("test:key", {"a": 1})` then
  `.read_all("test:key")` returns `[{"a": 1}]`.
- With Redis stopped: same sequence works via in-memory fallback, and a
  warning is logged.

**Acceptance criteria:**
- `CacheStorage` correctly persists and retrieves arbitrary dict payloads
  under caller-specified keys, with the same Redis/fallback semantics as
  the current `SemanticCache`.

**Dependencies:** M2-T1.

**Estimated complexity:** Medium.

---

### M2-T8 — Implement Exact Cache

**Goal:** Implement FR-3, the exact-match cache lookup stage that must run
before any embedding generation — entirely absent from the current
codebase.

**Background:** `ARCHITECTURE.md` §8 "Exact Cache" — deterministic,
constant-time lookup keyed on the *normalized* request, zero embedding
cost, "fastest possible execution path." This depends on normalization
(M2-T12) conceptually but can be implemented and unit-tested against a
pre-normalized string first, then wired to real normalization when the
pipeline is assembled in M2-T13.

**Files expected to change:**
- `app/cache/exact.py` (new: `ExactCache` class with `get(normalized_request: str) -> Optional[CacheEntry]`
  and `set(normalized_request: str, entry: CacheEntry) -> None`, backed by
  `CacheStorage` from M2-T7 under a distinct Redis key, e.g.
  `{namespace}:exact`)

**Implementation requirements:**
- Lookup is by exact string equality on the normalized request — no
  similarity computation.
- Store the same `CacheEntry` shape used elsewhere (see M2-T11) so a hit
  returns metadata consistent with semantic-cache hits from the pipeline's
  point of view.
- Use a dict/hash-map style lookup (e.g. Redis hash or a `{key: entry}`
  JSON blob) rather than the semantic cache's linear list scan — this is
  what makes it "fastest."

**Verification steps:**
- `ExactCache().set("what is fastapi", entry)` then
  `ExactCache().get("what is fastapi")` returns the same entry.
- `ExactCache().get("something never stored")` returns `None`.

**Acceptance criteria:**
- Exact cache performs O(1)-style lookup with no embedding generation
  involved, independent of the semantic cache.

**Dependencies:** M2-T7, M2-T11.

**Estimated complexity:** Medium.

---

### M2-T9 — Refactor Semantic Cache into `app/cache/semantic.py`

**Goal:** Move `SemanticCache` out of the flat `app/cache.py` file into the
new `app/cache/` package, rebuilding it on top of the shared `CacheStorage`
(M2-T7), with zero behavioral regression.

**Background:** `PROJECT_SPEC.md` §11 M2 acceptance criteria explicitly
requires "Existing semantic cache refactored without regressions." This is
the highest-risk task in the milestone — it must reproduce the current
linear-scan-and-cosine-similarity behavior exactly.

**Files expected to change:**
- `app/cache.py` — deleted once this task and M2-T14 confirm no remaining
  imports
- `app/cache/semantic.py` (new: `SemanticCache` class, same public
  `search(embedding) -> tuple[Optional[CacheEntry], float]` and
  `save(question, answer, embedding) -> None` methods)

**Implementation requirements:**
- Internally delegate storage to `CacheStorage` under key
  `{namespace}:semantic` (preserving the exact current Redis key value —
  `{namespace}:entries` — is not required, but note this changes the Redis
  key name; document this explicitly as a **breaking change to persisted
  cache data** in `docs/DESIGN_DECISIONS.md`, since existing Redis data
  under the old key becomes unreachable. This is acceptable because
  Version 2 has not shipped yet and no production cache data exists).
  Alternatively, keep the exact same key `{namespace}:entries` to avoid
  any ambiguity — **prefer this option** unless a reviewer decides
  otherwise.
- Preserve the exact best-match linear scan and cosine similarity logic
  (highest score wins, `0.0` default when store is empty).
  This directly matches `ARCHITECTURE.md` §8 "Version 2 performs
  best-match retrieval."

**Verification steps:**
- Repeat the M0-T3 semantic-similarity scenario against the refactored
  cache and confirm identical `similarity_score` output for the same
  inputs as the pre-refactor baseline.

**Acceptance criteria:**
- `SemanticCache` behaves identically to the pre-refactor implementation
  from the caller's perspective; internal storage now goes through
  `CacheStorage`.

**Dependencies:** M2-T7, M2-T11.

**Estimated complexity:** Medium.

---

### M2-T10 — Implement Cache Lifecycle (Expiration + Hit Count)

**Goal:** Implement FR-6 lifecycle management — currently, cache entries
never expire and have no hit counter, both required by
`ARCHITECTURE.md` §7/§8.

**Background:** `ARCHITECTURE.md` §7 "Cache Entry" specifies every entry
must carry a creation timestamp, expiration timestamp, and hit counter.
§8 "Cache Lifecycle" defines the Created → Active → Expired → Removed
flow. None of this exists today — entries are stored forever with no
metadata beyond question/answer/embedding.

**Files expected to change:**
- `app/models/cache.py` (extend `CacheEntry` — see M2-T11 — with
  `created_at`, `expires_at`, `hit_count` fields)
- `app/cache/exact.py`, `app/cache/semantic.py` (apply expiration checks on
  read: skip/purge entries where `expires_at` has passed; increment
  `hit_count` on a successful hit)
- `app/config/settings.py` (add `cache_ttl_seconds`, default to a sane
  value e.g. `86400`)
- `.env.example` (document `CACHE_TTL_SECONDS`)

**Implementation requirements:**
- On `save()`, compute `expires_at = now + cache_ttl_seconds`.
- On lookup, entries with `expires_at` in the past must be treated as
  misses and excluded from similarity comparison / exact match.
- Timestamps must come from Python's own `time.time()` at request time —
  this is a runtime application concern, not a build-time constant.
- Expired entries may be purged lazily (removed from the store the next
  time they're encountered during a scan) rather than requiring a
  background sweeper — a background sweeper is explicitly out of scope
  per "Simplicity Over Novelty."

**Verification steps:**
- Set `CACHE_TTL_SECONDS=1`, save an entry, wait >1s, confirm a lookup for
  that entry now misses.
- Save an entry, hit it three times, confirm `hit_count == 3` if inspected
  directly in storage.

**Acceptance criteria:**
- Cache entries expire according to configuration; hit counts increment on
  each successful hit; expired entries never satisfy a lookup.

**Dependencies:** M2-T8, M2-T9.

**Estimated complexity:** Medium.

---

### M2-T11 — Reorganize Shared Models into `app/models/` Package

**Goal:** Relocate `QueryRequest`/`QueryResponse` and introduce a shared
`CacheEntry` model in the location the architecture specifies, decoupling
it from the semantic-cache-specific dataclass currently defined inline in
`app/cache.py`.

**Background:** `ARCHITECTURE.md` §5/§6 "models/" — "Contains shared
request and response models... cache models." Today, `QueryRequest`/
`QueryResponse` live in `app/models.py`, while `CacheEntry` is a separate
dataclass defined inside `app/cache.py` and lacks the lifecycle fields
needed by M2-T10.

**Files expected to change:**
- `app/models.py` — deleted
- `app/models/__init__.py` (new, re-exports everything below)
- `app/models/request.py` (new: `QueryRequest`, moved verbatim)
- `app/models/response.py` (new: `QueryResponse`, moved verbatim for now —
  field additions for cache-layer transparency happen in M2-T14 if needed)
- `app/models/cache.py` (new: `CacheEntry` dataclass, with `question`,
  `answer`, `embedding` fields moved from `app/cache.py`, plus the new
  `created_at`, `expires_at`, `hit_count` fields consumed by M2-T10)

**Implementation requirements:**
- This task must land *before* M2-T8/T9/T10 so those tasks can import the
  finalized `CacheEntry` shape directly — note the Dependencies fields
  above already reflect this ordering.
- Preserve `QueryRequest`/`QueryResponse` field names and validation
  exactly.

**Verification steps:**
- `from app.models import QueryRequest, QueryResponse, CacheEntry` succeeds.

**Acceptance criteria:**
- `app/models.py` no longer exists; package exists with the three
  submodules described.

**Dependencies:** M2-T1.

**Estimated complexity:** Small.

---

### M2-T12 — Implement Request Normalizer

**Goal:** Implement FR-2, currently entirely absent — no normalization of
any kind happens today before cache lookup.

**Background:** `ARCHITECTURE.md` §6 "Normalization Module" — "Transform
user prompts into canonical form... maximize exact cache hits, preserve
semantic meaning, remove formatting differences." Today `request.question`
is used completely unmodified for both exact matching (which doesn't exist
yet) and embedding.

**Files expected to change:**
- `app/services/__init__.py` (new)
- `app/services/normalization.py` (new: `normalize(text: str) -> str`)
- `app/config/settings.py` (add `normalize_strip_punctuation`, a boolean,
  default `False`, per FR-2's "configurable punctuation handling")
- `.env.example` (document the new setting)

**Implementation requirements:**
- At minimum: trim leading/trailing whitespace, lowercase, collapse
  repeated internal whitespace to a single space, apply Unicode NFKC
  normalization.
- If `normalize_strip_punctuation` is enabled, strip trailing sentence
  punctuation (e.g. `?`, `.`, `!`) — must never alter meaning-bearing
  characters (e.g. do not strip `?` from inside a word, do not touch
  apostrophes in contractions).
- Pure function, no I/O, no dependency on cache/embeddings/config beyond
  the one boolean flag.

**Verification steps:**
- `normalize("  What is   FastAPI?  ")` → `"what is fastapi?"` (or without
  `?` if punctuation-stripping enabled) — deterministic for the same input.
- `normalize("What is FastAPI?")` and `normalize("what is fastapi?")`
  produce the same output.

**Acceptance criteria:**
- Normalizer is a pure, independently testable function satisfying FR-2's
  listed techniques, wired into no other module yet (wiring happens in
  M2-T13).

**Dependencies:** M2-T1.

**Estimated complexity:** Small.

---

### M2-T13 — Implement Inference Pipeline Orchestrator

**Goal:** Build the central orchestration component required by
`ARCHITECTURE.md` §4 "Inference Pipeline" — the single place where
normalization, exact cache, semantic cache, provider routing, persistence,
and (later, Milestone 3) metrics/logging are coordinated. This does not
exist today; `app/main.py` currently performs this coordination directly
inside the route handler, which the architecture explicitly forbids
("HTTP endpoints should contain almost no business logic").

**Files expected to change:**
- `app/services/pipeline.py` (new: `InferencePipeline` class or module-level
  `run_query(question: str) -> PipelineResult` function)

**Implementation requirements:**
- Implement exactly the ten-step flow from `ARCHITECTURE.md` §3:
  1. accept a validated question string (validation itself stays in the API
     layer per M2-T14)
  2. normalize (M2-T12)
  3. exact cache lookup (M2-T8) — on hit, return immediately, skip
     embedding entirely
  4. on exact miss: generate embedding (M2-T2)
  5. semantic cache lookup (M2-T9) against the threshold from
     `settings.similarity_threshold` — on hit, return
  6. on semantic miss: resolve provider via router (M2-T5)
  7. invoke provider (with retry, M2-T6)
  8. persist the result into **both** exact cache and semantic cache
     (M2-T8, M2-T9) so future identical *and* future similar requests can
     both benefit
  9. (metrics/logging hooks are added in Milestone 3 — leave clearly
     marked extension points, e.g. a no-op callback parameter, but do not
     implement metrics logic itself here)
  10. return a `PipelineResult` carrying: answer, cache hit type
      (`"exact"` / `"semantic"` / `"none"`), similarity score, provider used
      (when applicable).
- The pipeline must not import anything from `app.api` (no upward
  dependency), matching the dependency direction in
  `ARCHITECTURE.md` §2/§6.
- The pipeline is the *only* place that talks to normalization, cache, and
  providers — no other module should coordinate more than one of these.

**Verification steps:**
- Call `run_query("What is FastAPI?")` directly (not via HTTP) with
  `ACTIVE_PROVIDER=mock`:
  - first call → provider path, both caches populated
  - second identical call → exact cache hit, no embedding generated (can
    be confirmed via a temporary log/print showing embedding was skipped)
  - a semantically similar third call → semantic cache hit
- Repeat with `ACTIVE_PROVIDER=gemini` to confirm parity with M0-T3.

**Acceptance criteria:**
- Pipeline reproduces the full FR-1 through FR-6 flow end-to-end,
  independent of any HTTP transport concern.

**Dependencies:** M2-T5, M2-T6, M2-T8, M2-T9, M2-T10, M2-T12.

**Estimated complexity:** Large.

---

### M2-T14 — Refactor API Layer into `app/api/` Package; Retire Legacy Modules

**Goal:** Make `app/main.py` thin, delegating entirely to the pipeline, per
`ARCHITECTURE.md` §4 "Layer 1 — API Layer... contains no optimization
logic," and remove the now-dead legacy flat modules.

**Background:** Today `app/main.py` directly calls `embed_text`,
`cache.search`, and `generate_answer` inline inside the route handler —
exactly the coupling the architecture forbids. This task is the final
integration step of Milestone 2.

**Files expected to change:**
- `app/api/__init__.py` (new)
- `app/api/routes.py` (new: `/` and `POST /query` route handlers, calling
  only `app.services.pipeline`)
- `app/main.py` (rewritten: FastAPI app factory, startup event wiring
  `initialize_model()`, `include_router` from `app.api.routes`)
- `app/llm.py` — deleted (superseded by `app/providers/gemini.py`)
- `app/cache.py` — deleted if not already removed in M2-T9

**Implementation requirements:**
- `POST /query` handler: validate via `QueryRequest` (unchanged), call the
  pipeline, map `PipelineResult` to `QueryResponse` preserving the
  existing external field names (`answer`, `cache_hit`, `similarity_score`,
  `source`) — **backward compatibility requirement**: `source` must still
  resolve to a value a pre-refactor client would recognize; map the
  pipeline's finer-grained `"exact"`/`"semantic"` outcomes to `source="cache"`
  and `"none"` to `source="llm"`, exactly as today. Do not break the
  existing response contract in this task — richer source detail (e.g. an
  additional `cache_layer` field) may be proposed via a new ADR but is not
  required by this roadmap.
- HTTP error mapping (500 for embedding failure, 502 for provider failure)
  must be preserved exactly as today, now sourced from exceptions raised
  by the pipeline/provider layer instead of inline `try/except` in the
  handler.
- Confirm no remaining import anywhere in `app/` references `app.llm` or
  the old `app.cache` module before deleting them.

**Verification steps:**
- `grep -rn "app\.llm\|app\.cache\b" app/` returns no matches once this
  task is done (aside from `app/providers`, `app/cache/` package paths).
- Full manual replay of M0-T3's three scenarios against the running
  refactored app produces byte-identical JSON response shapes (field names
  and semantics) to the pre-refactor baseline.

**Acceptance criteria:**
- `app/main.py` contains no caching, provider, or embedding logic;
  external API behavior is unchanged from the Milestone 0 baseline;
  `app/llm.py` and the flat `app/cache.py` no longer exist.

**Dependencies:** M2-T13.

**Estimated complexity:** Medium.

---

### M2-T15 — Milestone 2 Checkpoint: Full Pipeline Regression Verification

**Goal:** Confirm the refactored gateway is behaviorally equivalent to (or
intentionally, documented-ly improved from) the Milestone 0 baseline, and
that the new FR-2/FR-3/FR-5(Mock)/FR-6 capabilities work correctly.

**Files expected to change:** None (verification + tag only).

**Implementation requirements:**
- Re-run the full Docker Compose stack (`docker compose up --build`).
- Execute, against the running stack:
  - the three M0-T3 scenarios (novel question, exact repeat, semantic
    near-duplicate) with `ACTIVE_PROVIDER=gemini`
  - the same three scenarios with `ACTIVE_PROVIDER=mock`
  - a TTL expiration check (short `CACHE_TTL_SECONDS`, confirm expiry)

**Verification steps:**
- All scenarios above produce correct, expected results.
- `PROJECT_SPEC.md` §11 M2 acceptance criteria all check off: provider
  abstraction, request normalization, exact cache, semantic cache
  refactored without regression, cache lifecycle, configuration
  finalized, existing API behavior preserved.
- Tag the commit (`git tag v2-m2-complete`).

**Acceptance criteria:**
- Modular gateway is fully functional via Docker Compose with no
  regressions versus the Milestone 0 baseline.

**Dependencies:** M2-T14.

**Estimated complexity:** Medium.

---

# Milestone 3 — Observability

**Objective:** Expose operational insight into gateway behavior per
`ARCHITECTURE.md` §10, currently entirely absent (no `/health`, no
`/metrics`, no structured logging, no request IDs).

**Deliverable:** Observable inference gateway.

---

### M3-T1 — Add Request Context with Request ID

**Goal:** Give every request a unique identifier propagated through
logging, per `ARCHITECTURE.md` §10 "Request Context."

**Background:** Currently, log lines have no way to be correlated to a
specific request; concurrent requests' logs are indistinguishable.

**Files expected to change:**
- `app/services/request_context.py` (new: a `contextvars`-based holder for
  `request_id`, plus a helper to generate one)
- `app/api/routes.py` (or a new FastAPI middleware in `app/main.py`:
  generate a UUID per incoming request, store it in the context var,
  optionally echo it back as an `X-Request-ID` response header)

**Implementation requirements:**
- Use Python's `contextvars` (not a global/module-level mutable, which
  would leak across concurrent requests) so the ID is safely scoped per
  request even under async concurrency.
- Do not require callers to pass the request ID explicitly through every
  function signature — it should be retrievable ambiently by the logging
  layer (M3-T2).

**Verification steps:**
- Issue two concurrent requests; confirm each gets a distinct ID and log
  lines for each request all carry the same ID, with no cross-
  contamination.

**Acceptance criteria:**
- Every request has a unique, retrievable request ID available throughout
  its lifecycle.

**Dependencies:** M2-T15.

**Estimated complexity:** Small.

---

### M3-T2 — Implement Structured Logging

**Goal:** Replace ad hoc `logger.info(...)` calls with structured,
lifecycle-event logging carrying the request ID, per
`ARCHITECTURE.md` §10 "Structured Logging."

**Background:** Current logging (in `app/main.py`/`app/cache.py`/`app/llm.py`
pre-refactor, now spread across the new package modules) is plain string
interpolation with no consistent event taxonomy or request correlation.

**Files expected to change:**
- `app/services/logging_config.py` (new: configures a structured — e.g.
  JSON-line — log formatter, and a small helper `log_event(event: str, **fields)`
  that automatically attaches the current request ID from M3-T1)
- `app/main.py` (call logging configuration at startup)
- `app/services/pipeline.py`, `app/providers/gemini.py`,
  `app/cache/exact.py`, `app/cache/semantic.py` (replace existing
  `logger.info`/`logger.warning` calls with `log_event(...)` calls for the
  lifecycle events listed in `ARCHITECTURE.md` §3: request received,
  normalization complete, exact cache lookup, semantic cache lookup,
  provider request, cache persistence, request completed)

**Implementation requirements:**
- Preserve all currently-logged information (e.g. similarity scores, Redis
  fallback warnings) — this task reformats/correlates, it does not remove
  visibility.
- Structured format must remain human-readable in local development (per
  `PROJECT_SPEC.md` "Logs should prioritize readability and debugging") —
  a single-line JSON or key=value format is acceptable.

**Verification steps:**
- Trigger a full request lifecycle; confirm the log stream shows every
  listed lifecycle event, each tagged with the same request ID, in the
  correct order.

**Acceptance criteria:**
- Every stage of the request lifecycle emits a correlated, structured log
  event; no prior log information is lost.

**Dependencies:** M3-T1.

**Estimated complexity:** Medium.

---

### M3-T3 — Implement Metrics Collector

**Goal:** Implement FR-7 — currently there is no metrics collection of any
kind in the codebase.

**Background:** `ARCHITECTURE.md` §10 "Metrics Categories" specifies
Request, Cache, Provider, Performance, and Optimization metrics. Per
`ARCHITECTURE.md` §10 "Observability Philosophy," the collector must only
*observe* — it must never influence pipeline control flow, and it must
never block request execution (`PROJECT_SPEC.md` FR-7).

**Files expected to change:**
- `app/metrics/__init__.py` (new)
- `app/metrics/collector.py` (new: a thread-safe in-process
  `MetricsCollector` singleton with methods like
  `record_request(...)`, `record_cache_result(layer, hit: bool)`,
  `record_provider_call(provider, latency_ms, success: bool, retries: int)`,
  and a `snapshot() -> dict` method returning current aggregate values)

**Implementation requirements:**
- Use simple in-memory counters/aggregates guarded by a lock (or
  `threading.Lock`) — no external dependency (Prometheus etc. is explicitly
  out of scope per `PROJECT_SPEC.md` §4).
- Track at minimum: total requests, exact-cache hits, semantic-cache hits,
  cache misses, provider requests, provider failures, retry count,
  average/min/max latency, and a simple estimated-cost/tokens-avoided
  counter (e.g. count of provider calls avoided by caching — full cost
  modeling is deferred to Milestone 4's benchmark report).
- Recording methods must be cheap (dict/counter increments only) so they
  never meaningfully add latency to the request path.

**Verification steps:**
- Directly call the collector's recording methods and confirm
  `snapshot()` reflects accurate cumulative counts.
- Confirm collector methods do not raise even under concurrent access
  (basic concurrent-call smoke test).

**Acceptance criteria:**
- `MetricsCollector` correctly aggregates all listed categories without
  affecting request latency in any measurable way.

**Dependencies:** M2-T15.

**Estimated complexity:** Medium.

---

### M3-T4 — Implement Metrics Endpoint

**Goal:** Implement FR-7's requirement that metrics be "queryable through
an API endpoint."

**Files expected to change:**
- `app/api/routes.py` (add `GET /metrics`)

**Implementation requirements:**
- Return `MetricsCollector.snapshot()` as JSON.
- Per `ARCHITECTURE.md` §10, the endpoint "should not expose sensitive
  implementation details" — do not include raw cache contents, API keys,
  or Redis connection strings; aggregate numbers only.

**Verification steps:**
- `GET /metrics` returns a 200 with the expected JSON shape both before
  and after issuing `/query` requests, with counts changing accordingly.

**Acceptance criteria:**
- `/metrics` is publicly queryable and reflects live gateway state.

**Dependencies:** M3-T3.

**Estimated complexity:** Small.

---

### M3-T5 — Implement Health Endpoint

**Goal:** Implement FR-8, currently entirely absent.

**Background:** `ARCHITECTURE.md` §10 "Health Endpoint" — reports
readiness of Redis connectivity, embedding model status, and provider
availability/configuration.

**Files expected to change:**
- `app/services/health.py` (new: a `check_health() -> dict` aggregating
  component checks)
- `app/api/routes.py` (add `GET /health`)

**Implementation requirements:**
- Check: (a) application up (trivially true if serving), (b) Redis
  connectivity (reuse `CacheStorage`'s existing connection state rather
  than opening a new connection per health check), (c) embedding model
  loaded (`app.embeddings.model` singleton is non-`None`), (d) active
  provider is configured (e.g. Gemini API key present when
  `ACTIVE_PROVIDER=gemini`, always healthy for `mock`).
- Return per-component status plus an overall status; use HTTP 200 for
  healthy/degraded (Redis down but falling back is "degraded," not
  "down," consistent with `PROJECT_SPEC.md` "gateway shall continue
  operating gracefully if persistent storage is temporarily unavailable")
  and use a non-200 status only if the application genuinely cannot serve
  requests (e.g. embedding model failed to load).

**Verification steps:**
- With everything healthy: `GET /health` → overall `"healthy"`.
- With Redis stopped: `GET /health` → Redis component reports
  degraded/unavailable, overall status reflects degraded-but-serving,
  HTTP status remains 200.

**Acceptance criteria:**
- `/health` accurately reports the state of all major subsystems.

**Dependencies:** M2-T15.

**Estimated complexity:** Small.

---

### M3-T6 — Wire Pipeline to Emit Metrics and Structured Logs

**Goal:** Connect the previously-stubbed extension points in
`app/services/pipeline.py` (left as no-ops in M2-T13) to the real
`MetricsCollector` (M3-T3) and structured logging (M3-T2).

**Background:** This is the integration task that makes Milestone 3's
components actually observe live traffic, without the pipeline importing
metrics/logging implementation details beyond a narrow call interface —
preserving `ARCHITECTURE.md` §10 "Observability should observe the
system. It should never control the system."

**Files expected to change:**
- `app/services/pipeline.py` (replace no-op hooks with real calls to
  `log_event(...)` and `MetricsCollector` methods at each of the ten
  lifecycle steps)
- `app/providers/gemini.py`, `app/providers/retry.py` (emit
  provider-latency and retry-count metrics)

**Implementation requirements:**
- Every branch of the pipeline (exact hit, semantic hit, miss→provider,
  provider failure) must record both a log event and a metrics update.
- Metrics/logging calls must not be able to raise exceptions that abort
  the request — wrap them defensively if needed, since observability must
  never break the golden path.

**Verification steps:**
- Run the three canonical scenarios (exact hit, semantic hit, miss) and
  confirm `/metrics` counters increment correctly per scenario, and log
  output shows the correct correlated event sequence for each.

**Acceptance criteria:**
- Live traffic is fully observable via `/metrics` and structured logs
  with no impact on pipeline correctness or latency-critical paths.

**Dependencies:** M3-T2, M3-T3, M3-T4, M3-T5.

**Estimated complexity:** Medium.

---

### M3-T7 — Milestone 3 Checkpoint: Observability Verification

**Goal:** Confirm Milestone 3's acceptance criteria are met end-to-end.

**Files expected to change:** None (verification + tag only).

**Implementation requirements:**
- Full stack up via Docker Compose.
- Drive a mixed sequence of requests (novel, exact-repeat, semantic-near,
  provider failure simulation) and inspect `/health`, `/metrics`, and log
  output together.

**Verification steps:**
- All `PROJECT_SPEC.md` §11 M3 acceptance criteria check off: health
  endpoint, metrics endpoint, structured request logging, request
  identifiers, operational metrics verified.
- Tag the commit (`git tag v2-m3-complete`).

**Acceptance criteria:**
- Gateway is fully observable per the architecture's observability
  philosophy.

**Dependencies:** M3-T6.

**Estimated complexity:** Small.

---

# Milestone 4 — Benchmarking & Evaluation

**Objective:** Implement FR-9 and demonstrate optimization effectiveness
through measurable evidence, per `ARCHITECTURE.md` §12. Nothing in this
area exists in the repository today.

**Deliverable:** Evidence-based performance evaluation.

---

### M4-T1 — Design and Author Benchmark Dataset

**Goal:** Create the deterministic dataset required by
`ARCHITECTURE.md` §12 "Benchmark Dataset."

**Files expected to change:**
- `benchmarks/__init__.py` (new)
- `benchmarks/datasets/basic_workload.json` (new)

**Implementation requirements:**
- Include, per `ARCHITECTURE.md` §12: repeated prompts (identical strings
  sent multiple times, to exercise the exact cache), semantically similar
  prompts (paraphrases, to exercise the semantic cache), unique/one-off
  prompts (to exercise the provider path and confirm no false-positive
  cache hits), organized as a flat ordered list of `{"prompt": str,
  "category": "repeated"|"similar"|"unique"}` records.
- The dataset content itself must be static and versioned in git — no
  randomness — so benchmark runs are reproducible (`PROJECT_SPEC.md` §7
  "Reproducibility").

**Verification steps:**
- Dataset parses as valid JSON; manually confirm each category has at
  least one representative case matching its intent (e.g. a "similar" pair
  that a human would judge as paraphrases).

**Acceptance criteria:**
- A static, version-controlled dataset exists covering all three required
  workload categories.

**Dependencies:** M3-T7.

**Estimated complexity:** Small.

---

### M4-T2 — Implement Benchmark Runner

**Goal:** Implement the client-side benchmark driver described in
`ARCHITECTURE.md` §12 "Benchmark Workflow," which must interact with the
gateway "exactly as a normal client would" — i.e. over HTTP, not by calling
internal Python functions directly.

**Files expected to change:**
- `benchmarks/runner.py` (new: loads a dataset, sequentially issues
  `POST /query` HTTP requests against a configurable base URL, records
  per-request latency and the response's `cache_hit`/`source` fields)

**Implementation requirements:**
- Must run against a live gateway instance (e.g. the Docker Compose stack)
  with `ACTIVE_PROVIDER=mock` so runs are free, fast, and reproducible
  without an external API key — this is precisely why the Mock Provider
  (M2-T4) is a Milestone 2 dependency of Milestone 4, per
  `ARCHITECTURE.md` §9 "Mock Provider... allows the gateway to be
  evaluated without consuming external API credits."
- Record wall-clock latency per request and the raw response body for
  later aggregation (M4-T3) rather than computing summary stats inline —
  keep this module's responsibility limited to *driving* the workload.

**Verification steps:**
- Run against a live local stack; confirm it produces one recorded result
  per dataset entry with no crashes, and that "repeated" category entries
  show later occurrences with `cache_hit: true`.

**Acceptance criteria:**
- Runner executes the full dataset against a live gateway and produces raw
  per-request results.

**Dependencies:** M4-T1, M2-T15 (Mock Provider), M3-T7 (metrics available
for cross-checking).

**Estimated complexity:** Medium.

---

### M4-T3 — Implement Benchmark Report Generator

**Goal:** Aggregate raw runner output into the structured report required
by `ARCHITECTURE.md` §12 "Benchmark Output."

**Files expected to change:**
- `benchmarks/report.py` (new: consumes `runner.py`'s raw results, computes
  average/min/max latency, cache hit rate by category, exact-vs-semantic
  hit breakdown, provider calls avoided, and an estimated cost reduction
  using a simple configurable `$ per provider call` constant, writing both
  a machine-readable JSON report and a human-readable Markdown summary)
- `benchmarks/reports/.gitkeep` (new, directory placeholder)

**Implementation requirements:**
- Cost/token-savings estimates must be clearly labeled as *estimates*
  based on a documented, configurable assumption (e.g. "$0.0005 per
  avoided call") — never presented as measured real spend, per
  `PROJECT_SPEC.md` §3 Goal 3 ("estimated") and §7 "Reproducibility"
  ("Performance claims must be measurable rather than anecdotal" — the
  method must be transparent even where the dollar figure is an estimate).
- Output must include the benchmark configuration used (dataset name,
  provider, thresholds) alongside results, per `ARCHITECTURE.md` §12
  "Benchmark Output."

**Verification steps:**
- Feed a known, hand-computed set of raw results through the report
  generator and confirm the aggregate statistics match manual calculation.

**Acceptance criteria:**
- Report generator produces accurate, reproducible aggregate statistics in
  both JSON and Markdown form.

**Dependencies:** M4-T2.

**Estimated complexity:** Medium.

---

### M4-T4 — Add Benchmark Execution Script

**Goal:** Provide a single documented command to run the full benchmark
end-to-end, per `ARCHITECTURE.md` §5 "scripts/... benchmark execution."

**Files expected to change:**
- `scripts/run_benchmark.py` (new: thin CLI wrapper invoking
  `benchmarks/runner.py` then `benchmarks/report.py`, with a `--base-url`
  and `--dataset` argument)

**Implementation requirements:**
- Must be runnable with no arguments against the default local Docker
  Compose stack (sane defaults for base URL and dataset path).
- Print the Markdown summary to stdout in addition to writing it to
  `benchmarks/reports/`.

**Verification steps:**
- `python scripts/run_benchmark.py` against a running local stack produces
  a report file and prints a summary with no errors.

**Acceptance criteria:**
- A single command runs the complete benchmark workflow.

**Dependencies:** M4-T3.

**Estimated complexity:** Small.

---

### M4-T5 — Execute Benchmark and Commit Baseline Results

**Goal:** Produce and commit the first official, reproducible benchmark
report, satisfying `PROJECT_SPEC.md` §11 M4 "Performance report
generated."

**Files expected to change:**
- `benchmarks/reports/baseline.md` (new, committed report output)
- `benchmarks/reports/baseline.json` (new, committed raw report output)
- `README.md` (link to the baseline report from a "Benchmarks" section —
  content only, structure already added in M1-T2)

**Implementation requirements:**
- Run `scripts/run_benchmark.py` against the Mock Provider (for
  reproducibility with no external dependency) using the dataset from
  M4-T1.
- Re-run twice and confirm cache-hit-rate and category-level outcomes are
  identical between runs (latency numbers may vary slightly, but
  correctness outcomes must not).

**Verification steps:**
- Two consecutive runs produce matching cache-hit rates and matching
  correctness outcomes per category.

**Acceptance criteria:**
- A committed, reproducible baseline benchmark report exists and is linked
  from the README.

**Dependencies:** M4-T4.

**Estimated complexity:** Small.

---

### M4-T6 — Milestone 4 Checkpoint: Benchmark Reproducibility Verification

**Goal:** Confirm Milestone 4's acceptance criteria are fully met.

**Files expected to change:** None (verification + tag only).

**Verification steps:**
- All `PROJECT_SPEC.md` §11 M4 acceptance criteria check off: benchmark
  framework implemented, dataset completed, automated execution available,
  performance report generated, latency measurements collected, cache
  effectiveness measured, estimated cost reduction calculated.
- Tag the commit (`git tag v2-m4-complete`).

**Acceptance criteria:**
- Benchmark suite is complete, automated, and its results are committed
  and reproducible.

**Dependencies:** M4-T5.

**Estimated complexity:** Small.

---

# Milestone 5 — Production Polish

**Objective:** Prepare the repository for public release: automated tests,
CI, finished documentation, and a consistency pass, per
`PROJECT_SPEC.md` §11 M5.

**Deliverable:** Release-ready portfolio project.

---

### M5-T1 — Add Automated Test Suite Scaffolding

**Goal:** Establish `pytest` configuration and fixtures so subsequent test
tasks can add real automated tests — currently, `tests/` contains only a
`.gitkeep` and a non-test demo script.

**Files expected to change:**
- `requirements.txt` (add `pytest`, `httpx` — needed for FastAPI
  `TestClient`/async test requests)
- `pyproject.toml` or `pytest.ini` (new: test discovery configuration)
- `tests/conftest.py` (new: shared fixtures — e.g. a fixture that forces
  `ACTIVE_PROVIDER=mock` and a fresh in-memory-only cache for test
  isolation, and a FastAPI `TestClient` fixture)

**Implementation requirements:**
- Test configuration must default to the Mock Provider and in-memory cache
  (e.g. `REDIS_ENABLED=false`) so the suite never requires real
  credentials or a running Redis instance, per `PROJECT_SPEC.md` §5 "Mock
  Provider" and needed for CI (M5-T9).

**Verification steps:**
- `pytest --collect-only` runs with no errors (even with zero tests
  collected yet).

**Acceptance criteria:**
- Test infrastructure and fixtures exist and are ready for real tests.

**Dependencies:** M4-T6.

**Estimated complexity:** Small.

---

### M5-T2 — Unit Tests: Request Normalizer

**Files expected to change:** `tests/test_normalization.py` (new)

**Goal/Background:** Verify FR-2 behavior (M2-T12) in isolation: trimming,
lowercasing, whitespace collapsing, Unicode normalization, and the
punctuation-handling flag.

**Implementation requirements:** Cover at least: whitespace-only
differences, case differences, Unicode composed-vs-decomposed equivalents,
and both states of `normalize_strip_punctuation`.

**Verification steps:** `pytest tests/test_normalization.py -v` — all
pass.

**Acceptance criteria:** All FR-2 behaviors have explicit passing test
coverage.

**Dependencies:** M5-T1.

**Estimated complexity:** Small.

---

### M5-T3 — Unit Tests: Exact Cache

**Files expected to change:** `tests/test_exact_cache.py` (new)

**Goal/Background:** Verify FR-3/M2-T8/M2-T10 behavior in isolation: hit,
miss, and expiration.

**Implementation requirements:** Use the in-memory fallback path only (no
real Redis dependency in unit tests) — verify `set`/`get` round-trip, miss
on unknown key, and TTL expiration using an injectable/mockable clock
rather than real `sleep()` calls where practical.

**Verification steps:** `pytest tests/test_exact_cache.py -v` — all pass.

**Acceptance criteria:** Exact cache hit/miss/expiration behavior is fully
covered.

**Dependencies:** M5-T1.

**Estimated complexity:** Small.

---

### M5-T4 — Unit Tests: Semantic Cache and Cosine Similarity

**Files expected to change:** `tests/test_semantic_cache.py` (new),
`tests/test_embeddings.py` (new)

**Goal/Background:** Verify FR-4/M2-T9 best-match retrieval logic and the
`cosine_similarity` math independent of the real embedding model (use
hand-constructed vectors for the similarity math tests to avoid a slow
model-load dependency in unit tests; use the real model only where
end-to-end semantic behavior specifically needs verifying).

**Implementation requirements:** Cover: best-match selection among
multiple stored entries, `0.0` default on empty store, threshold boundary
behavior (score exactly at threshold).

**Verification steps:** `pytest tests/test_semantic_cache.py tests/test_embeddings.py -v` — all pass.

**Acceptance criteria:** Semantic cache retrieval logic and similarity math
are covered independent of the real ML model where possible.

**Dependencies:** M5-T1.

**Estimated complexity:** Medium.

---

### M5-T5 — Unit Tests: Provider Router and Mock Provider

**Files expected to change:** `tests/test_providers.py` (new)

**Goal/Background:** Verify FR-5/M2-T4/M2-T5 selection logic and Mock
Provider determinism, plus M2-T6 retry behavior using a fake transient-
failure provider double (do not hit the real Gemini API in tests).

**Implementation requirements:** Cover: correct provider class selected
per `ACTIVE_PROVIDER`, unknown-provider configuration error, Mock
determinism, retry-then-succeed and retry-exhausted-then-fail paths using
an injected fake provider.

**Verification steps:** `pytest tests/test_providers.py -v` — all pass.

**Acceptance criteria:** Provider selection and retry logic are covered
without any real network dependency.

**Dependencies:** M5-T1.

**Estimated complexity:** Medium.

---

### M5-T6 — Integration Tests: `/query` Endpoint End-to-End

**Files expected to change:** `tests/test_query_endpoint.py` (new)

**Goal/Background:** Verify the full pipeline through the HTTP layer using
FastAPI's `TestClient`, with `ACTIVE_PROVIDER=mock`, covering the exact-
hit, semantic-hit, miss, and validation-error paths in one coherent
end-to-end suite — this is the test-suite equivalent of the manual M0-T3 /
M2-T15 verification, now automated.

**Implementation requirements:** Reuse `tests/conftest.py` fixtures
(M5-T1); assert on response status codes and body shape (`answer`,
`cache_hit`, `similarity_score`, `source`), not on exact Mock Provider
wording.

**Verification steps:** `pytest tests/test_query_endpoint.py -v` — all
pass.

**Acceptance criteria:** The externally observable `/query` contract is
covered by automated tests for every major code path.

**Dependencies:** M5-T1, M2-T15.

**Estimated complexity:** Medium.

---

### M5-T7 — Integration Tests: `/health` and `/metrics` Endpoints

**Files expected to change:** `tests/test_observability_endpoints.py` (new)

**Goal/Background:** Verify M3-T4/M3-T5 behavior automatically: `/metrics`
reflects request activity, `/health` reports correctly under both
Redis-available and Redis-unavailable conditions.

**Verification steps:** `pytest tests/test_observability_endpoints.py -v`
— all pass.

**Acceptance criteria:** Both observability endpoints have automated
coverage.

**Dependencies:** M5-T1, M3-T7.

**Estimated complexity:** Small.

---

### M5-T8 — Retire `tests/embedding_demo.py` as a Manual Demo Script

**Goal:** `tests/embedding_demo.py` is a `__main__`-driven demo with no
assertions — it is not a test and does not belong in `tests/` per
`ARCHITECTURE.md` §5 "tests/... Tests should verify observable behavior."

**Files expected to change:**
- `tests/embedding_demo.py` → `scripts/demo_embeddings.py` (moved)

**Implementation requirements:** Move verbatim; update its docstring/
header comment (if any) to clarify it's a manual exploration script, not
part of the automated suite. No logic changes.

**Verification steps:** `python scripts/demo_embeddings.py` still runs and
prints output identically to before the move.

**Acceptance criteria:** `tests/` contains only real automated tests;
the demo script is relocated to `scripts/`.

**Dependencies:** M5-T1.

**Estimated complexity:** Small.

---

### M5-T9 — Configure CI Pipeline

**Goal:** Implement `PROJECT_SPEC.md` §5 "CI pipeline" — currently no
`.github/` directory exists at all.

**Files expected to change:**
- `.github/workflows/ci.yml` (new)

**Implementation requirements:**
- Trigger on push and pull request.
- Steps: checkout, set up Python (matching the version used locally),
  `pip install -r requirements.txt`, run `pytest`.
- Must run entirely without secrets — relies on `ACTIVE_PROVIDER=mock` and
  `REDIS_ENABLED=false` defaults established in M5-T1's fixtures, so no
  `GEMINI_API_KEY` or live Redis is required in CI.

**Verification steps:**
- Push a branch/PR and confirm the workflow runs and passes in GitHub
  Actions.

**Acceptance criteria:**
- CI automatically runs the full test suite on every push/PR with no
  external dependencies or secrets required.

**Dependencies:** M5-T2, M5-T3, M5-T4, M5-T5, M5-T6, M5-T7.

**Estimated complexity:** Medium.

---

### M5-T10 — Finalize README

**Goal:** Complete every section left as a placeholder in M1-T2, satisfying
`PROJECT_SPEC.md` §9 "Documentation Success."

**Files expected to change:**
- `README.md`

**Implementation requirements:**
- Overview: summary drawn from `docs/PROJECT_SPEC.md` §1 vision statement.
- Architecture Summary: condensed version of `docs/ARCHITECTURE.md` §2,
  with the request-lifecycle diagram.
- Quickstart: accurate, tested `docker compose up --build` instructions
  referencing `.env.example`.
- Configuration: a full table of every environment variable (cross-checked
  against the final `.env.example`, including all settings added through
  Milestones 2–4).
- API Reference: `POST /query`, `GET /health`, `GET /metrics`, `GET /` with
  example request/response bodies.
- Benchmarks: summary of `benchmarks/reports/baseline.md` results plus the
  `scripts/run_benchmark.py` command to reproduce them.
- Development: how to run tests (`pytest`), how to run the demo script.

**Verification steps:**
- Every command documented in the README is actually executed once,
  fresh, exactly as written, to confirm accuracy (no copy-paste drift).

**Acceptance criteria:**
- A new developer can go from clone to running gateway to running
  benchmarks using only the README, with no external explanation, per
  `PROJECT_SPEC.md` §9.

**Dependencies:** M5-T9, M4-T6.

**Estimated complexity:** Medium.

---

### M5-T11 — Verify Architecture Diagrams Render Correctly

**Goal:** Satisfy `PROJECT_SPEC.md` §11 M5 "Architecture diagrams
completed."

**Background:** `docs/ARCHITECTURE.md` already contains complete ASCII
diagrams (system architecture, request lifecycle, cache flow, provider
architecture, metrics architecture). Per Engineering Principle "Simplicity
Over Novelty," no new diagramming toolchain should be introduced — this
task verifies and links the existing diagrams rather than replacing them.

**Files expected to change:**
- `README.md` (ensure the Architecture Summary section — M5-T10 — embeds
  or directly links to the relevant diagram sections in
  `docs/ARCHITECTURE.md`)

**Implementation requirements:**
- Confirm every ASCII diagram in `docs/ARCHITECTURE.md` renders correctly
  as plain text/Markdown (no broken box-drawing characters when viewed on
  GitHub).

**Verification steps:**
- View `docs/ARCHITECTURE.md` rendered on GitHub (or a local Markdown
  previewer) and visually confirm each diagram is legible.

**Acceptance criteria:**
- All architecture diagrams are verified legible and linked from the
  README.

**Dependencies:** M5-T10.

**Estimated complexity:** Small.

---

### M5-T12 — Repository Consistency Review

**Goal:** Final cross-check pass ensuring documentation, configuration,
and code have not drifted from each other across five milestones of
change.

**Files expected to change:** Any file found inconsistent during review
(expected to be minor edits only, e.g. a missed `.env.example` entry).

**Implementation requirements:**
- Confirm every setting in `app/config/settings.py` appears in
  `.env.example` and in the README configuration table (and vice versa).
- Confirm no dead imports of `app.llm` or the old flat `app.cache`/
  `app.models` modules remain anywhere (`grep -rn` sweep).
- Confirm `requirements.txt` lists every third-party import actually used
  in `app/`, `benchmarks/`, `scripts/`, and `tests/`.
- Confirm `docs/DESIGN_DECISIONS.md` reflects every notable deviation
  introduced during Milestones 2–4 (e.g. the semantic-cache Redis key
  decision from M2-T9).

**Verification steps:**
- Each cross-check above passes with zero discrepancies found (or all
  discrepancies are fixed as part of this task).

**Acceptance criteria:**
- Documentation, configuration, and code are fully consistent with each
  other.

**Dependencies:** M5-T8, M5-T10, M5-T11.

**Estimated complexity:** Small.

---

### M5-T13 — Milestone 5 / Release Checkpoint: Clean-Clone Verification

**Goal:** Final release gate — simulate a first-time reviewer's experience
exactly as described in `PROJECT_SPEC.md` §9 "Portfolio Success."

**Files expected to change:** None (verification + tag only).

**Implementation requirements:**
- From a genuinely fresh clone (or a clean checkout with no leftover
  local state): follow the finalized README top-to-bottom — Docker
  Compose launch, `/query`/`/health`/`/metrics` smoke test, `pytest` run,
  benchmark script run — with no steps skipped and no undocumented manual
  fixes required.

**Verification steps:**
- Every `PROJECT_SPEC.md` §11 M5 acceptance criterion checks off:
  automated test suite completed, CI configured, documentation finalized,
  architecture diagrams completed, examples verified, repository reviewed
  for consistency.
- Every §9 Success Criteria category (Functional, Engineering, Benchmark,
  Documentation, Portfolio) is satisfied by the completed repository.
- Tag the release (`git tag v2.0.0`).

**Acceptance criteria:**
- The repository is release-ready: a reviewer can clone, run, test, and
  benchmark the project using only the README, and the result
  demonstrates every engineering capability listed in
  `PROJECT_SPEC.md` §9 "Portfolio Success."

**Dependencies:** M5-T9, M5-T10, M5-T11, M5-T12.

**Estimated complexity:** Medium.

---

# Milestone Summary

| Milestone | Focus | Task Count | Key New Capabilities Delivered |
|---|---|---|---|
| M0 | Baseline verification | 4 | Confirmed reproducible env; no code change |
| M1 | Repository foundation | 7 | `docs/`, README skeleton, Dockerfile, Compose, `.env.example` |
| M2 | Gateway core | 15 | Provider abstraction + Mock provider, retries, exact cache, cache lifecycle, normalization, inference pipeline, thin API layer |
| M3 | Observability | 7 | Request IDs, structured logging, metrics collector, `/metrics`, `/health` |
| M4 | Benchmarking | 6 | Benchmark dataset, runner, report generator, committed baseline results |
| M5 | Production polish | 13 | Automated test suite, CI, finalized docs, consistency review |

**Total tasks: 52.** Every milestone ends with a dedicated checkpoint task
that re-verifies the milestone's `PROJECT_SPEC.md` §11 acceptance criteria
before the next milestone begins, and every completed task leaves the
repository in a deployable state via `docker compose up --build`.

---

# End of tasks.md
