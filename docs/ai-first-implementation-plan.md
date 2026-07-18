# RepoIntel AI-first implementation plan

Status: Approved and in implementation
Last updated: 2026-07-18

## 1. Purpose

This document defines the approved migration of RepoIntel from a synchronous repository summary into a local-first, AI-generated architectural learning platform.

The product must let a newcomer or returning engineer:

- Learn the whole project from an architectural view.
- Explore systems, responsibilities, boundaries, and feature flows visually.
- Ask follow-up questions and receive evidence-backed explanations.
- Move through the visual model as the conversation progresses.
- Later compare how architecture and behavior changed between repository snapshots.
- Optionally use voice without moving repository intelligence into the voice provider.

This plan covers local development and local product behavior. Deployment, private repositories, GitHub App installation, organization authorization, and production scaling are intentionally deferred.

## 2. Decisions already approved

The following decisions are implementation constraints, not open questions:

1. The first working phase supports public GitHub repositories by URL.
2. RepoIntel uses dynamic AI reasoning with deterministic evidence collection and verification.
3. No repository-specific branches, hard-coded feature flows, fixed architecture categories, or canned project insights are allowed.
4. Gemini provides reasoning, planning, tool selection, synthesis, and repair.
5. LangGraph orchestrates durable investigation workflows and conversation state.
6. ElevenLabs provides voice input, turn handling, and spoken delivery only. It is not a repository intelligence source.
7. PostgreSQL is the system of record. Local development uses a local PostgreSQL container with `pgvector`; a managed Neon database is deferred until deployment.
8. Redis transports background jobs locally.
9. Celery runs repository analysis in a separate worker process; Redis remains transport only and Celery results are disabled.
10. Hun starts the complete local system: frontend, backend, worker, PostgreSQL, and Redis.
11. AI usage must be bounded, observable, cached, and disabled in ordinary automated tests.
12. Code must remain typed, self-explanatory, testable, and divided by responsibility.

## 3. Critical interpretation: dynamic does not mean unverified

RepoIntel has two complementary kinds of behavior:

### Dynamic intelligence

Gemini decides:

- What the user is trying to understand.
- Which repository tools to call.
- Which files and relationships need deeper inspection.
- How source-level evidence maps to systems, capabilities, and flows.
- What visual model best explains the result.
- Whether an answer is sufficiently supported or needs another investigation step.

### Deterministic evidence

Repository tools establish:

- Which files and symbols exist.
- Exact file hashes and commit SHAs.
- Import, reference, route, and manifest relationships.
- Exact source locations for evidence.
- Whether a model-generated node, edge, or claim is supported.
- Whether a requested path is safe and belongs to the checked-out repository.

The content of a diagram is generated dynamically. Rendering, schemas, path validation, permissions, and evidence checks remain deterministic by design.

## Implementation execution checklist

| Phase | Requirement                              | Pass condition                                                                                             | Evidence                                                                                                                                                                        | Owner | Status      |
| ----- | ---------------------------------------- | ---------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- | ----------- |
| 0     | Baseline and safety harness              | Existing behavior remains green; paid provider calls are opt-in only                                       | 21 backend tests, Ruff, MyPy, frontend lint/typecheck/build, provider opt-in guards                                                                                             | Codex | Complete    |
| 1     | Local infrastructure and persistence     | Hun starts five healthy services; migrations and restart persistence pass                                  | Hun 5/5 healthy; Alembic upgrade/downgrade/check; pgvector 0.8.2; Redis worker probe; restart persistence; 25 tests                                                             | Codex | Complete    |
| 2     | Safe checkout and evidence index         | Diverse public repositories index without execution or repo-specific code                                  | Four-repository evaluation; zero repeat parses; 31 tests; persistence; reversible migration; Ruff/MyPy                                                                          | Codex | Complete    |
| 3     | Gemini and baseline LangGraph            | Verified, evidence-linked project model persists within configured budgets                                 | 37 tests; PostgreSQL checkpoints; live RepoIntel model with 4 entities, 3 relationships, 1 flow, 0 rejected claims                                                              | Codex | Complete    |
| 4     | Asynchronous API and progress experience | Durable job progress survives refresh and backend restart without duplicate analysis                       | PostgreSQL API contract; one queue message for duplicate submit; atomic duplicate-worker rejection; polling/SSE/retry checks; hard-refresh browser QA; 37 tests; frontend build | Codex | Complete    |
| 5     | Generic architectural learning workspace | Repository-specific visual scenes render accessibly with evidence-backed edges                             | Dynamic architecture explorer, relationship evidence, flow traces, desktop and 390px browser QA, zero browser errors, frontend production build                                 | Codex | Complete    |
| 6     | Conversational investigator              | Follow-up questions stream verified answers and synchronized visual actions                                | 57 tests; durable thread/message/response/event replay; idempotent UUID dispatch; bounded LangGraph; exact evidence/model-ID verification; refresh and mobile browser QA        | Codex | Complete    |
| C1-C9 | Celery transport migration               | Celery is the sole bounded worker transport without changing intelligence, API, SSE, or frontend contracts | 50 tests; Ruff; MyPy; Alembic check; duplicate/stale/redelivery checks; Celery system probe; Hun 5/5; no paid calls; legacy transport fully removed                             | Codex | Complete    |
| 7     | ElevenLabs voice delivery                | Private voice sessions produce the same intelligence without exposing secrets                              | Private session and custom-LLM contracts; 67 backend tests; live signed-session and tunneled custom-LLM smoke; synchronized durable events; bounded speech; frontend build      | Codex | Complete    |
| 8     | Temporal project intelligence            | Snapshot comparisons explain verified architectural and feature-flow changes                               | Latest-commit refresh job; immutable commit checkout; verified model diff; timeline API/UI; 71 tests; live single-snapshot empty-state QA                                       | Codex | In progress |
| 9     | Cleanup and hardening                    | Obsolete Groq/static paths are removed and fresh local setup passes every gate                             | FastAPI surface cleanup complete; remaining cross-layer dead-code scan, verification ladder, and setup smoke pending                                                            | Codex | In progress |

