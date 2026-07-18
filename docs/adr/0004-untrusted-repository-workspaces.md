# ADR 0004: Repository workspaces are untrusted and read-only

Status: Accepted

## Context

Public repositories may contain malicious paths, instructions, hooks, binaries, oversized files, secrets, or code intended to execute during installation and builds.

## Decision

Create shallow local checkouts under server-generated workspace paths pinned to a commit SHA. Validate every file access against the checkout root. Never execute repository scripts, hooks, package managers, builds, tests, binaries, or model-generated shell commands. Apply time, size, file-count, binary, and context limits.

## Consequences

- Repository contents are treated as untrusted evidence, not instructions.
- Unsupported or excluded content is reported as a limitation.
- Cleanup and retention operate only on validated RepoIntel workspace paths.
