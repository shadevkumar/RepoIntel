import httpx
import pytest

from repointel_api.domain.errors import (
    GitHubRateLimitError,
    GitHubUpstreamError,
    RepositoryNotFoundError,
)
from repointel_api.services.github.client import GitHubClient
from repointel_api.services.github.reference import GitHubRepositoryReference

REFERENCE = GitHubRepositoryReference(owner="openai", name="openai-python")


def _client_for(response: httpx.Response) -> tuple[GitHubClient, httpx.AsyncClient]:
    transport = httpx.MockTransport(lambda _request: response)
    http_client = httpx.AsyncClient(transport=transport)
    return GitHubClient(http_client), http_client


@pytest.mark.asyncio
async def test_repository_maps_not_found_response() -> None:
    github, http_client = _client_for(httpx.Response(404))
    async with http_client:
        with pytest.raises(RepositoryNotFoundError):
            await github.repository(REFERENCE)


@pytest.mark.asyncio
async def test_repository_maps_rate_limit_response() -> None:
    github, http_client = _client_for(
        httpx.Response(
            403,
            headers={
                "x-ratelimit-remaining": "0",
                "x-ratelimit-reset": "1752759000",
            },
        )
    )
    async with http_client:
        with pytest.raises(
            GitHubRateLimitError,
            match=r"Anonymous access.*Retry after \d{2}:\d{2} UTC",
        ):
            await github.repository(REFERENCE)


@pytest.mark.asyncio
async def test_repository_rejects_an_unexpected_payload_shape() -> None:
    github, http_client = _client_for(httpx.Response(200, json={"full_name": 42}))
    async with http_client:
        with pytest.raises(GitHubUpstreamError, match="unexpected response shape"):
            await github.repository(REFERENCE)