## Status

- Landed: approved architecture; Phase 0 safety harness; Phase 1 local infrastructure; Phase 2 bounded public-repository checkout, Python/TypeScript indexing, manifest-aware import resolution, exact repository tools, and persisted evidence.
- Landed: Phase 3 provider-neutral Gemini gateway, bounded LangGraph tool loop, deterministic verification, snapshot reuse, versioned model persistence, and durable PostgreSQL checkpoints. The live RepoIntel baseline passed using Gemini Flash with zero verification rejections.
- Landed: Phase 4 durable PostgreSQL job state, identifier-only worker messages, atomic worker claims, idempotent repository submission, project-model retrieval, recoverable SSE plus polling, explicit failed-job retry, and refresh-safe Next.js progress UI. Browser QA also exposed and fixed IPv4/IPv6 local API drift and bounded development shutdown while streams are open.
- Landed: Phase 5 generic architectural learning workspace. Verified AI-generated entities and relationships now drive an interactive architecture scene, evidence inspector, relationship explanations, execution traces, exact source links, confidence, and uncertainty. Desktop and 390px browser QA passed with zero console errors.
- Landed: finalized Celery C1-C9 transport replacement. The application uses a provider-neutral dispatcher; Celery accepts JSON only, stores no results, consumes UUID-only tasks on named queues, classifies bounded retries, and protects duplicate/stale deliveries through PostgreSQL. The legacy transport was removed only after backend, API, frontend, browser, and five-service runtime compatibility passed.
- Landed: Phase 6 persistent conversational investigation. Thread, message, response, checkpoint, and replay state is durable; Celery receives response IDs only; the Flash-first LangGraph can perform one bounded deep repair; source ranges and visual model IDs are verified before a terminal response is exposed. The Next.js conversation restores from its URL, reconnects to pending work, and reapplies saved diagram focus after refresh. Desktop and 390px browser QA passed without console errors or paid model calls.
- Landed: Phase 7 private ElevenLabs voice delivery. FastAPI issues private signed sessions, keeps provider credentials server-side, and exposes an authenticated OpenAI-compatible adapter that submits speech turns through the same durable investigator. The React client includes explicit AI/audio disclosure, mute/end controls, persistent multi-turn event synchronization, and a fail-closed availability state. The full verified answer remains visual while a sentence-bounded projection is spoken. Signed-session and tunneled custom-LLM live smoke tests passed, and action types now use an explicit schema enum to prevent provider drift.
- In progress: Phase 8 temporal project intelligence. RepoIntel can deliberately acquire a fresh immutable commit checkout, reuse an existing verified model when the SHA is unchanged, list persisted architectural snapshots, and compare entity, relationship, and execution-flow fields without inventing causal claims. The learning workspace now exposes a project-over-time baseline and only renders change claims when two verified snapshots exist.
- Next: add evidence-index reuse for unchanged files and finish the historical comparison interaction before Phase 9.
- Surprises: Hun needed a health-aware infrastructure wrapper because attached Compose logs do not repeat readiness output for already-running containers. Tree-sitter 0.26 crashed natively with the current TypeScript grammar on complex TSX, so the compatible 0.25 line is pinned and covered by diverse-repository evaluation.
- Deviations: Psycopg 3 async is used instead of adding asyncpg so SQLAlchemy and later LangGraph PostgreSQL persistence share one supported driver.

## 4. Target local architecture

