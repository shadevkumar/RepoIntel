"""FastAPI composition root for the RepoIntel HTTP process.

This module owns HTTP middleware, expected exception mapping, and lifespan
construction of dependencies used by requests. Repository analysis itself runs in
Celery workers and is not performed by the API process.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from repointel_api.api.resources import ApplicationResources
from repointel_api.api.router import api_router
from repointel_api.api.routes.voice import openai_compatible_router
from repointel_api.application.analysis_jobs import AnalysisJobService
from repointel_api.application.investigations import InvestigationService
from repointel_api.application.voice import VoiceConversationAdapter, VoiceSessionService
from repointel_api.application.voice.context import EphemeralVoiceContextStore
from repointel_api.config import get_settings
from repointel_api.domain.errors import RepositoryAnalysisError
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.analysis_jobs import AnalysisJobStore
from repointel_api.infrastructure.database.investigations import InvestigationStore
from repointel_api.infrastructure.queue.celery_dispatcher import CeleryAnalysisJobDispatcher
from repointel_api.infrastructure.voice import ElevenLabsVoiceClient


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Create shared transports and application services for one server lifespan."""

    settings = get_settings()
    http_client = httpx.AsyncClient(timeout=httpx.Timeout(20.0))
    database = Database(settings.database_url.get_secret_value())
    try:
        await database.ping()
        dispatcher = CeleryAnalysisJobDispatcher()
        analysis_jobs = AnalysisJobService(
            AnalysisJobStore(database),
            dispatcher,
        )
        investigations = InvestigationService(
            InvestigationStore(database),
            dispatcher,
        )
        voice_contexts = EphemeralVoiceContextStore(ttl_seconds=settings.voice_context_ttl_seconds)
        signed_url_provider = (
            ElevenLabsVoiceClient(
                http_client,
                api_key=settings.elevenlabs_api_key.get_secret_value(),
            )
            if settings.elevenlabs_api_key is not None
            else None
        )
        app.state.resources = ApplicationResources(
            database=database,
            analysis_jobs=analysis_jobs,
            investigations=investigations,
            voice_sessions=VoiceSessionService(
                investigation_service=investigations,
                contexts=voice_contexts,
                signed_url_provider=signed_url_provider,
                agent_id=settings.elevenlabs_agent_id,
            ),
            voice_conversation=VoiceConversationAdapter(
                investigation_service=investigations,
                contexts=voice_contexts,
                poll_interval_seconds=settings.voice_poll_interval_seconds,
                response_timeout_seconds=settings.voice_response_timeout_seconds,
            ),
        )
        yield
    finally:
        await http_client.aclose()
        await database.close()


def create_app() -> FastAPI:
    """Build the API application without starting external resources."""

    settings = get_settings()
    application = FastAPI(
        title="RepoIntel API",
        version="0.1.0",
        docs_url="/docs" if settings.environment != "production" else None,
        redoc_url=None,
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.frontend_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Authorization"],
    )
    application.include_router(api_router)
    application.include_router(openai_compatible_router)

    @application.exception_handler(RepositoryAnalysisError)
    async def invalid_repository(
        _request: Request,
        error: RepositoryAnalysisError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": str(error)},
        )

    return application


app = create_app()
