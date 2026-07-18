# ADR 0002: Repository analysis runs as durable background work

Status: Accepted

## Context

Repository checkout, indexing, Gemini investigation, verification, and persistence can outlive an HTTP request. Running this work in FastAPI would make restart recovery, deduplication, retry policy, and progress reporting unreliable.

## Decision

Use Celery with Redis for job transport and a separate local worker process. Queue messages contain only durable identifiers, task results are disabled, and PostgreSQL stores job status, progress, results, and errors. Local worker concurrency and prefetch both default to one so paid model work remains bounded.

## Consequences

- FastAPI returns a job identifier instead of holding a long request open.
- Redis can be restarted without losing completed intelligence.
- Worker stages must be idempotent and retry only classified transient failures.
