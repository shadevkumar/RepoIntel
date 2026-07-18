# RepoIntel database migrations

Alembic is the only supported schema writer. Run `uv run alembic upgrade head` to migrate forward and `uv run alembic downgrade -1` to revert one revision.

The migration URL comes from `REPOINTEL_MIGRATION_DATABASE_URL` when set and otherwise uses `REPOINTEL_DATABASE_URL`.
