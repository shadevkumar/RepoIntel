"""FastAPI dependency adapters for lifespan-owned application resources."""

from typing import Annotated, cast

from fastapi import Depends, Request

from repointel_api.api.resources import ApplicationResources
from repointel_api.application.analysis_jobs import AnalysisJobService
from repointel_api.application.investigations import InvestigationService
from repointel_api.application.voice import VoiceConversationAdapter, VoiceSessionService
from repointel_api.config import Settings, get_settings
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.analysis_jobs import AnalysisJobStore
from repointel_api.infrastructure.database.investigations import InvestigationStore


def get_application_resources(request: Request) -> ApplicationResources:
    """Return resources initialized by the app lifespan.

    A missing container means a caller bypassed FastAPI's lifespan contract.
    """

    resources = getattr(request.app.state, "resources", None)
    if resources is None:
        raise RuntimeError("FastAPI lifespan resources have not been initialized.")
    return cast(ApplicationResources, resources)


ApplicationResourcesDependency = Annotated[
    ApplicationResources,
    Depends(get_application_resources),
]

SettingsDependency = Annotated[Settings, Depends(get_settings)]


def get_database(resources: ApplicationResourcesDependency) -> Database:
    return resources.database


DatabaseDependency = Annotated[Database, Depends(get_database)]


def get_analysis_job_store(database: DatabaseDependency) -> AnalysisJobStore:
    return AnalysisJobStore(database)


AnalysisJobStoreDependency = Annotated[AnalysisJobStore, Depends(get_analysis_job_store)]


def get_analysis_job_service(resources: ApplicationResourcesDependency) -> AnalysisJobService:
    return resources.analysis_jobs


AnalysisJobServiceDependency = Annotated[
    AnalysisJobService,
    Depends(get_analysis_job_service),
]


def get_investigation_store(database: DatabaseDependency) -> InvestigationStore:
    return InvestigationStore(database)


InvestigationStoreDependency = Annotated[
    InvestigationStore,
    Depends(get_investigation_store),
]


def get_investigation_service(resources: ApplicationResourcesDependency) -> InvestigationService:
    return resources.investigations


InvestigationServiceDependency = Annotated[
    InvestigationService,
    Depends(get_investigation_service),
]


def get_voice_session_service(resources: ApplicationResourcesDependency) -> VoiceSessionService:
    return resources.voice_sessions


VoiceSessionServiceDependency = Annotated[
    VoiceSessionService,
    Depends(get_voice_session_service),
]


def get_voice_conversation_adapter(
    resources: ApplicationResourcesDependency,
) -> VoiceConversationAdapter:
    return resources.voice_conversation


VoiceConversationAdapterDependency = Annotated[
    VoiceConversationAdapter,
    Depends(get_voice_conversation_adapter),
]
