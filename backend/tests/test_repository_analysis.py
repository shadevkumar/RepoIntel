from typing import cast

import pytest

from repointel_api.services.github.client import GitHubClient
from repointel_api.services.github.dto import GitHubRepositoryDto, GitHubTreeDto
from repointel_api.services.repository_analysis import (
    RepositoryAnalysisService,
    _directory_paths,
)


def test_directory_paths_includes_every_ancestor_once() -> None:
    assert _directory_paths(
        [
            "src/repointel_api/main.py",
            "src/repointel_api/api/router.py",
            "README.md",
        ]
    ) == {
        "src",
        "src/repointel_api",
        "src/repointel_api/api",
    }


class _FakeGitHubClient:
    def __init__(self) -> None:
        self.repository_calls = 0

    async def repository(self, _reference: object) -> GitHubRepositoryDto:
        self.repository_calls += 1
        return GitHubRepositoryDto.model_validate(
            {
                "full_name": "openai/example",
                "html_url": "https://github.com/openai/example",
                "default_branch": "main",
                "private": False,
                "stargazers_count": 1,
                "forks_count": 0,
                "open_issues_count": 0,
            }
        )

    async def commits(self, _reference: object) -> list[object]:
        return []

    async def pull_requests(self, _reference: object) -> list[object]:
        return []

    async def issues(self, _reference: object) -> list[object]:
        return []

    async def contributors(self, _reference: object) -> list[object]:
        return []

    async def languages(self, _reference: object) -> dict[str, int]:
        return {}

    async def tree(self, _reference: object, _branch: str) -> GitHubTreeDto:
        return GitHubTreeDto(tree=[])


@pytest.mark.asyncio
async def test_analysis_cache_reuses_a_recent_repository_snapshot() -> None:
    github = _FakeGitHubClient()
    service = RepositoryAnalysisService(cast(GitHubClient, github))

    first = await service.analyze("openai/example")
    second = await service.analyze("https://github.com/OpenAI/Example")

    assert second is first
    assert github.repository_calls == 1
