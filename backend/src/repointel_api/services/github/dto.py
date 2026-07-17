from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class GitHubDto(BaseModel):
    model_config = ConfigDict(extra="ignore")


class GitHubLicenseDto(GitHubDto):
    name: str


class GitHubRepositoryDto(GitHubDto):
    full_name: str
    html_url: HttpUrl
    description: str | None = None
    default_branch: str
    language: str | None = None
    private: bool
    stargazers_count: int
    forks_count: int
    open_issues_count: int
    license: GitHubLicenseDto | None = None
    topics: list[str] = Field(default_factory=list)
    pushed_at: datetime | None = None


class GitHubUserDto(GitHubDto):
    login: str


class GitHubCommitAuthorDto(GitHubDto):
    name: str
    date: datetime | None = None


class GitHubCommitDetailsDto(GitHubDto):
    message: str
    author: GitHubCommitAuthorDto | None = None


class GitHubCommitDto(GitHubDto):
    sha: str
    html_url: HttpUrl
    commit: GitHubCommitDetailsDto
    author: GitHubUserDto | None = None


class GitHubPullRequestDto(GitHubDto):
    number: int
    title: str
    state: str
    draft: bool = False
    user: GitHubUserDto
    updated_at: datetime
    merged_at: datetime | None = None
    html_url: HttpUrl


class GitHubLabelDto(GitHubDto):
    name: str


class GitHubIssueDto(GitHubDto):
    number: int
    title: str
    state: str
    user: GitHubUserDto
    updated_at: datetime
    closed_at: datetime | None = None
    labels: list[GitHubLabelDto] = Field(default_factory=list)
    html_url: HttpUrl


class GitHubContributorDto(GitHubDto):
    login: str
    contributions: int
    avatar_url: HttpUrl
    html_url: HttpUrl


class GitHubTreeItemDto(GitHubDto):
    path: str
    type: Literal["blob", "tree", "commit"]
    size: int | None = None


class GitHubTreeDto(GitHubDto):
    tree: list[GitHubTreeItemDto]
    truncated: bool = False
