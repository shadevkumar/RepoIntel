# ADR 0003: AI reasons while repository tools prove

Status: Accepted

## Context

Fixed repository heuristics cannot produce a useful learning model for arbitrary codebases. Fully generative analysis without verification can produce convincing but false architecture.

## Decision

Gemini dynamically plans investigations, selects tools, synthesizes project concepts, and repairs unsupported conclusions. Typed repository tools collect deterministic facts. Every published claim and relationship must cite verified evidence or be explicitly marked uncertain. Ordinary tests cannot call paid providers without an explicit command-line opt-in.

## Consequences

- No repository-specific output branches or fixed architecture categories are allowed.
- Prompts, schemas, tools, and model usage are versioned and observable.
- Invalid or unsupported model output is rejected instead of silently displayed.
