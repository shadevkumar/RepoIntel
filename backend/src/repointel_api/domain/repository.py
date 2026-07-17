from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field, HttpUrl


class EvidenceKind(StrEnum):
    REPOSITORY = "repository"
    COMMIT = "commit"
    PULL_REQUEST = "pull_request"
    ISSUE = "issue"
    CONTRIBUTOR = "contributor"
    FILE = "file"


class AnalyzeRepositoryRequest(BaseModel):
    repository_url: str = Field(min_length=1, max_length=500)


class RepositoryIdentity(BaseModel):
    owner: str
    name: str
    full_name: str
    url: HttpUrl
    description: str | None
    default_branch: str
    primary_language: str | None
    is_private: bool
    stars: int = Field(ge=0)
    forks: int = Field(ge=0)
    open_issues: int = Field(ge=0)
    license_name: str | None
    topics: list[str]
    last_pushed_at: datetime | None


class RepositoryCommit(BaseModel):
    sha: str
    short_sha: str
    message: str
    author_name: str
    authored_at: datetime | None
    url: HttpUrl


class RepositoryPullRequest(BaseModel):
    number: int = Field(gt=0)
    title: str
    state: str
    is_draft: bool
    author_login: str
    updated_at: datetime
    merged_at: datetime | None
    url: HttpUrl


class RepositoryIssue(BaseModel):
    number: int = Field(gt=0)
    title: str
    state: str
    author_login: str
    updated_at: datetime
    closed_at: datetime | None
    labels: list[str]
    url: HttpUrl


class RepositoryContributor(BaseModel):
    login: str
    contributions: int = Field(ge=0)
    avatar_url: HttpUrl
    profile_url: HttpUrl


class LanguageUsage(BaseModel):
    name: str
    bytes: int = Field(ge=0)
    percentage: float = Field(ge=0, le=100)


class FileKind(StrEnum):
    FILE = "file"
    DIRECTORY = "directory"


class UnderstandingMethod(StrEnum):
    SOURCE_GRAPH = "source_graph"
    SOURCE_GRAPH_AND_AI = "source_graph_and_ai"


class ArchitectureModule(BaseModel):
    id: str
    name: str
    category: str
    responsibility: str
    paths: list[str]
    depends_on: list[str]
    evidence_paths: list[str]
    workspace_id: str | None = None


class ArchitectureWorkspace(BaseModel):
    id: str
    name: str
    path: str
    kind: str
    responsibility: str
    technologies: list[str]
    depends_on: list[str]
    evidence_paths: list[str]


class ArchitectureConnection(BaseModel):
    source_id: str
    target_id: str
    label: str
    kind: str
    evidence_paths: list[str]


class ArchitectureLayer(BaseModel):
    id: str
    name: str
    responsibility: str
    module_ids: list[str]
    evidence_paths: list[str]


class CriticalFlowStep(BaseModel):
    order: int = Field(ge=1)
    label: str
    description: str
    module_id: str | None
    workspace_id: str | None = None
    evidence_path: str


class CriticalFlow(BaseModel):
    id: str
    name: str
    summary: str
    steps: list[CriticalFlowStep]
    signals: list[str] = Field(default_factory=list)
    evidence_paths: list[str]


class OnboardingStep(BaseModel):
    order: int = Field(ge=1)
    title: str
    reason: str
    paths: list[str]


class ProjectUnderstanding(BaseModel):
    method: UnderstandingMethod
    purpose: str
    system_shape: str
    stack: list[str]
    workspaces: list[ArchitectureWorkspace] = Field(default_factory=list)
    connections: list[ArchitectureConnection] = Field(default_factory=list)
    layers: list[ArchitectureLayer]
    modules: list[ArchitectureModule]
    critical_flows: list[CriticalFlow]
    entry_points: list[str]
    onboarding_tour: list[OnboardingStep]
    source_files_analyzed: int = Field(ge=0)
    relationships_found: int = Field(ge=0)
    limitations: list[str]


class RepositoryFileNode(BaseModel):
    id: str
    path: str
    name: str
    kind: FileKind
    parent_id: str | None
    size: int | None = Field(default=None, ge=0)
    extension: str | None
    github_url: HttpUrl


class RepositoryStructure(BaseModel):
    files: list[RepositoryFileNode]
    file_count: int = Field(ge=0)
    directory_count: int = Field(ge=0)
    languages: list[LanguageUsage]
    truncated: bool


class EvidenceReference(BaseModel):
    kind: EvidenceKind
    label: str
    url: HttpUrl


class CatchUpBriefing(BaseModel):
    headline: str
    summary: str
    highlights: list[str]
    attention_items: list[str]
    suggested_starting_points: list[str]
    evidence: list[EvidenceReference]


class RepositoryAnalysis(BaseModel):
    generated_at: datetime
    repository: RepositoryIdentity
    commits: list[RepositoryCommit]
    pull_requests: list[RepositoryPullRequest]
    issues: list[RepositoryIssue]
    contributors: list[RepositoryContributor]
    structure: RepositoryStructure
    briefing: CatchUpBriefing
    understanding: ProjectUnderstanding
