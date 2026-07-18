from typing import Annotated, cast

from fastapi import Depends, Request

from repointel_api.application.analysis_jobs import AnalysisJobService
from repointel_api.application.investigations import InvestigationService
from repointel_api.application.voice import VoiceConversationAdapter, VoiceSessionService
from repointel_api.infrastructure.database import Database
from repointel_api.services.repository_analysis import RepositoryAnalysisService


def get_repository_analysis_service(
    request: Request,
) -> RepositoryAnalysisService:
    return cast(
        RepositoryAnalysisService,
        request.app.state.repository_analysis_service,
    )


RepositoryAnalysisServiceDependency = Annotated[
    RepositoryAnalysisService,
    Depends(get_repository_analysis_service),
]


def get_database(request: Request) -> Database:
    return cast(Database, request.app.state.database)


DatabaseDependency = Annotated[Database, Depends(get_database)]


def get_analysis_job_service(request: Request) -> AnalysisJobService:
    return cast(AnalysisJobService, request.app.state.analysis_job_service)


AnalysisJobServiceDependency = Annotated[
    AnalysisJobService,
    Depends(get_analysis_job_service),
]


def get_investigation_service(request: Request) -> InvestigationService:
    return cast(InvestigationService, request.app.state.investigation_service)


InvestigationServiceDependency = Annotated[
    InvestigationService,
    Depends(get_investigation_service),
]


def get_voice_session_service(request: Request) -> VoiceSessionService:
    return cast(VoiceSessionService, request.app.state.voice_session_service)


VoiceSessionServiceDependency = Annotated[
    VoiceSessionService,
    Depends(get_voice_session_service),
]


def get_voice_conversation_adapter(request: Request) -> VoiceConversationAdapter:
    return cast(VoiceConversationAdapter, request.app.state.voice_conversation_adapter)


VoiceConversationAdapterDependency = Annotated[
    VoiceConversationAdapter,
    Depends(get_voice_conversation_adapter),
]
