import asyncio
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import PurePosixPath
from time import monotonic
from urllib.parse import quote

from repointel_api.domain.repository import (
    CatchUpBriefing,
    EvidenceKind,
    EvidenceReference,
    FileKind,
    LanguageUsage,
    RepositoryAnalysis,
    RepositoryCommit,
    RepositoryContributor,
    RepositoryFileNode,
    RepositoryIdentity,
    RepositoryIssue,
    RepositoryPullRequest,
    RepositoryStructure,
)
from repointel_api.services.github.client import GitHubClient
from repointel_api.services.github.dto import GitHubRepositoryDto, GitHubTreeDto
from repointel_api.services.github.reference import (
    GitHubRepositoryReference,
    parse_github_repository,
)

_MAX_RETURNED_NODES = 1_000
_STARTING_FILE_NAMES = (
    "README.md",
    "package.json",
    "pyproject.toml",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "docker-compose.yml",
    "Dockerfile",
)


@dataclass(frozen=True, slots=True)
class _CachedAnalysis:
    value: RepositoryAnalysis
    expires_at: float


class RepositoryAnalysisService:
    def __init__(
        self,
        github: GitHubClient,
        *,
        cache_ttl_seconds: int = 300,
        max_cache_entries: int = 128,
    ) -> None:
        self._github = github
        self._cache_ttl_seconds = cache_ttl_seconds
        self._max_cache_entries = max_cache_entries
        self._cache: dict[str, _CachedAnalysis] = {}
        self._cache_locks: dict[str, asyncio.Lock] = {}

    async def analyze(self, repository_url: str) -> RepositoryAnalysis:
        reference = parse_github_repository(repository_url)
        cache_key = reference.slug.casefold()
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        cache_lock = self._cache_locks.setdefault(cache_key, asyncio.Lock())
        async with cache_lock:
            cached = self._get_cached(cache_key)
            if cached is not None:
                return cached

            analysis = await self._analyze(reference)
            self._store_cached(cache_key, analysis)
            return analysis

    async def _analyze(
        self,
        reference: GitHubRepositoryReference,
    ) -> RepositoryAnalysis:
        repository = await self._github.repository(reference)

        commits, pull_requests, issues, contributors, languages, tree = await asyncio.gather(
            self._github.commits(reference),
            self._github.pull_requests(reference),
            self._github.issues(reference),
            self._github.contributors(reference),
            self._github.languages(reference),
            self._github.tree(reference, repository.default_branch),
        )

        identity = RepositoryIdentity(
            owner=reference.owner,
            name=reference.name,
            full_name=repository.full_name,
            url=repository.html_url,
            description=repository.description,
            default_branch=repository.default_branch,
            primary_language=repository.language,
            is_private=repository.private,
            stars=repository.stargazers_count,
            forks=repository.forks_count,
            open_issues=repository.open_issues_count,
            license_name=repository.license.name if repository.license else None,
            topics=repository.topics,
            last_pushed_at=repository.pushed_at,
        )
        commit_models = [
            RepositoryCommit(
                sha=item.sha,
                short_sha=item.sha[:7],
                message=item.commit.message.splitlines()[0],
                author_name=item.author.login
                if item.author
                else item.commit.author.name
                if item.commit.author
                else "Unknown contributor",
                authored_at=item.commit.author.date if item.commit.author else None,
                url=item.html_url,
            )
            for item in commits
        ]
        pull_request_models = [
            RepositoryPullRequest(
                number=item.number,
                title=item.title,
                state=item.state,
                is_draft=item.draft,
                author_login=item.user.login,
                updated_at=item.updated_at,
                merged_at=item.merged_at,
                url=item.html_url,
            )
            for item in pull_requests
        ]
        issue_models = [
            RepositoryIssue(
                number=item.number,
                title=item.title,
                state=item.state,
                author_login=item.user.login,
                updated_at=item.updated_at,
                closed_at=item.closed_at,
                labels=[label.name for label in item.labels],
                url=item.html_url,
            )
            for item in issues
        ]
        contributor_models = [
            RepositoryContributor(
                login=item.login,
                contributions=item.contributions,
                avatar_url=item.avatar_url,
                profile_url=item.html_url,
            )
            for item in contributors
        ]
        structure = _build_structure(repository, tree, languages)
        briefing = _build_briefing(
            identity,
            commit_models,
            pull_request_models,
            issue_models,
            contributor_models,
            structure,
        )

        return RepositoryAnalysis(
            generated_at=datetime.now(UTC),
            repository=identity,
            commits=commit_models,
            pull_requests=pull_request_models,
            issues=issue_models,
            contributors=contributor_models,
            structure=structure,
            briefing=briefing,
        )

    def _get_cached(self, key: str) -> RepositoryAnalysis | None:
        cached = self._cache.get(key)
        if cached is None:
            return None
        if cached.expires_at <= monotonic():
            self._cache.pop(key, None)
            return None
        return cached.value

    def _store_cached(self, key: str, analysis: RepositoryAnalysis) -> None:
        if self._cache_ttl_seconds == 0:
            return

        now = monotonic()
        expired_keys = [
            cached_key for cached_key, cached in self._cache.items() if cached.expires_at <= now
        ]
        for expired_key in expired_keys:
            self._cache.pop(expired_key, None)
            self._cache_locks.pop(expired_key, None)

        if key in self._cache:
            self._cache.pop(key)
        while len(self._cache) >= self._max_cache_entries:
            oldest_key = next(iter(self._cache))
            self._cache.pop(oldest_key)
            self._cache_locks.pop(oldest_key, None)

        self._cache[key] = _CachedAnalysis(
            value=analysis,
            expires_at=now + self._cache_ttl_seconds,
        )


