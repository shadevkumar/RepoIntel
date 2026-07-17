import re
from dataclasses import dataclass
from urllib.parse import urlparse

from pydantic import TypeAdapter, ValidationError

from repointel_api.domain.errors import RepositoryAnalysisError

_REPOSITORY_PART = re.compile(r"^[A-Za-z0-9_.-]+$")
_STRING_ADAPTER = TypeAdapter(str)


@dataclass(frozen=True, slots=True)
class GitHubRepositoryReference:
    owner: str
    name: str

    @property
    def slug(self) -> str:
        return f"{self.owner}/{self.name}"


def parse_github_repository(value: str) -> GitHubRepositoryReference:
    try:
        candidate = _STRING_ADAPTER.validate_python(value).strip()
    except ValidationError as error:
        raise RepositoryAnalysisError("Repository URL must be text.") from error

    if not candidate:
        raise RepositoryAnalysisError("Repository URL is required.")

    if "://" not in candidate:
        candidate = (
            f"https://github.com/{candidate}"
            if candidate.count("/") == 1
            else f"https://{candidate}"
        )

    parsed = urlparse(candidate)
    if parsed.scheme != "https" or parsed.hostname not in {"github.com", "www.github.com"}:
        raise RepositoryAnalysisError("Enter a GitHub repository URL or owner/repository slug.")

    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) != 2:
        raise RepositoryAnalysisError("The URL must point to one GitHub repository.")

    owner, name = parts
    if name.endswith(".git"):
        name = name[:-4]
    if not _REPOSITORY_PART.fullmatch(owner) or not _REPOSITORY_PART.fullmatch(name):
        raise RepositoryAnalysisError("The GitHub owner or repository name is invalid.")

    return GitHubRepositoryReference(owner=owner, name=name)
