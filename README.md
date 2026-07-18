# RepoIntel

RepoIntel builds an evidence-backed understanding of a GitHub repository: the system shape, functional areas, dependency relationships, critical flows, and the order an engineer should read the code before taking over work.

The repository is a local-first monorepo with two independently testable applications and durable
supporting infrastructure:

- `frontend/` — Next.js 16, React 19, TypeScript, and Tailwind CSS.
- `backend/` — FastAPI, LangGraph, Gemini, Celery, PostgreSQL, and a typed repository-intelligence domain.

## Local development

The simplest option is Hun, which starts both services with the correct ports and dependency order:

```bash
hun switch repointel
```

If the macOS app is installed but `hun` is not on your shell path, run:

```bash
/Applications/hun.app/Contents/Resources/hun switch repointel
```

Hun starts five services: Next.js, FastAPI, Celery, PostgreSQL, and Redis. Then open
`http://127.0.0.1:3000`.

To run the services manually, first start the backend:

Backend:

```bash
cd backend
cp .env.example .env
uv sync --all-groups
uv run uvicorn repointel_api.main:app --reload
```

Frontend, in another terminal:

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

The web application runs at `http://localhost:3000` and the API at `http://localhost:8000`. API documentation is available at `http://localhost:8000/docs` in development.

## Quality checks

```bash
cd backend && uv run ruff check . && uv run ruff format --check src tests && uv run mypy src && uv run pytest
cd frontend && npm run format:check && npm run lint && npm run typecheck && npm run build && npm audit
```

See [`docs/architecture.md`](docs/architecture.md) for the request flow, code boundaries, design decisions, and explicit first-version scope.

## GitHub access

Public repositories work without a token. To avoid GitHub's lower unauthenticated rate limit, copy `backend/.env.example` to `backend/.env` and set `REPOINTEL_GITHUB_TOKEN` to a fine-grained token with read-only access to public repository metadata. The token is only read by the FastAPI process and is never exposed to the browser.

## AI and voice configuration

Copy `backend/.env.example` to `backend/.env`, set `GEMINI_API_KEY`, and enable
`REPOINTEL_LIVE_AI_ENABLED=true`. Gemini runs behind a provider-neutral structured gateway;
LangGraph controls bounded repository tools and PostgreSQL checkpoints, and verification rejects
unsupported source ranges or visual IDs before results reach the browser.

ElevenLabs is an optional delivery layer for the same verified investigation workflow. Local voice
testing requires the API key, private agent ID, custom-LLM bearer token, and a temporary HTTPS tunnel
to FastAPI. See [`docs/elevenlabs-local-setup.md`](docs/elevenlabs-local-setup.md). Secrets remain in
the backend and are never exposed to the browser.