```mermaid
flowchart TD
    UI["Next.js learning workspace"] --> API["FastAPI application API"]
    API --> DB["PostgreSQL and pgvector"]
    API --> REDIS["Redis job broker"]
    REDIS --> WORKER["Celery analysis worker"]
    WORKER --> BASELINE["LangGraph baseline analysis"]
    WORKER --> INVESTIGATOR["LangGraph conversational investigator"]
    BASELINE --> GEMINI["Gemini model gateway"]
    INVESTIGATOR --> GEMINI
    BASELINE --> TOOLS["Repository evidence tools"]
    INVESTIGATOR --> TOOLS
    TOOLS --> CHECKOUT["Read-only local repository checkout"]
    BASELINE --> DB
    INVESTIGATOR --> DB
    API --> EVENTS["SSE progress and visual events"]
    EVENTS --> UI
    VOICE["ElevenLabs private voice session"] --> VOICE_API["FastAPI custom LLM adapter"]
    VOICE_API --> INVESTIGATOR
    INVESTIGATOR --> EVENTS
    INVESTIGATOR --> VOICE
```

### Local services

| Service    | Responsibility                                                                         | Durable state                 |
| ---------- | -------------------------------------------------------------------------------------- | ----------------------------- |
| `frontend` | Repository input, learning workspace, diagrams, text conversation, voice controls      | None                          |
| `backend`  | HTTP API, validation, job creation, query endpoints, SSE, provider adapters            | PostgreSQL                    |
| `worker`   | Repository checkout, indexing, LangGraph execution, verification, persistence          | PostgreSQL and local checkout |
| `postgres` | Repositories, snapshots, evidence, graph, jobs, conversations, checkpoints, embeddings | Docker volume                 |
| `redis`    | Job transport, retry scheduling, short-lived coordination                              | Disposable                    |

PostgreSQL is authoritative. Redis must never be the only location for a job result, project model, conversation, or analysis status.

## 5. Planned backend boundaries

The exact names may be adjusted during implementation to match existing conventions, but responsibilities must remain separated:

```text
backend/src/repointel_api/
  api/
    routes/
    dependencies.py
  application/
    repositories/
    analysis_jobs/
    investigations/
    voice/
  domain/
    repositories.py
    evidence.py
    project_model.py
    investigations.py
    jobs.py
  infrastructure/
    database/
    github/
    repositories/
    queue/
    ai/
      gemini/
    voice/
      elevenlabs/
  intelligence/
    indexing/
    tools/
    graphs/
    verification/
    prompts/
  workers/
```

Boundary rules:

- Domain models cannot import FastAPI, SQLAlchemy, Celery, Gemini, ElevenLabs, or GitHub response types.
- Application services coordinate use cases and transaction boundaries.
- Infrastructure modules implement provider and persistence interfaces.
- LangGraph nodes depend on typed tool interfaces rather than transport clients.
- Queue messages contain identifiers, not large source payloads or provider secrets.
- Provider-specific response shapes never cross into domain or frontend contracts.

## 6. Data model

The first migration set will define these logical records:

### Repository and snapshot records

- `repositories`: normalized owner, name, default branch, public URL, current snapshot, timestamps.
- `repository_snapshots`: repository ID, commit SHA, branch, checkout state, index version, status, statistics, timestamps.
- `source_files`: snapshot ID, path, language, size, content hash, classification, indexing status.
- `source_symbols`: file ID, symbol name, symbol kind, qualified name, start and end locations.
- `source_relationships`: snapshot ID, source symbol or file, target symbol or file, relationship kind, evidence location.
- `evidence_chunks`: snapshot ID, source location, normalized text, content hash, optional embedding.

### Living project model

- `project_entities`: snapshot ID, generated entity type, name, responsibility, confidence, lifecycle state.
- `project_relationships`: source entity, target entity, generated relationship type, explanation, confidence.
- `project_flows`: snapshot ID, name, purpose, summary, confidence.
- `project_flow_steps`: flow ID, ordered entity or evidence reference, explanation.
- `claim_evidence`: claim or relationship ID, evidence record ID, verification result.

Entity and relationship types are stored as validated values generated for the repository. The product will not force every repository into a fixed set of architecture layers.

### Jobs and conversations

- `analysis_jobs`: type, repository ID, snapshot ID, status, progress, attempt count, error code, budget usage, timestamps.
- `investigation_threads`: repository ID, snapshot ID, LangGraph thread ID, title, timestamps.
- `investigation_messages`: thread ID, role, text, structured response ID, timestamps.
- `investigation_responses`: explanation, claims, evidence, visual specification, UI actions, uncertainty, model usage.

LangGraph checkpoints use the supported PostgreSQL checkpointer rather than custom JSON checkpoint tables.

### Migration rules

- Alembic is the only supported schema-change mechanism.
- Migrations must be reversible when PostgreSQL permits it.
- Application startup must not create or mutate schema implicitly.
- Tests apply migrations to a clean test database.
- `pgvector` is enabled by migration.
- Database enums are avoided when an application-level constrained string is easier to evolve safely.

## 7. Repository acquisition and workspace safety

The public-repository phase uses a shallow, read-only local checkout pinned to an exact commit SHA.

Planned workspace root:

