from pathlib import Path
from uuid import uuid4

import pytest

from repointel_api.domain.errors import RepositoryWorkspaceError
from repointel_api.infrastructure.repositories.workspace import (
    RepositoryCheckout,
    RepositoryWorkspaceLimits,
    RepositoryWorkspaceManager,
)


def _manager(root: Path) -> RepositoryWorkspaceManager:
    return RepositoryWorkspaceManager(
        root,
        RepositoryWorkspaceLimits(
            checkout_timeout_seconds=10,
            maximum_files=100,
            maximum_bytes=1_000_000,
        ),
    )


def test_source_paths_cannot_escape_the_checkout(tmp_path: Path) -> None:
    checkout_path = tmp_path / "checkouts" / str(uuid4())
    checkout_path.mkdir(parents=True)
    checkout = RepositoryCheckout(uuid4(), checkout_path, "a" * 40, "main", 0, 0)

    with pytest.raises(RepositoryWorkspaceError, match="escapes"):
        _manager(tmp_path).resolve_source_path(checkout, "../../secret")


def test_source_paths_resolve_inside_the_checkout(tmp_path: Path) -> None:
    checkout_path = tmp_path / "checkouts" / str(uuid4())
    checkout_path.mkdir(parents=True)
    source = checkout_path / "src" / "main.py"
    source.parent.mkdir()
    source.write_text("pass\n")
    checkout = RepositoryCheckout(uuid4(), checkout_path, "a" * 40, "main", 1, 5)

    assert _manager(tmp_path).resolve_source_path(checkout, "src/main.py") == source
