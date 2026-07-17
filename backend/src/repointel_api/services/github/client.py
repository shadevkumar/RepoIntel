from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, TypeVar
from urllib.parse import quote

import httpx
from pydantic import BaseModel, TypeAdapter, ValidationError

from repointel_api.domain.errors import (
    GitHubRateLimitError,
    GitHubUpstreamError,
    RepositoryNotFoundError,
)
from repointel_api.services.github.dto import (
    GitHubCommitDto,
    GitHubContributorDto,
    GitHubIssueDto,
    GitHubPullRequestDto,
    GitHubRepositoryDto,
    GitHubTreeDto,
)
from repointel_api.services.github.reference import GitHubRepositoryReference

TModel = TypeVar("TModel", bound=BaseModel)
TResponse = TypeVar("TResponse")


class GitHubClient:
    """Small, typed wrapper around the GitHub REST API."""

    def __init__(self, http_client: httpx.AsyncClient, token: str | None = None) -> None:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "RepoIntel/0.1",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        self._http_client = http_client
        self._headers = headers

    async def repository(self, reference: GitHubRepositoryReference) -> GitHubRepositoryDto:
        return await self._get(f"/repos/{reference.slug}", GitHubRepositoryDto)

    async def commits(self, reference: GitHubRepositoryReference) -> list[GitHubCommitDto]:
        return await self._get_list(
            f"/repos/{reference.slug}/commits",
            GitHubCommitDto,
            params={"per_page": "20"},
        )

    async def pull_requests(
        self,
        reference: GitHubRepositoryReference,
    ) -> list[GitHubPullRequestDto]:
        return await self._get_list(
            f"/repos/{reference.slug}/pulls",
            GitHubPullRequestDto,
            params={"state": "all", "sort": "updated", "direction": "desc", "per_page": "20"},
        )

    async def issues(self, reference: GitHubRepositoryReference) -> list[GitHubIssueDto]:
        payload = await self._request(
            f"/repos/{reference.slug}/issues",
            params={"state": "all", "sort": "updated", "direction": "desc", "per_page": "30"},
        )
        adapter = TypeAdapter(list[dict[str, Any]])
        rows = self._validate(payload, adapter)
        return [
            self._validate_model(row, GitHubIssueDto) for row in rows if "pull_request" not in row
        ]

    async def contributors(
        self,
        reference: GitHubRepositoryReference,
    ) -> list[GitHubContributorDto]:
        return await self._get_list(
            f"/repos/{reference.slug}/contributors",
            GitHubContributorDto,
            params={"per_page": "12", "anon": "false"},
        )

    async def languages(self, reference: GitHubRepositoryReference) -> dict[str, int]:
        payload = await self._request(f"/repos/{reference.slug}/languages", params=None)
        return self._validate(payload, TypeAdapter(dict[str, int]))

    async def tree(
        self,
        reference: GitHubRepositoryReference,
        branch: str,
    ) -> GitHubTreeDto:
        encoded_branch = quote(branch, safe="")
        return await self._get(
            f"/repos/{reference.slug}/git/trees/{encoded_branch}",
            GitHubTreeDto,
            params={"recursive": "1"},
        )

    async def source_file(
        self,
        reference: GitHubRepositoryReference,
        branch: str,
        path: str,
    ) -> str | None:
        """Read a text file through GitHub's raw content host.

        Source sampling is intentionally best-effort: a single unreadable or removed
        file must not prevent the rest of a repository from being understood.
        """

        encoded_path = quote(path, safe="/")
        encoded_branch = quote(branch, safe="/")
        url = (
            "https://raw.githubusercontent.com/"
            f"{reference.owner}/{reference.name}/{encoded_branch}/{encoded_path}"
        )
        headers = {
            "Accept": "text/plain",
            "User-Agent": self._headers["User-Agent"],
        }
        authorization = self._headers.get("Authorization")
        if authorization:
            headers["Authorization"] = authorization

        try:
            response = await self._http_client.get(url, headers=headers)
        except httpx.HTTPError:
            return None
        if response.status_code in {httpx.codes.NOT_FOUND, httpx.codes.FORBIDDEN}:
            return None
        if response.is_error:
            return None
        try:
            return response.content.decode("utf-8")
        except UnicodeDecodeError:
            return None

    async def _get(
        self,
        path: str,
        model: type[TModel],
        params: Mapping[str, str] | None = None,
    ) -> TModel:
        payload = await self._request(path, params=params)
        return self._validate_model(payload, model)

    async def _get_list(
        self,
        path: str,
        model: type[TModel],
        params: Mapping[str, str] | None = None,
    ) -> list[TModel]:
        payload = await self._request(path, params=params)
        rows = self._validate(payload, TypeAdapter(list[dict[str, Any]]))
        return [self._validate_model(row, model) for row in rows]

    async def _request(self, path: str, params: Mapping[str, str] | None) -> Any:
        try:
            response = await self._http_client.get(
                f"https://api.github.com{path}",
                params=params,
                headers=self._headers,
            )
        except httpx.HTTPError as error:
            raise GitHubUpstreamError("GitHub could not be reached.") from error

        if response.status_code == httpx.codes.NOT_FOUND:
            raise RepositoryNotFoundError("Repository not found or not accessible.")
        is_rate_limited = (
            response.status_code == httpx.codes.FORBIDDEN
            and response.headers.get("x-ratelimit-remaining") == "0"
        )
        if is_rate_limited:
            reset_at = self._format_rate_limit_reset(response.headers.get("x-ratelimit-reset"))
            retry_guidance = f" Retry after {reset_at}." if reset_at else " Retry shortly."
            raise GitHubRateLimitError(
                "GitHub paused further requests from this server. Anonymous access "
                "has a small hourly allowance; add REPOINTEL_GITHUB_TOKEN for "
                f"reliable analysis.{retry_guidance}"
            )
        if response.is_error:
            raise GitHubUpstreamError(
                f"GitHub returned an unexpected {response.status_code} response."
            )

        try:
            return response.json()
        except ValueError as error:
            raise GitHubUpstreamError("GitHub returned an invalid response.") from error

    @staticmethod
    def _validate(payload: Any, adapter: TypeAdapter[TResponse]) -> TResponse:
        try:
            return adapter.validate_python(payload)
        except ValidationError as error:
            raise GitHubUpstreamError("GitHub returned an unexpected response shape.") from error

    @staticmethod
    def _validate_model(payload: Any, model: type[TModel]) -> TModel:
        try:
            return model.model_validate(payload)
        except ValidationError as error:
            raise GitHubUpstreamError("GitHub returned an unexpected response shape.") from error

    @staticmethod
    def _format_rate_limit_reset(value: str | None) -> str | None:
        if value is None:
            return None

        try:
            reset_at = datetime.fromtimestamp(int(value), tz=UTC)
        except (OverflowError, TypeError, ValueError):
            return None

        return reset_at.strftime("%H:%M UTC")
