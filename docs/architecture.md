# RepoIntel architecture

RepoIntel is a local-first monorepo that turns live GitHub repository data into an evidence-backed engineering briefing. The first version deliberately supports public repositories and deterministic analysis; authentication, persistent history, and AI-generated narratives remain later phases.

## Request flow

1. The Next.js repository form accepts a GitHub URL or `owner/repository` slug.
2. The dynamic repository page sends the normalized reference to `POST /api/v1/repositories/analyze`.
3. FastAPI validates the request and calls GitHub through one typed HTTP client.
4. Independent GitHub requests for commits, pull requests, issues, contributors, languages, and the recursive tree run concurrently.
5. The analysis service maps external DTOs into RepoIntel's domain models, constructs the file hierarchy, and derives a catch-up briefing whose claims link to GitHub evidence.
6. The frontend validates the entire API response with Zod before rendering the four workspace views.

## Boundaries

- `frontend/app/` owns routing, loading, not-found, and error states.
- `frontend/components/` owns reusable product UI and client interactions.
- `frontend/lib/api/` is the runtime-validated API boundary.
- `backend/api/` owns HTTP routing and dependency construction.
- `backend/services/github/` isolates GitHub transport types and failure mapping.
- `backend/services/repository_analysis.py` contains application orchestration and deterministic analysis.
- `backend/domain/` contains product-facing models and errors, independent of FastAPI and GitHub response shapes.

## Design decisions

- GitHub credentials stay in the backend. Only the backend reads `REPOINTEL_GITHUB_TOKEN`.
- Public analysis works without credentials, but GitHub's unauthenticated rate limit is lower.
- The frontend never trusts an unvalidated JSON payload; Zod mirrors the FastAPI response contract.
- Repository snapshots use a five-minute, bounded in-memory cache. The data remains live while repeated page visits avoid exhausting GitHub's API quota.
- Large trees are capped at 1,000 returned nodes while preserving total file and directory counts and an explicit `truncated` signal.
- Summaries are currently deterministic and evidence-based. An LLM should later enrich this layer through a separate provider interface, without replacing the source links or factual snapshot.

## First-version scope

Included:

- Public GitHub repository analysis.
- Current structure, language mix, commits, pull requests, issues, and contributors.
- Engineer catch-up, architecture, changes, and evidence views.
- Responsive landing and workspace experiences.

Not yet included:

- GitHub App OAuth and private repositories.
- Persistent project history or background webhook ingestion.
- Symbol/import graph extraction from repository contents.
- Manager digests, scheduled calls, or conversational voice.
- AI-generated narrative synthesis.

Those items fit naturally after the ingestion and evidence contracts are stable.
