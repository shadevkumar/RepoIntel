# RepoIntel product intelligence and code-learning roadmap

Status: Repository Evidence Engine v2 foundation complete
Last updated: 2026-07-18

## Purpose

This document preserves the agreed direction for improving RepoIntel's product intelligence and
for making the current codebase understandable before the next major implementation phase.

The work must proceed in this order:

1. Audit and clean the current codebase without changing product behavior.
2. Make important modules and architectural boundaries self-explanatory.
3. Verify the cleaned system end to end.
4. Walk through the complete existing system with the user, one request step and one file at a
   time.
5. Implement the new product-intelligence architecture one subsystem at a time, with approval
   between subsystems.

## Product requirements captured from the discussion

### Repository-agnostic AI intelligence

- Do not encode repository-specific branches for RepoIntel, Letraz, or any example repository.
- Do not infer architecture from folder-name or keyword rules such as treating every `api` folder
  as a backend boundary.
- Do not impose a fixed number of systems, relationships, flows, layers, or diagram nodes.
- Let the investigation agent decide which evidence to inspect and which architectural concepts
  are relevant.
- Do not substitute deterministic placeholder architecture when AI investigation fails.

Dynamic intelligence does not mean removing deterministic engineering. Source parsing, Git
operations, security boundaries, schemas, evidence validation, persistence, budgets, and diagram
layout remain deterministic. AI decides meaning; deterministic code proves and safely presents it.

### Dynamic visual learning

- Replace the generic circular architecture presentation with question-specific and
  repository-specific views.
- Generate a renderer-independent `DiagramSpec` from verified repository knowledge.
- Keep coordinates, dimensions, edge routing, and renderer identifiers out of model output.
- Use an automatic layout engine for positions and routing.
- Prefer an interactive graph renderer for the primary learning workspace.
- Treat Excalidraw as a later editable whiteboard or export adapter, not as the source of
  intelligence.
- Allow a conversation response to focus, expand, annotate, or replace the active visual view.

### Temporal product intelligence

RepoIntel must support questions such as:

- What changed in the last week?
- What was updated in the product?
- Which features or execution flows changed?
- Which systems were added, removed, or modified?
- What may be affected by a particular change?

Answers must compare real commits, source diffs, verified snapshots, pull requests, and issue
evidence where available. Commit messages may provide context but must not be treated as proof.
The UI should visualize added, changed, removed, and impacted systems, relationships, and flows.

### Compact conversation experience

- Replace the floating conversation box with a compact right-side conversation surface.
- On desktop, opening the sidebar should preserve or resize the learning canvas instead of hiding
  important content.
- On small screens, use an accessible drawer or overlay.
- Keep the collapsed state small and unobtrusive.
- Keep the full evidence-backed response visible while voice provides a concise spoken projection.
- Let users ask about the currently selected system, flow, source evidence, or time range.

### Codebase quality

- Remove confirmed dead functions, legacy paths, unused components, and obsolete abstractions.
- Remove empty directories instead of retaining speculative structure.
- Do not keep placeholder files for possible future work.
- Add module docstrings to important Python modules and concise responsibility comments to
  important TypeScript modules where the boundary is otherwise unclear.
- Document why a non-obvious invariant exists; do not add comments that merely repeat the code.
- Keep domain, application, infrastructure, intelligence, transport, and presentation concerns
  separated.
- Preserve strict typing, focused tests, and explicit provider boundaries.

Code is only dead after references, runtime wiring, tests, migrations, scripts, and configuration
have been checked. Cleanup must be evidence-based rather than based only on a filename or an IDE
reference count.

## Product-intelligence architecture

Only the systems that materially determine answer quality are included here.

```mermaid
flowchart LR
    Source["Repository, Git history, and GitHub activity"] --> Evidence["Repository evidence engine"]
    Question["Baseline objective or user question"] --> Planner["Investigation planner"]
    Planner --> Evidence
    Evidence --> Investigator["Agentic investigation graph"]
    Investigator --> Verifier["Claim and evidence verifier"]
    Verifier --> Knowledge["Temporal knowledge model"]
    Knowledge --> Composer["AI diagram composer"]
    Composer --> Layout["Deterministic layout engine"]
    Layout --> Workspace["Interactive learning workspace"]
    Knowledge --> Answer["Conversational answer composer"]
    Answer --> Workspace
    Answer --> Voice["ElevenLabs delivery"]
```

