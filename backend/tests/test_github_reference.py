import pytest

from repointel_api.domain.errors import RepositoryAnalysisError
from repointel_api.services.github.reference import parse_github_repository


@pytest.mark.parametrize(
    ("value", "expected_slug"),
    [
        ("openai/openai-python", "openai/openai-python"),
        ("https://github.com/openai/openai-python", "openai/openai-python"),
        ("https://www.github.com/openai/openai-python.git", "openai/openai-python"),
    ],
)
def test_parse_github_repository_accepts_supported_references(
    value: str,
    expected_slug: str,
) -> None:
    assert parse_github_repository(value).slug == expected_slug


@pytest.mark.parametrize(
    "value",
    [
        "",
        "http://github.com/openai/openai-python",
        "https://gitlab.com/openai/openai-python",
        "https://github.com/openai/openai-python/issues",
        "not-a-repository",
    ],
)
def test_parse_github_repository_rejects_invalid_references(value: str) -> None:
    with pytest.raises(RepositoryAnalysisError):
        parse_github_repository(value)
