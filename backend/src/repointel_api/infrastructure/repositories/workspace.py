import asyncio
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid4

from repointel_api.domain.errors import RepositoryWorkspaceError
from repointel_api.services.github.reference import GitHubRepositoryReference


@dataclass(frozen=True, slots=True)
class RepositoryWorkspaceLimits:
    checkout_timeout_seconds: int
    maximum_files: int
    maximum_bytes: int


@dataclass(frozen=True, slots=True)
class RepositoryCheckout:
    repository_id: UUID
    path: Path
    commit_sha: str
    branch: str
    file_count: int
    total_bytes: int


class RepositoryWorkspaceManager:
    """Acquire bounded public-repository checkouts without executing repository code."""

    def __init__(self, root: Path, limits: RepositoryWorkspaceLimits) -> None:
        self._root = root.expanduser().resolve()
        self._checkouts = self._root / "checkouts"
        self._temporary = self._root / "temporary"
        self._limits = limits

    async def acquire(
        self,
        reference: GitHubRepositoryReference,
        *,
        repository_id: UUID | None = None,
        fresh: bool = False,
    ) -> RepositoryCheckout:
        identity = repository_id or uuid4()
        canonical_destination = self._safe_child(self._checkouts, str(identity))
        temporary = self._safe_child(self._temporary, f"{identity}-{uuid4().hex}")
        self._checkouts.mkdir(parents=True, exist_ok=True)
        self._temporary.mkdir(parents=True, exist_ok=True)

        if canonical_destination.exists() and not fresh:
            return await self.inspect(identity, canonical_destination)

        clone_url = f"https://github.com/{reference.owner}/{reference.name}.git"
        try:
            await self._run_git(
                "-c",
                "core.hooksPath=/dev/null",
                "clone",
                "--depth",
                "1",
                "--single-branch",
                "--no-tags",
                "--",
                clone_url,
                str(temporary),
            )
            checkout = await self.inspect(identity, temporary)
            destination = (
                self._safe_child(self._checkouts, f"{identity}-{checkout.commit_sha}")
                if fresh
                else canonical_destination
            )
            if destination.exists():
                return await self.inspect(identity, destination)
            temporary.replace(destination)
            return RepositoryCheckout(
                repository_id=identity,
                path=destination,
                commit_sha=checkout.commit_sha,
                branch=checkout.branch,
                file_count=checkout.file_count,
                total_bytes=checkout.total_bytes,
            )
        except (OSError, TimeoutError) as error:
            raise RepositoryWorkspaceError("Repository checkout failed safely.") from error
        finally:
            self._remove_temporary(temporary)

    async def inspect(self, repository_id: UUID, path: Path) -> RepositoryCheckout:
        safe_path = self._safe_existing_child(path)
        commit_sha = (await self._run_git("-C", str(safe_path), "rev-parse", "HEAD")).strip()
        branch = (await self._run_git("-C", str(safe_path), "branch", "--show-current")).strip()
        if len(commit_sha) != 40 or not all(
            character in "0123456789abcdef" for character in commit_sha
        ):
            raise RepositoryWorkspaceError("Git returned an invalid commit identifier.")

        file_count = 0
        total_bytes = 0
        for entry in safe_path.rglob("*"):
            if not entry.is_file() or ".git" in entry.relative_to(safe_path).parts:
                continue
            file_count += 1
            total_bytes += entry.stat().st_size
            if file_count > self._limits.maximum_files:
                raise RepositoryWorkspaceError("Repository exceeds the configured file limit.")
            if total_bytes > self._limits.maximum_bytes:
                raise RepositoryWorkspaceError("Repository exceeds the configured byte limit.")

        return RepositoryCheckout(
            repository_id,
            safe_path,
            commit_sha,
            branch or "HEAD",
            file_count,
            total_bytes,
        )

    def resolve_source_path(self, checkout: RepositoryCheckout, relative_path: str) -> Path:
        if Path(relative_path).is_absolute():
            raise RepositoryWorkspaceError("Source paths must be relative to the checkout.")
        candidate = (checkout.path / relative_path).resolve()
        try:
            candidate.relative_to(checkout.path.resolve())
        except ValueError as error:
            raise RepositoryWorkspaceError(
                "Source path escapes the repository checkout."
            ) from error
        return candidate

    async def _run_git(self, *arguments: str) -> str:
        environment = os.environ.copy()
        environment["GIT_TERMINAL_PROMPT"] = "0"
        process = await asyncio.create_subprocess_exec(
            "git",
            *arguments,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=environment,
        )
        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self._limits.checkout_timeout_seconds,
            )
        except TimeoutError:
            process.kill()
            await process.wait()
            raise
        if process.returncode != 0:
            detail = stderr.decode(errors="replace").strip()[-500:]
            raise RepositoryWorkspaceError(f"Git operation failed: {detail}")
        return stdout.decode(errors="strict")

    def _safe_child(self, parent: Path, name: str) -> Path:
        resolved_parent = parent.resolve()
        candidate = (resolved_parent / name).resolve()
        if candidate.parent != resolved_parent:
            raise RepositoryWorkspaceError("Invalid workspace identifier.")
        return candidate

    def _safe_existing_child(self, path: Path) -> Path:
        candidate = path.resolve(strict=True)
        try:
            candidate.relative_to(self._root)
        except ValueError as error:
            raise RepositoryWorkspaceError("Workspace is outside the configured root.") from error
        return candidate

    def _remove_temporary(self, path: Path) -> None:
        try:
            safe_path = self._safe_child(self._temporary, path.name)
        except RepositoryWorkspaceError:
            return
        if safe_path.exists():
            shutil.rmtree(safe_path)