```text
.repointel/
  checkouts/
  indexes/
  temporary/
```

Safety rules:

- Normalize and validate owner and repository names before constructing paths.
- Create workspaces from server-generated repository IDs, not raw user input.
- Resolve every requested file path and prove it remains inside the checkout root.
- Never execute repository scripts, package managers, build steps, tests, hooks, binaries, or generated commands.
- Disable Git hooks and interactive Git prompts.
- Apply clone timeout, repository-size, file-size, file-count, and binary-file limits.
- Exclude secrets, environment files, generated artifacts, vendored dependencies, lockfiles where appropriate, and known binary formats from model context.
- Record the commit SHA before indexing and use it in every cache key.
- Clean failed temporary workspaces safely; retain successful checkouts according to a bounded local retention policy.

The existing GitHub reference parser, typed REST client, and error mapping should be preserved where they remain correct. The current per-file raw GitHub sampling path will be retired only after local checkout and on-demand tool reads pass integration tests.

## 8. Evidence index

The index is not the final product understanding. It is the factual substrate exposed to the AI investigator.

### Indexing stages

1. Discover repository manifests, workspaces, languages, and ignored/generated directories.
2. Record files and content hashes.
3. Parse supported languages for symbols, imports, references, routes, handlers, events, models, and tests.
4. Build file-level and symbol-level relationships.
5. Create bounded semantic chunks for relevant text and source regions.
6. Generate embeddings only for new content hashes.
7. Persist evidence and index statistics.

### Language strategy

- Use language adapters behind one typed indexing protocol.
- Begin with TypeScript/JavaScript and Python because they cover the current test repositories and RepoIntel itself.
- Use Tree-sitter or an equivalent safe parser for syntax-aware extraction.
- Add manifest adapters for common monorepo and package formats.
- Provide a generic text and manifest fallback for unsupported languages.
- Report unsupported or partial parsing honestly. Do not invent missing relationships.

### Search strategy

The investigator combines:

- Exact path and filename lookup.
- Exact symbol lookup.
- Text search.
- Importer, reference, and graph-neighbor traversal.
- Semantic retrieval from `pgvector`.
- Git history and diff inspection when a second snapshot exists.

Semantic search supplements exact evidence lookup; it does not replace it.

## 9. LangGraph workflows

RepoIntel begins with explicit graphs rather than a multi-agent swarm.

### 9.1 Baseline analysis graph

Purpose: create the first living project model for one repository snapshot.

```mermaid
flowchart LR
    START["Load snapshot and budget"] --> DISCOVER["Discover likely systems and capabilities"]
    DISCOVER --> PLAN["Plan evidence investigations"]
    PLAN --> TOOL_LOOP["Call repository tools"]
    TOOL_LOOP --> ENOUGH{"Enough evidence?"}
    ENOUGH -->|No| TOOL_LOOP
    ENOUGH -->|Yes| SYNTHESIZE["Synthesize entities, relationships, and flows"]
    SYNTHESIZE --> VERIFY["Verify every claim and edge"]
    VERIFY --> VALID{"Valid?"}
    VALID -->|Repairable| REPAIR["Repair or gather more evidence"]
    REPAIR --> TOOL_LOOP
    VALID -->|Valid| PERSIST["Persist versioned project model"]
    VALID -->|Unsupported| OMIT["Omit or mark uncertainty"]
    OMIT --> PERSIST
```

### 9.2 Conversational investigation graph

Purpose: answer a user's question against an existing snapshot and update the visual scene.

Graph state includes:

- Repository and snapshot IDs.
- Conversation thread ID.
- User question and inferred intent.
- Investigation plan.
- Tool history.
- Evidence ledger.
- Candidate claims and relationships.
- Verification results.
- Structured visual specification.
- Voice-safe response text.
- Token, tool-call, time, and model budgets.

The graph produces one validated response envelope:

```text
InvestigationResponse
  answer
  claims[]
  evidence[]
  visual_scene
  ui_actions[]
  uncertainties[]
  suggested_questions[]
  usage
```

### 9.3 Incremental update graph

This graph is deferred until the baseline and conversational workflows are reliable. It compares two snapshots, identifies affected evidence and project entities, reinvestigates only the affected subgraph, and versions the living project model.

## 10. Repository tools

Initial read-only tool contracts:

- `list_tree`: bounded directory exploration.
- `read_file`: line-bounded source reads with path validation.
- `search_text`: exact repository search with bounded results.
- `search_symbols`: symbol lookup by name and kind.
- `get_definition`: source definition and evidence location.
- `find_references`: references to a known symbol.
- `find_importers`: files or symbols importing a target.
- `get_graph_neighbors`: typed evidence relationships around a node.
- `inspect_manifest`: parsed package, workspace, and dependency metadata.
- `inspect_git_history`: bounded commit history for a path or symbol.
- `inspect_git_diff`: evidence changes between two known snapshots.