The implementation order is:

1. Repository Evidence Engine
2. Agentic Investigation Graph
3. Claim and Evidence Verifier
4. Temporal Knowledge Model
5. AI Diagram Composer
6. Interactive Visual Workspace
7. Conversation and Voice Delivery

Each subsystem must receive its own design review, implementation, tests, live verification, and
user approval before work begins on the next subsystem.

## System 1 boundary: Repository Evidence Engine

The first subsystem gives the AI safe, precise, repository-independent investigation tools. It
returns facts and source locations, not architectural conclusions.

### Inputs

- Repository identity and immutable Git reference
- Optional base reference or date range
- Investigation objective
- Configured repository and model budgets

### Generic repository tools

- Inspect repository metadata
- List directories and files
- Read an exact file range
- Search source text
- Find a symbol and its references
- Inspect dependency manifests and workspace definitions
- Inspect source relationships
- Inspect Git history
- Compare two Git references
- Inspect pull requests and issues when available
- Inspect contribution and ownership evidence

The agent chooses the tool sequence. Tools return typed observations tied to the analyzed commit.

### Evidence guarantees

- Every retained path exists at the analyzed commit.
- Every line range is valid.
- Every result has a stable identifier and provenance.
- Checked-out repository code is never executed.
- Tool calls and bounded results are observable for debugging.
- Missing or insufficient evidence is reported explicitly.
- Model context contains relevant bounded evidence rather than an unbounded repository dump.

Architectural entities, boundaries, importance, flows, impact, and uncertainty are produced by the
later investigation graph, not by keyword classifiers in the Evidence Engine.

## Cleanup and self-explanation phase

This phase happens before the guided walkthrough and before implementing the new intelligence
architecture.

### FastAPI and retired-path cleanup completed on 2026-07-18

- Removed the retired synchronous repository-analysis HTTP endpoint and its startup wiring.
- Removed the duplicate internal voice-completion route while retaining the authenticated
  ElevenLabs-compatible `/v1/chat/completions` contract.
- Consolidated lifespan-owned services into one typed `ApplicationResources` container.
- Centralized route dependencies for settings, stores, application services, and voice adapters.
- Added boundary and contract docstrings to the FastAPI composition root, routers, resources,
  dependencies, and path operations.
- Replaced repeated store construction inside routes with explicit store dependencies.
- Made status codes and the `Last-Event-ID` header contract explicit.
- Replaced deprecated synchronous `TestClient` coverage with HTTPX ASGI transport coverage.
- Added contract tests that prevent retired HTTP routes from being accidentally restored.
- Updated the asynchronous API verification script to override dependencies rather than mutating
  individual untyped `app.state` attributes.
- Proved that the legacy synchronous analysis service, deterministic source analyzer, Groq
  enrichment, GitHub REST transport, and old repository-analysis models had no live callers.
- Removed that retired backend path together with its isolated tests and obsolete configuration.
- Removed the unmounted frontend analysis contract, workspace renderers, section navigator, and
  their dead responsive CSS while preserving shared live workspace styling.

### Audit scope

1. Map every runtime entry point and dependency direction.
2. Trace imports and runtime registration for Python and TypeScript code.
3. Inspect FastAPI routes and dependency injection wiring.
4. Inspect Celery task registration and queue dispatch.
5. Inspect SQLAlchemy models, stores, Alembic migrations, and LangGraph checkpoints.
6. Inspect Next.js routes, client components, API contracts, and browser-only integrations.
7. Inspect scripts, tests, Hun configuration, Docker Compose, and environment contracts.
8. Identify duplicate implementations, obsolete paths, empty directories, and unreferenced code.
9. Classify every candidate as keep, clarify, consolidate, or remove.
10. Remove code only after its lack of runtime, migration, script, and test usage is demonstrated.

