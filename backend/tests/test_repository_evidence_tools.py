"""Focused contracts for safe manifest and Git evidence tools."""

import subprocess
from pathlib import Path

import pytest

from repointel_api.domain.errors import RepositoryWorkspaceError
from repointel_api.intelligence.indexing import RepositoryIndexer
from repointel_api.intelligence.tools import RepositoryEvidenceTools


def _git(root: Path, *arguments: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(root), *arguments],
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def _write(root: Path, path: str, content: str) -> None:
    destination = root / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(content, encoding="utf-8")


def _repository_tools(root: Path) -> RepositoryEvidenceTools:
    return RepositoryEvidenceTools(root, RepositoryIndexer().index(root))


def _initialize_repository(root: Path) -> None:
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.name", "RepoIntel Test")
    _git(root, "config", "user.email", "repointel@example.test")


def _commit(root: Path, message: str) -> str:
    _git(root, "add", ".")
    _git(root, "commit", "-m", message)
    return _git(root, "rev-parse", "HEAD")


def test_inspect_manifests_returns_scoped_structured_evidence(tmp_path: Path) -> None:
    _initialize_repository(tmp_path)
    _write(
        tmp_path,
        "package.json",
        '{"name":"example","workspaces":["apps/*","packages/*"]}\n',
    )
    _write(tmp_path, "apps/api/pyproject.toml", '[project]\nname = "api"\n')
    _write(tmp_path, "pnpm-workspace.yaml", "packages:\n  - 'apps/*'\n  - 'packages/*'\n")
    _write(tmp_path, "src/main.ts", "export const value = 1;\n")
    commit_sha = _commit(tmp_path, "initial workspace")
    tools = _repository_tools(tmp_path)

    result = tools.inspect_manifests()

    assert result.commit_sha == commit_sha
    assert [manifest.path for manifest in result.manifests] == [
        "apps/api/pyproject.toml",
        "package.json",
        "pnpm-workspace.yaml",
    ]
    package_document = result.manifests[1].document
    assert isinstance(package_document, dict)
    assert package_document["workspaces"] == ["apps/*", "packages/*"]
    yaml_document = result.manifests[2].document
    assert isinstance(yaml_document, dict)
    assert yaml_document["packages"] == ["apps/*", "packages/*"]
    assert [manifest.path for manifest in tools.inspect_manifests("apps").manifests] == [
        "apps/api/pyproject.toml"
    ]


def test_inspect_manifests_reports_limits_and_parse_failures(tmp_path: Path) -> None:
    _initialize_repository(tmp_path)
    _write(tmp_path, "package.json", "{not-json}\n")
    _write(tmp_path, "pyproject.toml", '[project]\nname = "example"\n')
    _commit(tmp_path, "add manifests")
    tools = _repository_tools(tmp_path)

    limited = tools.inspect_manifests(limit=1)
    malformed = next(
        manifest
        for manifest in tools.inspect_manifests().manifests
        if manifest.path == "package.json"
    )

    assert limited.truncated is True
    assert limited.limitations
    assert isinstance(malformed.document, str)
    assert malformed.limitation is not None
    assert "Structured parsing failed" in malformed.limitation


def test_git_history_and_reference_comparison_are_commit_anchored(tmp_path: Path) -> None:
    _initialize_repository(tmp_path)
    _write(tmp_path, "src/old.py", "value = 1\n")
    base_sha = _commit(tmp_path, "add old module")
    _git(tmp_path, "mv", "src/old.py", "src/new.py")
    target_sha = _commit(tmp_path, "rename module")
    tools = _repository_tools(tmp_path)

    history = tools.git_history(path="src", limit=1)
    comparison = tools.compare_refs(base_sha, target_sha, path="src")

    assert history.checkout_commit_sha == target_sha
    assert history.truncated is True
    assert history.commits[0].commit_sha == target_sha
    assert history.commits[0].paths == ["src/new.py"]
    assert comparison.base_commit_sha == base_sha
    assert comparison.target_commit_sha == target_sha
    assert comparison.changes
    assert comparison.changes[0].path == "src/new.py"


def test_repository_tools_reject_unsafe_paths_refs_and_unbounded_limits(tmp_path: Path) -> None:
    _initialize_repository(tmp_path)
    _write(tmp_path, "package.json", '{"name":"example"}\n')
    _commit(tmp_path, "initial")
    tools = _repository_tools(tmp_path)

    with pytest.raises(RepositoryWorkspaceError, match="repository-relative"):
        tools.inspect_manifests("../outside")
    with pytest.raises(RepositoryWorkspaceError, match="repository-relative"):
        tools.git_history(path="/tmp")
    with pytest.raises(RepositoryWorkspaceError, match="unsupported characters"):
        tools.compare_refs("--all")
    with pytest.raises(RepositoryWorkspaceError, match="between 1 and 200"):
        tools.git_history(limit=201)