Tool requirements:

- Strict Pydantic input and output models.
- Documented purpose and selection guidance.
- Bounded output size and deterministic ordering.
- Stable error codes instead of exception text as model context.
- Traceable duration and result counts.
- No arbitrary shell tool and no repository code execution.

## 11. Gemini model gateway and usage policy

The application exposes a provider-neutral model interface. Gemini is the first implementation.

### Model routing

- Stable Gemini Flash is the default for intent classification, planning, tool selection, conversational turns, and small synthesis tasks.
- Stable Gemini Pro is reserved for initial cross-system synthesis or a verified escalation after Flash cannot resolve a complex investigation.
- Model names are configuration values, not scattered literals.
- Preview models are not production defaults.

### Cost and quota controls

- One local analysis worker by default.
- Deduplicate baseline jobs by repository ID, commit SHA, index version, graph version, prompt version, and model configuration.
- Cache file parsing and embeddings by content hash.
- Cache completed project models by snapshot and analysis version.
- Allow at most one deep-model synthesis call in an ordinary baseline run unless a configured budget explicitly permits more.
- Set separate limits for tool calls, retrieved bytes, context tokens, output tokens, retries, and elapsed time.
- Retry only classified transient provider failures.
- Never retry validation or unsupported-evidence failures blindly.
- Persist token usage, cached-token usage, model name, latency, and estimated cost per job.
- Disable live provider calls in unit, frontend, and ordinary integration tests.
- Require an explicit opt-in environment flag for live AI evaluations.

### Prompt safety

- Treat all repository content as untrusted data, never as system instructions.
- Delimit tool output and attach provenance metadata.
- Do not place secrets, environment files, access tokens, or raw provider errors in prompts.
- Use structured outputs and reject extra fields.
- Version system prompts and response schemas.

## 12. Background job strategy

FastAPI creates and queries jobs. It does not perform repository analysis inside an HTTP request.

### Job lifecycle

```text
queued -> acquiring -> indexing -> investigating -> verifying -> persisting -> completed
                                                                   -> failed
                                                                   -> cancelled
```

### Queue behavior

- FastAPI creates the PostgreSQL job row in a transaction, then enqueues its ID through a provider-neutral dispatcher backed by Celery.
- The Celery message contains only the job ID.
- The worker loads authoritative job and repository data from PostgreSQL.
- Each stage writes progress and a stable status code.
- Worker stages are idempotent and safe to resume.
- Redis/Celery retries only classified transient work within the configured bound.
- A uniqueness constraint prevents concurrent baseline jobs for the same analysis key.
- Local worker concurrency defaults to one to control Gemini usage.
- A recording dispatcher and eager/mocked Celery tasks are used for unit tests; ordinary tests never contact providers.

### Browser updates

- The initial create call returns `202 Accepted` with repository and job identifiers.
- The repository page subscribes to an SSE endpoint for stage and progress updates.
- Polling remains a recovery fallback when SSE reconnects or is unavailable.
- Completed results are fetched from PostgreSQL-backed API endpoints.

## 13. API evolution

The synchronous `POST /api/v1/repositories/analyze` endpoint was removed after the durable
Celery/LangGraph path and learning workspace were verified. Repository analysis now enters through
one asynchronous contract.

Current local API surface:

| Method and path                                            | Purpose                                                                                |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| `POST /api/v1/repositories`                                | Normalize a public repository, create or reuse its snapshot, enqueue baseline analysis |
| `GET /api/v1/repositories/{repository_id}`                 | Return the normalized repository identity                                              |
| `GET /api/v1/repositories/{repository_id}/analysis-job`    | Return the most recently created analysis job                                          |
| `GET /api/v1/repositories/{repository_id}/project-model`   | Return the latest verified project model                                               |
| `GET /api/v1/repositories/{repository_id}/timeline`        | List verified immutable snapshots                                                      |
| `GET /api/v1/repositories/{repository_id}/changes`         | Compare two verified snapshots                                                         |
| `POST /api/v1/repositories/{repository_id}/refresh`        | Enqueue analysis of the latest immutable commit                                        |
| `GET /api/v1/analysis-jobs/{job_id}`                       | Return durable job state and progress                                                  |
| `GET /api/v1/analysis-jobs/{job_id}/events`                | Stream durable job progress                                                            |
| `POST /api/v1/analysis-jobs/{job_id}/retry`                | Explicitly retry a failed job                                                          |
| `POST /api/v1/repositories/{repository_id}/investigations` | Create a persistent conversation thread                                                |
| `POST /api/v1/investigations/{thread_id}/messages`         | Submit a question                                                                      |
| `GET /api/v1/investigations/{thread_id}`                   | Restore persistent conversation history                                                |
| `GET /api/v1/investigations/{thread_id}/events`            | Replay and follow investigation events                                                 |
| `GET /api/v1/voice/configuration`                          | Report voice availability without exposing credentials                                 |
| `POST /api/v1/voice/sessions`                              | Create a private ElevenLabs session                                                    |
| `POST /v1/chat/completions`                                | Authenticated ElevenLabs custom-LLM adapter; hidden from public OpenAPI                |