### Documentation standard

For important modules, the first screen of the file should make these points discoverable:

- What responsibility the module owns
- Which architectural layer it belongs to
- What enters and leaves the module
- Which important invariant or safety boundary it enforces
- Which adjacent module owns the next responsibility

Package and architecture documentation should explain boundaries once. Inline comments should be
reserved for non-obvious reasoning, failure behavior, security rules, or provider constraints.

### Current empty-directory candidates

The following directories were observed as empty on 2026-07-18 and must be reviewed during the
cleanup rather than retained automatically:

```text
frontend/app/components/
frontend/app/metrics/code-quality/
frontend/app/metrics/dependencies/
frontend/app/results/
frontend/components/ui/
frontend/docs/
frontend/public/
```

This list is an audit input, not permission to delete paths without checking framework and tooling
expectations.

### Cleanup completion gates

- Backend tests pass without paid provider calls.
- Ruff and strict MyPy pass.
- Alembic reports no schema drift.
- Frontend formatting, ESLint, TypeScript, and production build pass.
- Hun starts all five services successfully.
- Existing repository analysis, investigation, timeline, and voice entry points still work.
- No empty application directories or confirmed dead code remain.
- Important modules have concise boundary documentation.
- A fresh local setup can be followed from documentation without hidden steps.

## Complete guided code walkthrough

The walkthrough begins only when the user explicitly asks to start teaching. It follows one real
repository submission from beginning to end instead of explaining disconnected folders.

### Walkthrough path

1. **Local runtime startup**
   - `.hun.yml`
   - Docker Compose infrastructure
   - Next.js, FastAPI, Celery, PostgreSQL, and Redis process ownership
   - Environment loading and secret boundaries

2. **Repository submission in Next.js**
   - Repository input component
   - Dynamic repository route
   - Server and client component boundaries
   - Zod-validated API client

3. **FastAPI request lifecycle**
   - Application creation
   - Router registration
   - Pydantic request and response models
   - Dependency injection
   - Async route execution and error mapping

4. **Application service and persistence**
   - Repository normalization
   - Idempotent analysis submission
   - SQLAlchemy async sessions and transactions
   - PostgreSQL repository and job records

5. **Background-job transport**
   - Celery dispatcher
   - Redis broker
   - Identifier-only queue payloads
   - Worker claiming, retries, and terminal failure handling

6. **Safe repository workspace**
   - Git checkout acquisition
   - Commit pinning
   - Path, size, timeout, and untrusted-code safety boundaries

7. **Source indexing and evidence persistence**
   - Tree-sitter parsing
   - Files, symbols, relationships, manifests, and chunks
   - Evidence replacement and snapshot identity

8. **LangGraph baseline investigation**
   - State contract
   - Graph construction
   - Discovery, planning, tool execution, synthesis, verification, and repair nodes
   - PostgreSQL checkpoint persistence

9. **Gemini integration**
   - Provider gateway
   - Structured output contracts
   - Token and timeout budgets
   - Usage recording and provider failure behavior

10. **Verification and project-model persistence**
    - Evidence validation
    - Entity, relationship, flow, and source-range checks
    - Versioned verified model storage

11. **Progress delivery to the frontend**
    - Job polling and server-sent events
    - Refresh-safe progress
    - Runtime Zod validation

12. **Learning workspace rendering**
    - Project model composition
    - Architecture explorer
    - Relationships, execution flows, evidence, and timeline
    - Visual focus synchronization

13. **Conversational investigation**
    - Thread and message persistence
    - Investigation LangGraph
    - Durable events and reconnect behavior
    - Visual-scene actions

14. **ElevenLabs voice delivery**
    - Signed session
    - Custom LLM adapter
    - Shared investigation intelligence
    - Browser audio controls and bounded spoken projection

15. **Temporal refresh and change comparison**
    - Incremental analysis job
    - Immutable commit checkout
    - Snapshot reuse
    - Verified project-model comparison

### Teaching format for every step

For each file and important function, the walkthrough explains:

