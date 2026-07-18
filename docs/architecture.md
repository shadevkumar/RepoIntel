# RepoIntel architecture

RepoIntel is a local-first repository learning system. It acquires an untrusted GitHub
repository, builds a bounded source index, asks Gemini to construct a project-level model through
LangGraph, verifies every retained claim against source evidence, and exposes the result through a
visual workspace, persistent conversation, voice delivery, and snapshot comparisons.

The architecture separates intelligence from transport. Gemini and LangGraph reason about source.
FastAPI, PostgreSQL, Redis, Celery, Next.js, and ElevenLabs move, persist, and present verified
results without becoming sources of repository truth.

## Runtime topology

```mermaid
flowchart LR
    Browser["Next.js learning workspace"] --> API["FastAPI API"]
    API --> Postgres["PostgreSQL + pgvector"]
    API --> Redis["Redis broker"]
    Redis --> Worker["Celery analysis worker"]
    Worker --> Checkout["Read-only repository workspace"]
    Worker --> Graph["LangGraph analysis graphs"]
    Graph --> Gemini["Gemini structured model gateway"]
    Graph --> Tools["Bounded repository evidence tools"]
    Tools --> Checkout
    Graph --> Postgres
    API --> SSE["Durable SSE event replay"]
    SSE --> Browser
    Browser --> ElevenLabs["ElevenLabs private voice session"]
    ElevenLabs --> VoiceAPI["Authenticated OpenAI-compatible voice adapter"]
    VoiceAPI --> API
```

Hun owns the five local development services. PostgreSQL and Redis run through Docker Compose;
FastAPI, Celery, and Next.js run as local processes for fast reloads and readable logs.

## Baseline repository analysis

1. Next.js normalizes a public GitHub URL and submits it to `POST /api/v1/repositories`.
2. FastAPI persists an idempotent analysis job and sends only its UUID to the `analysis` queue.
3. Celery atomically claims the job so duplicate or stale deliveries cannot run concurrently.
4. The workspace manager clones the repository without executing its code. File count, byte count,
   checkout time, source-file size, and path boundaries are enforced.
5. The indexer maps supported source files, symbols, manifests, static imports, and evidence chunks.
6. A checkpointed LangGraph uses repository tools to discover the project, plan evidence reads,
   inspect exact source ranges, synthesize a compact architecture, and verify it.
7. Unsupported entities, relationships, flows, or evidence ranges are removed or recorded as
   uncertainty before a `VerifiedProjectModel` is persisted.
8. PostgreSQL job state and SSE events let the UI survive refreshes, API restarts, and worker
   retries without fabricating progress.

The project model is deliberately architectural rather than a file inventory. Its contract is
bounded to 16 entities, 32 relationships, and 8 high-value flows. The synthesis prompt targets an
even smaller 12/24/6 overview and reserves enough output space for valid structured JSON.

## Conversational investigation

Repository questions do not call a generic chat endpoint. Each question is stored in an
investigation thread tied to a specific repository snapshot. Celery receives the response UUID,
and a second LangGraph gathers evidence, synthesizes an answer, verifies claim and visual IDs, and
persists the terminal response.

The frontend subscribes to durable investigation events:

- `response.status` communicates queued, investigating, and verifying stages.
- `response.completed` carries the verified answer, evidence ledger, visual scene, and UI actions.
- `response.failed` carries a stable public failure contract.

The URL retains the thread ID. Reloading the page restores conversation history and reapplies the
latest verified diagram focus.

## Voice delivery

ElevenLabs handles microphone transport, transcription, interruption, and speech only. It does not
analyze repository source.

1. FastAPI creates a short-lived signed ElevenLabs session and opaque repository context token.
2. ElevenLabs sends transcribed turns to `/v1/chat/completions` through the temporary HTTPS tunnel.
3. The adapter authenticates the provider bearer token and submits the turn to the same durable
   investigation service used by text.
4. The browser listens to investigation SSE directly, so the rich answer and diagram appear as
   soon as verification completes rather than after speech finishes.
5. ElevenLabs receives a concise, sentence-bounded projection. The complete evidence-backed answer
   remains visible in RepoIntel.

The Gemini key, ElevenLabs API key, voice bearer token, and GitHub token stay in `backend/.env` and
never enter the frontend bundle. The ngrok URL is transport configuration for local ElevenLabs
testing, not a permanent deployment dependency.

## Temporal project intelligence

`POST /api/v1/repositories/{repository_id}/refresh` creates an incremental-update job. A fresh clone
is stored under an immutable commit-specific path. If that commit SHA already has a compatible
verified model, the model is reused without another Gemini analysis.

The timeline API lists persisted verified snapshots. The comparison API deterministically compares
entity, relationship, and flow identities and fields between two verified models. It reports only
observed additions, removals, and modifications; it does not infer an unsupported business cause
from commit messages.

## Persistence boundaries

PostgreSQL is the system of record for:

- repositories, immutable snapshots, and analysis jobs;
- source files, symbols, relationships, and evidence chunks;
- versioned verified project models and provider usage;
- investigation threads, messages, responses, and replayable events;
- official LangGraph checkpoints and writes.

Redis is a disposable Celery broker. Queue payloads contain identifiers only, Celery result storage
is disabled, and correctness comes from PostgreSQL claims and terminal state.

## Code boundaries

- `frontend/app/` owns routing, loading, error, and page composition.
- `frontend/components/` owns the learning workspace, diagrams, timeline, conversation, and voice UI.
- `frontend/lib/api/` owns runtime-validated browser/API contracts.
- `backend/src/repointel_api/api/` owns HTTP routes and dependency injection.
- `backend/src/repointel_api/application/` owns use cases and transport-neutral service boundaries.
- `backend/src/repointel_api/domain/` owns typed contracts and errors.
- `backend/src/repointel_api/intelligence/` owns indexing, tools, graphs, prompts, and verification.
- `backend/src/repointel_api/infrastructure/` owns Gemini, PostgreSQL, Celery, and repository checkout adapters.
- `backend/src/repointel_api/workers/` bridges identifier-only Celery deliveries into async use cases.

## Trust and failure model

- Checked-out repositories are data. RepoIntel never installs dependencies, runs hooks, imports
  repository modules, or executes project scripts.
- Source paths are resolved beneath a controlled workspace root.
- Model output is untrusted until Pydantic validation and source/model-ID verification pass.
- Provider failures produce explicit failed jobs or investigation responses; deterministic placeholder
  architecture is never substituted for failed AI work.
- Paid provider calls are opt-in through `REPOINTEL_LIVE_AI_ENABLED` and snapshot-compatible results
  are reused.
- Voice is fail-closed when any required server-side setting is absent.

## Current scope

Included locally:

- public GitHub repository analysis;
- Python, JavaScript, and TypeScript source indexing;
- verified architecture and execution-flow visualization;
- persistent evidence-backed investigation;
- private ElevenLabs conversational delivery;
- explicit latest-commit refresh and verified snapshot comparison.

Still pending:

- GitHub App OAuth and private repositories;
- webhook-driven or scheduled snapshot ingestion;
- manager digests and scheduled outbound calls;
- deployment infrastructure and permanent public voice callback hosting;
- Phase 9 cleanup, security, accessibility, performance, and fresh-install hardening.