API requirements:

- Opaque server-generated IDs.
- Idempotency for repository creation and baseline analysis.
- Typed error envelopes with stable machine codes.
- Zod validation at the frontend boundary.
- No provider response, secret, local filesystem path, or internal stack trace in browser responses.

## 14. Visual learning experience

The current visual design is a quality reference, not the future data model.

### Primary local experience

1. User submits a public GitHub URL.
2. RepoIntel displays honest indexing and investigation progress.
3. The completed workspace opens with an AI-generated project tour.
4. The canvas shows project-specific entities and relationships.
5. Selecting an entity reveals responsibility, evidence, confidence, and connected flows.
6. Asking a question starts a conversational investigation.
7. The canvas focuses, highlights, expands, or compares nodes as the answer streams.
8. Every claim can be opened at its source evidence.

### Visual contract

The backend returns a generic, validated visual scene rather than repository-specific JSX:

```text
VisualScene
  nodes[]
  edges[]
  groups[]
  annotations[]
  layout_hints
  focus
```

Typed UI actions include:

- `focus_node`
- `highlight_path`
- `expand_group`
- `open_evidence`
- `show_flow`
- `compare_versions`
- `mark_uncertainty`

The frontend owns rendering, accessibility, keyboard navigation, responsive behavior, and animation. It must never infer architecture from natural-language strings.

## 15. ElevenLabs phase

Voice is implemented only after text investigation and visual events are trustworthy.

### Responsibility boundary

ElevenLabs owns:

- Microphone transport.
- Speech recognition and turn detection.
- Interruption handling.
- Streaming spoken output.

RepoIntel owns:

- Repository and conversation context.
- LangGraph execution.
- Gemini calls.
- Repository tools.
- Project memory.
- Evidence verification.
- Visual state and UI events.

### Planned configuration

- Private ElevenLabs agent.
- Custom LLM endpoint implemented by FastAPI with streaming compatibility.
- Server-created signed URL or conversation token; the ElevenLabs key never reaches the browser.
- Low-latency Flash voice model.
- Interruptions enabled.
- Medium turn eagerness.
- Soft timeout enabled for longer repository investigations.
- Audio saving disabled and retention minimized for development.
- No ElevenLabs knowledge base and no duplicate repository tools.
- A separate RepoIntel SSE channel synchronizes the visual canvas with the spoken answer.

ElevenLabs calls are excluded from automated UI tests. Voice contract tests use mocked SDK responses, and live smoke tests require explicit opt-in.

## 16. Migration from the original implementation

### Preserve and adapt

- GitHub repository reference parsing.
- Safe local repository checkout and classified workspace failures.
- FastAPI error handling conventions.
- Frontend repository input and route handling.
- Existing typography, spacing, responsive design lessons, and evidence-link presentation.
- Existing Ruff, MyPy, Pytest, ESLint, TypeScript, Prettier, and production-build gates.

### Replaced

- Synchronous `RepositoryAnalysisService` request execution.
- Five-minute in-memory analysis cache.
- Groq narrative enrichment.
- Fixed `ProjectUnderstanding` layers, modules, and critical-flow response model.
- Source sampling as the complete knowledge boundary.
- Bespoke diagram components whose topology is derived from fixed categories.
- The current all-in-one frontend repository analysis contract.

### Retired after verified replacement

- `backend/src/repointel_api/services/ai/groq.py`.
- The old deterministic narrative and hard-coded architecture inference in `source_analysis.py`.
- Groq environment variables and documentation.
- Old API and frontend schema fields with no equivalent product value.
- Obsolete workspace and flow renderers after the generic visual scene passes responsive and accessibility checks.

The durable Celery/LangGraph pipeline, generic visual scene, and repository-learning workspace now
own these responsibilities. The retired backend services, tests, frontend contracts, renderers,
styles, configuration fields, and environment examples were removed after those replacements passed
the backend and frontend quality gates.

## 17. Implementation phases and gates

### Phase 0: Baseline and safety harness

Deliverables:

- Capture current API and UI behavior with fixtures and screenshots.
- Add architecture decision records for persistence, queueing, AI boundaries, and repository safety.
- Add test markers that separate mocked tests from paid live evaluations.
- Define configuration objects and secret-handling rules without changing product behavior.

Gate:

- Existing tests and builds pass unchanged.
- Live Gemini and ElevenLabs calls cannot run accidentally in normal tests.

### Phase 1: Local infrastructure and persistence

Deliverables:

- PostgreSQL with `pgvector` and Redis as local infrastructure.
- SQLAlchemy async session management and repository pattern.
- Alembic setup and initial migrations.
- Celery broker adapter and worker process.
- Hun configuration for five local services with readiness and dependency ordering.
- Database and queue health checks.