def _build_structure(
    repository: GitHubRepositoryDto,
    tree: GitHubTreeDto,
    languages: dict[str, int],
) -> RepositoryStructure:
    file_items = [item for item in tree.tree if item.type == "blob"]
    directory_paths = _directory_paths(item.path for item in file_items)
    base_url = str(repository.html_url).rstrip("/")
    encoded_branch = quote(repository.default_branch, safe="")

    nodes: list[RepositoryFileNode] = []
    for directory in sorted(directory_paths):
        path = PurePosixPath(directory)
        parent = str(path.parent) if str(path.parent) != "." else None
        nodes.append(
            RepositoryFileNode(
                id=f"directory:{directory}",
                path=directory,
                name=path.name,
                kind=FileKind.DIRECTORY,
                parent_id=f"directory:{parent}" if parent else None,
                extension=None,
                github_url=f"{base_url}/tree/{encoded_branch}/{quote(directory, safe='/')}",
            )
        )

    for item in sorted(file_items, key=lambda candidate: candidate.path):
        path = PurePosixPath(item.path)
        parent = str(path.parent) if str(path.parent) != "." else None
        nodes.append(
            RepositoryFileNode(
                id=f"file:{item.path}",
                path=item.path,
                name=path.name,
                kind=FileKind.FILE,
                parent_id=f"directory:{parent}" if parent else None,
                size=item.size,
                extension=path.suffix.lower() or None,
                github_url=f"{base_url}/blob/{encoded_branch}/{quote(item.path, safe='/')}",
            )
        )

    total_language_bytes = sum(languages.values())
    language_usage = [
        LanguageUsage(
            name=name,
            bytes=byte_count,
            percentage=round((byte_count / total_language_bytes) * 100, 2)
            if total_language_bytes
            else 0,
        )
        for name, byte_count in sorted(languages.items(), key=lambda item: item[1], reverse=True)
    ]

    return RepositoryStructure(
        files=nodes[:_MAX_RETURNED_NODES],
        file_count=len(file_items),
        directory_count=len(directory_paths),
        languages=language_usage,
        truncated=tree.truncated or len(nodes) > _MAX_RETURNED_NODES,
    )


def _directory_paths(file_paths: Iterable[str]) -> set[str]:
    directories: set[str] = set()
    for file_path in file_paths:
        parent = PurePosixPath(file_path).parent
        while str(parent) != ".":
            directories.add(str(parent))
            parent = parent.parent
    return directories


def _build_briefing(
    repository: RepositoryIdentity,
    commits: list[RepositoryCommit],
    pull_requests: list[RepositoryPullRequest],
    issues: list[RepositoryIssue],
    contributors: list[RepositoryContributor],
    structure: RepositoryStructure,
) -> CatchUpBriefing:
    merged_pull_requests = [item for item in pull_requests if item.merged_at is not None]
    open_pull_requests = [item for item in pull_requests if item.state == "open"]
    open_issues = [item for item in issues if item.state == "open"]

    highlights = [
        f"{len(commits)} recent commits are available for review.",
        f"{len(merged_pull_requests)} of the recently updated pull requests were merged.",
        f"{len(contributors)} active contributors appear in the latest GitHub snapshot.",
    ]
    attention_items: list[str] = []
    if open_pull_requests:
        attention_items.append(
            f"{len(open_pull_requests)} recently updated pull requests remain open."
        )
    if open_issues:
        attention_items.append(f"{len(open_issues)} recently updated issues remain open.")
    if structure.truncated:
        attention_items.append(
            "GitHub truncated or RepoIntel limited the returned file tree "
            "for this large repository."
        )
    if not attention_items:
        attention_items.append(
            "No immediate blockers were visible in the latest public GitHub activity."
        )

    available_paths = {node.path for node in structure.files if node.kind == FileKind.FILE}
    starting_points = [path for path in _STARTING_FILE_NAMES if path in available_paths]
    if not starting_points:
        starting_points = sorted(available_paths)[:3]

    evidence: list[EvidenceReference] = [
        EvidenceReference(
            kind=EvidenceKind.REPOSITORY,
            label=repository.full_name,
            url=repository.url,
        )
    ]
    evidence.extend(
        EvidenceReference(kind=EvidenceKind.COMMIT, label=item.message, url=item.url)
        for item in commits[:3]
    )
    evidence.extend(
        EvidenceReference(kind=EvidenceKind.PULL_REQUEST, label=item.title, url=item.url)
        for item in pull_requests[:3]
    )
    evidence.extend(
        EvidenceReference(kind=EvidenceKind.ISSUE, label=item.title, url=item.url)
        for item in issues[:3]
    )

    return CatchUpBriefing(
        headline=f"Current snapshot of {repository.full_name}",
        summary=(
            f"RepoIntel inspected {structure.file_count} files across {structure.directory_count} "
            "directories and connected them to the repository's latest public "
            "development activity."
        ),
        highlights=highlights,
        attention_items=attention_items,
        suggested_starting_points=starting_points,
        evidence=evidence,
    )