1. Why the file exists
2. Which layer owns it
3. Who calls it
4. Its inputs and outputs
5. Its main execution path
6. Which service, library, or framework feature it uses
7. What state it reads or writes
8. What can fail and how failure is represented
9. Which tests prove it
10. What would break if it were removed or changed

FastAPI concepts will be introduced when they first appear, including ASGI, Uvicorn, routers,
dependency injection, Pydantic validation, async handlers, lifespan, exception mapping, and the
boundary between HTTP request handling and Celery background execution.

## Current technology map for the walkthrough

### Frontend

- Next.js and React
- TypeScript
- Zod runtime validation
- ElevenLabs React client
- Lucide icons and local font packages
- Tailwind/PostCSS infrastructure plus the existing project stylesheet

### Backend and intelligence

- Python 3.12+
- FastAPI and Uvicorn
- Pydantic settings
- SQLAlchemy async and Psycopg 3
- Alembic
- PostgreSQL and pgvector
- Redis and Celery
- LangGraph and its PostgreSQL checkpointer
- Google Gen AI SDK for Gemini
- Tree-sitter for JavaScript and TypeScript parsing
- Python's standard AST for Python parsing
- HTTPX for external HTTP integrations

### Local operations

- Hun for process orchestration
- Docker Compose for PostgreSQL and Redis
- Git for bounded repository checkout
- ngrok only for exposing the local ElevenLabs callback during local voice testing

## Explicitly deferred

The user approved Repository Evidence Engine v2 on 2026-07-18. The following work remains deferred
until the intervening intelligence phases pass their gates:

- React Flow or ELK integration
- Conversation-sidebar redesign
- Temporal-question expansion
- New product-intelligence agent nodes

### DiagramSpec to Excalidraw boundary

Excalidraw is an output adapter, not an intelligence dependency. The diagram pipeline is:

```text
Verified temporal knowledge
→ renderer-independent DiagramSpec
→ deterministic layout and edge routing
→ primary interactive graph renderer
→ optional Excalidraw element export/editing adapter
```

Gemini may choose the concepts and verified relationships that belong in `DiagramSpec`, but it must
not emit Excalidraw element JSON, coordinates, dimensions, bindings, or renderer-specific IDs. This
keeps the same verified diagram usable in the product canvas, Excalidraw, exports, and future
renderers without making repository intelligence depend on one UI library.

### DiagramSpec and Excalidraw adapter completed on 2026-07-18

- Added a renderer-independent, evidence-backed `DiagramSpec` to the verified project model.
- Gemini groups verified entities and relationships into high-level system boundaries without
  emitting coordinates or Excalidraw element data.
- Deterministic verification rejects diagram nodes and edges whose entity or relationship
  references were not retained in the verified model.
- Added separate System architecture, Code model, and Whiteboard views inside Architecture.
- Added a lazy-loaded Excalidraw adapter that converts the selected verified `DiagramSpec` into an
  editable/exportable scene only after the user opens the Whiteboard tab.
- Added deterministic dependency-depth layout shared by the system view and Excalidraw adapter.

### Repository Evidence Engine v2 foundation completed on 2026-07-18

- Added one typed evidence executor shared by baseline and conversational investigations.
- Added stable observation identities tied to snapshot, commit, tool, and canonical arguments.
- Added bounded manifest/workspace inspection, Git history, and ref-comparison tools without
  executing checked-out code or invoking a shell.
- Persisted successful, truncated, and failed tool observations with run provenance so every AI
  investigation can be audited.
- Removed fixed architecture-output counts, citation counts, inventory item counts, and
  conversation-message counts from the intelligence flow.
- Replaced hidden item slicing with explicit character budgets that retain complete JSON records,
  disclose truncation, and never rank evidence by repository name, path keyword, or framework.
- Centralized evidence, graph, prompt, and project-model versions for cache invalidation and
  reproducibility.

The remaining evidence-engine extensions—GitHub pull requests and issues, richer ownership
signals, and language-specific relationship adapters—will be added as generic evidence providers.
They must pass the same no-keyword-inference and provenance requirements before the next
intelligence subsystem depends on them.