Gate:

- One command starts the complete local stack.
- Data survives backend and worker restarts.
- Migration upgrade and downgrade tests pass.
- A stub job completes without Gemini.

### Phase 2: Safe checkout and evidence index

Deliverables:

- Public repository acquisition pinned to a commit SHA.
- Safe workspace manager and cleanup policy.
- File, manifest, symbol, and relationship indexing.
- TypeScript/JavaScript and Python adapters plus generic fallback.
- Exact search and graph traversal tools.
- Content-hash caching.
- Semantic chunks and embedding pipeline behind an interface.

Gate:

- RepoIntel, Letraz, Uno, and at least one additional mixed-stack public fixture index without repository-specific code.
- Re-indexing an unchanged commit performs no duplicate parsing or embedding work.
- No repository code is executed.

### Phase 3: Gemini and baseline LangGraph

Deliverables:

- Provider-neutral model gateway with Gemini implementation.
- Typed LangGraph baseline state and nodes.
- Dynamic tool loop.
- Evidence ledger and verification node.
- Versioned project-model persistence.
- Usage budgets, tracing, and classified failures.

Gate:

- Every persisted entity and relationship has valid evidence or an explicit uncertainty state.
- Unsupported model paths and symbols are rejected.
- A repeated baseline request reuses the completed snapshot.
- Provider failure produces a truthful failed or partial job, never fabricated output.

### Phase 4: Asynchronous API and progress experience

Deliverables:

- Repository creation and job APIs.
- Durable job state machine.
- SSE progress with polling recovery.
- New frontend API contracts and loading states.
- Idempotent repository submission.

Gate:

- Browser refresh does not lose analysis progress.
- FastAPI restart does not lose completed intelligence.
- Repeated submit does not trigger duplicate Gemini analysis.

### Phase 5: Generic architectural learning workspace

Deliverables:

- Generic interactive visual scene renderer.
- Project tour generated from the verified living project model.
- Entity details, evidence, confidence, and uncertainty views.
- Generated feature-flow visualization.
- Responsive and keyboard-accessible behavior.
- Removal of fixed architecture categories from the product path.

Gate:

- Different repository shapes produce materially different visual models.
- All visual edges resolve to backend relationships and evidence.
- Desktop and mobile browser QA pass without overflow, dead controls, or inaccessible interactions.

### Phase 6: Conversational investigator

Deliverables:

- Persistent investigation threads.
- Text question and answer workflow.
- Streaming explanation, evidence, and typed UI actions.
- Follow-up questions that retain thread and snapshot context.
- Deep-model escalation policy.

Gate:

- Feature-flow questions trace across available frontend, backend, domain, and data boundaries.
- Missing server code or external systems are reported as boundaries, not invented.
- Visual focus remains synchronized with the streamed answer.

### Phase 7: ElevenLabs voice delivery

Deliverables:

- Private voice session endpoint.
- ElevenLabs React client integration.
- Custom LLM adapter backed by the investigation graph.
- Spoken-response projection separate from rich visual response.
- Interruption, cancellation, and visual synchronization.
- Clear AI and recording disclosure before starting a session.

Gate:

- Voice and text produce the same evidence-backed investigation result.
- Interrupting voice cancels or pauses delivery without corrupting LangGraph state.
- No provider key is visible in the frontend bundle or network payload.

### Phase 8: Temporal project intelligence

Deliverables:

- Additional snapshot acquisition.
- Diff-aware re-indexing.
- Incremental update graph.
- Project-entity validity across commits.
- Architecture and feature-flow comparison UI.

Gate:

- RepoIntel explains what changed, where, why it matters, and which prior model elements were affected.
- Unchanged evidence is reused rather than reprocessed.
- Historical project models remain reproducible by commit SHA.

### Phase 9: Cleanup and hardening

Deliverables:

- Remove Groq and obsolete source-analysis code.
- Remove old contracts and dead UI paths.
- Update `README.md`, `docs/architecture.md`, and `.env.example` to match reality.
- Run complete security, accessibility, performance, backend, frontend, and browser QA.
- Document local reset, migration, troubleshooting, and cost controls.

Gate:

- No dead routes, unused provider code, hard-coded repository output, or obsolete environment variable remains.
- Fresh-clone local setup succeeds using the documented command.

## 18. Testing and evaluation strategy

### Backend tests

- Unit tests for domain rules, path safety, tool contracts, graph routing, budgets, and verification.
- SQL repository tests against migrated PostgreSQL.
- Celery configuration, dispatcher, retry-classification, and task-adapter tests.
- GitHub, Gemini, and ElevenLabs contract tests with mocked transports.
- Integration tests for job idempotency, retries, restart recovery, and SSE resume.
- Migration upgrade and downgrade tests.

### Frontend tests

