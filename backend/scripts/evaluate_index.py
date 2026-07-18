import argparse
import asyncio
import json
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from repointel_api.config import Settings
from repointel_api.infrastructure.repositories import (
    RepositoryWorkspaceLimits,
    RepositoryWorkspaceManager,
)
from repointel_api.intelligence.indexing import RepositoryIndexer
from repointel_api.services.github.reference import parse_github_repository


async def evaluate(references: list[str]) -> list[dict[str, Any]]:
    settings = Settings()
    workspace = RepositoryWorkspaceManager(
        settings.workspace_root,
        RepositoryWorkspaceLimits(
            checkout_timeout_seconds=settings.checkout_timeout_seconds,
            maximum_files=settings.repository_max_files,
            maximum_bytes=settings.repository_max_bytes,
        ),
    )
    indexer = RepositoryIndexer(maximum_file_bytes=settings.source_file_max_bytes)
    results: list[dict[str, Any]] = []
    for value in references:
        reference = parse_github_repository(value)
        checkout = await workspace.acquire(
            reference,
            repository_id=uuid5(NAMESPACE_URL, f"https://github.com/{reference.slug}"),
        )
        evidence = await asyncio.to_thread(indexer.index, checkout.path)
        repeated = await asyncio.to_thread(indexer.index, checkout.path)
        results.append(
            {
                "repository": reference.slug,
                "commit_sha": checkout.commit_sha,
                "checkout_files": checkout.file_count,
                "indexed_files": len(evidence.files),
                "symbols": len(evidence.symbols),
                "relationships": len(evidence.relationships),
                "resolved_relationships": sum(
                    relationship.target_path is not None for relationship in evidence.relationships
                ),
                "chunks": len(evidence.chunks),
                "limitations": len(evidence.limitations),
                "repeat_parsed_files": repeated.parsed_file_count,
                "repeat_cached_files": repeated.cached_file_count,
            }
        )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate RepoIntel's deterministic indexer.")
    parser.add_argument("repositories", nargs="+")
    arguments = parser.parse_args()
    result = asyncio.run(evaluate(arguments.repositories))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
