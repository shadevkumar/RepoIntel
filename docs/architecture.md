# RepoIntel architecture

RepoIntel is a local-first monorepo that turns repository source into an evidence-backed engineering map. The first product slice is deliberately focused on project understanding: architecture layers, functional areas, import relationships, critical flows, and a guided reading order.

## Request flow

1. The Next.js form accepts a GitHub URL or `owner/repository` slug.
2. The dynamic repository page sends the normalized reference to `POST /api/v1/repositories/analyze`.
3. FastAPI fetches typed repository metadata, language usage, and the recursive Git tree.
4. The source sampler selects at most 96 high-signal text files. It preserves breadth across routes, components, domains, integrations, and project manifests while excluding secrets, generated output, tests, assets, lockfiles, binaries, oversized files, and build directories.
5. Source files are read concurrently through GitHub's raw content host with per-file and total-byte limits.
6. The deterministic analyzer groups source into responsibility-based modules, resolves sampled static imports, constructs architectural layers, infers bounded cross-module flows, detects the stack, and builds an onboarding tour.
7. When `GROQ_API_KEY` is configured, Groq receives a compact source graph plus a small set of high-signal excerpts through the stable Chat Completions API with strict JSON-schema output.
8. AI output is merged only when its module identifiers and cited evidence paths exist in the deterministic graph. Provider errors, invalid output, unsupported claims, and rate limits fall back to the source graph without failing the request.
9. The frontend validates the complete API response with Zod before rendering the project-understanding workspace.

## Boundaries

- `frontend/app/` owns routing, loading, not-found, and error states.
- `frontend/components/` owns reusable product presentation and repository input.
- `frontend/lib/api/` is the runtime-validated browser/API contract.
- `backend/api/` owns HTTP routing and dependency construction.
- `backend/services/github/` isolates GitHub transport and failure mapping.
- `backend/services/source_analysis.py` owns bounded source selection and deterministic graph analysis.
- `backend/services/ai/` owns optional provider-specific narrative enrichment.
- `backend/services/repository_analysis.py` orchestrates ingestion, analysis, enrichment, and caching.
- `backend/domain/` contains product models and errors independent of FastAPI, GitHub, and Groq response shapes.

## Trust and failure model

- GitHub and Groq credentials stay in FastAPI and are never included in the frontend bundle or API response.
- Actual `.env` files are excluded from source ingestion; `.env.example` may be sampled as documentation.
- Static source analysis is the factual base. AI can improve language, but it cannot introduce unknown module IDs or evidence paths.
- A repository remains usable when Groq is absent, slow, rate-limited, or returns invalid structured output.
- Source ingestion is bounded to 96 files, 160 KB per file, and 4 MB total to control latency, memory, and model context.
- Analyses use a five-minute bounded in-memory cache so refreshes do not repeatedly consume upstream quotas.
- The returned Git tree is capped at 1,000 display nodes while preserving total file and directory counts.

## First-version scope

Included:

- Public GitHub repository analysis.
- Bounded source ingestion and static import relationships.
- Architecture layers and functional responsibility maps.
- Evidence-linked critical flows and onboarding reading order.
- Optional Groq structured synthesis with deterministic fallback.
- Responsive landing and project-understanding experiences.

Not yet included:

- GitHub App OAuth and reliable private-repository source ingestion.
- Language-server or AST-level symbol resolution across every supported language.
- Persistent project history or background webhook ingestion.
- Change/handoff intelligence built by comparing repository snapshots.
- Manager digests, scheduled calls, or conversational voice.

The current graph is the foundation for those later workflows: change intelligence should compare two evidence-backed project maps rather than summarize raw commit messages.