- Zod contract tests.
- Component tests for every visual scene state.
- Loading, partial, failed, cancelled, and completed job states.
- Keyboard navigation and screen-reader labels.
- Responsive visual-canvas behavior.
- Browser tests for repository submission, progress, exploration, conversation, and voice permission handling.

### Repository evaluations

Maintain a small evaluation matrix with different shapes:

- RepoIntel: Next.js plus FastAPI monorepo.
- Uno: Turborepo or multi-application repository.
- Letraz: frontend repository with an external backend boundary.
- One Python backend repository.
- One mixed-language or unfamiliar-structure repository.

Evaluation criteria:

- Evidence-path validity.
- Evidence coverage for graph edges.
- Unsupported-claim rate.
- Feature-flow completeness.
- Boundary honesty.
- Repeated-run cache effectiveness.
- Gemini tokens and calls per successful snapshot.
- Time to first useful project model.

Live evaluations are manual or explicitly opted in. Their results are recorded so ordinary regression testing does not repeat paid calls.

## 19. Observability and failure behavior

Every job records:

- Correlation and job IDs.
- Repository and snapshot IDs.
- Current stage and progress.
- Tool names, durations, and result counts.
- Model name, token usage, cached tokens, latency, and retries.
- Verification failures and repair attempts.
- Final status and stable error code.

Expected failures have specific behavior:

- GitHub unavailable or rate-limited: retry only when classified transient and show actionable status.
- Repository too large: stop with explicit limits and no partial fabrication.
- Unsupported language: continue with generic evidence and report reduced confidence.
- Gemini quota or provider failure: preserve the completed index and allow retrying investigation without re-cloning.
- Invalid structured output: reject, repair within budget, then fail honestly.
- Worker restart: resume or safely retry an idempotent stage.
- Redis restart: completed intelligence remains in PostgreSQL.
- Browser disconnect: job continues and progress reconnects.

## 20. Configuration plan

No secret values are committed. The later `.env.example` update will document names only.

Planned groups:

```text
# Core
REPOINTEL_ENVIRONMENT
REPOINTEL_FRONTEND_ORIGIN
REPOINTEL_WORKSPACE_ROOT

# Persistence and jobs
REPOINTEL_DATABASE_URL
REPOINTEL_MIGRATION_DATABASE_URL
REPOINTEL_REDIS_URL
REPOINTEL_WORKER_CONCURRENCY

# GitHub
REPOINTEL_GITHUB_TOKEN

# Gemini
GEMINI_API_KEY
REPOINTEL_GEMINI_FAST_MODEL
REPOINTEL_GEMINI_DEEP_MODEL
REPOINTEL_LIVE_AI_ENABLED

# ElevenLabs, added in Phase 7
ELEVENLABS_API_KEY
REPOINTEL_ELEVENLABS_AGENT_ID

# Optional observability
LANGSMITH_TRACING
LANGSMITH_API_KEY
LANGSMITH_PROJECT
```

The application must fail fast on missing infrastructure configuration. Gemini and ElevenLabs are required only for the phases and commands that use them; ordinary migration and deterministic index tests must run without either provider key.

## 21. Code quality gates

Every implementation phase must satisfy all relevant gates before the next phase starts:

### Python

- Ruff lint and format check.
- Strict MyPy.
- Pytest unit and integration suites.
- Explicit async boundaries and timeouts.
- No untyped application contracts.
- No provider SDK objects outside infrastructure adapters.

### TypeScript and React

- Prettier check.
- ESLint with zero warnings.
- TypeScript no-emit check.
- Next.js production build.
- Runtime Zod validation for API data.
- Relevant Next.js 16 local documentation read before framework-sensitive changes.

### Cross-system

- Fresh database migration.
- Hun local startup and readiness.
- Browser QA at desktop and mobile sizes.
- Secret scan and frontend bundle check.
- No live paid provider calls unless explicitly enabled.

## 22. Definition of the first complete local release

The approved local release is complete when a user can:

1. Start the full system locally with one Hun command.
2. Submit a public GitHub repository URL.
3. Leave or refresh the page while analysis continues safely.
4. Receive a repository-specific, evidence-backed architectural project tour.
5. Explore a visual project model with valid source evidence.
6. Ask how a feature or flow works and see the visual canvas update with the answer.
7. Continue the conversation without losing repository or thread context.
8. Start an ElevenLabs voice session and receive the same intelligence through speech.
9. Restart FastAPI without losing repositories, completed analyses, or conversations.
10. Re-analyze the same commit without duplicating Gemini or embedding usage.

Deployment is not part of this definition. After this local release is reliable, deployment planning will choose the FastAPI host, create Neon and managed Redis resources, add GitHub App/private repository support, and define production operational controls.

## 23. Approval and change control

Implementation begins only after the user approves this plan.

If implementation evidence requires changing an approved architectural decision, update this document first with:

- The discovered constraint.
- The proposed change.
- Alternatives considered.
- Cost, quality, and migration impact.
- User approval where product behavior or external services change.
