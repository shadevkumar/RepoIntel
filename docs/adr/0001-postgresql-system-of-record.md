# ADR 0001: PostgreSQL is the system of record

Status: Accepted

## Context

RepoIntel must retain repository snapshots, evidence, project models, jobs, conversations, and LangGraph checkpoints across process restarts. The current in-memory cache cannot provide that guarantee.

## Decision

Use local PostgreSQL with `pgvector` for development. Use SQLAlchemy async sessions for application persistence and Alembic for schema changes. Redis is never authoritative. A managed Neon PostgreSQL database is deferred until deployment.

## Consequences

- Local development requires a PostgreSQL infrastructure service.
- Schema changes are explicit and reviewable.
- Semantic and relational retrieval share one durable store.
- Application startup does not mutate schema automatically.
