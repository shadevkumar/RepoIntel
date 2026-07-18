from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from repointel_api.api.router import api_router
from repointel_api.api.routes.voice import openai_compatible_router
from repointel_api.application.analysis_jobs import AnalysisJobService
from repointel_api.application.investigations import InvestigationService
from repointel_api.application.voice import VoiceConversationAdapter, VoiceSessionService
from repointel_api.application.voice.context import EphemeralVoiceContextStore
from repointel_api.config import get_settings
from repointel_api.domain.errors import (
    GitHubRateLimitError,
    GitHubUpstreamError,
    RepositoryAnalysisError,
    RepositoryNotFoundError,
)
from repointel_api.infrastructure.database import Database
from repointel_api.infrastructure.database.analysis_jobs import AnalysisJobStore
from repointel_api.infrastructure.database.investigations import InvestigationStore
from repointel_api.infrastructure.queue.celery_dispatcher import CeleryAnalysisJobDispatcher
from repointel_api.infrastructure.voice import ElevenLabsVoiceClient
from repointel_api.services.ai.groq import GroqUnderstandingEnricher
from repointel_api.services.github.client import GitHubClient
from repointel_api.services.repository_analysis import RepositoryAnalysisService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    http_client = httpx.AsyncClient(timeout=httpx.Timeout(20.0))
    database = Database(settings.database_url.get_secret_value())
    app.state.http_client = http_client
    app.state.database = database
    understanding_enricher = (
        GroqUnderstandingEnricher(
            http_client,
            api_key=settings.groq_api_key.get_secret_value(),
            model=settings.groq_model,
        )
        if settings.live_ai_enabled and settings.groq_api_key
        else None
    )
    try:
        await database.ping()
        app.state.repository_analysis_service = RepositoryAnalysisService(
            GitHubClient(http_client=http_client, token=settings.github_token),
            understanding_enricher=understanding_enricher,
            cache_ttl_seconds=settings.analysis_cache_ttl_seconds,
            max_cache_entries=settings.analysis_cache_max_entries,
        )
        app.state.analysis_job_service = AnalysisJobService(
            AnalysisJobStore(database),
            CeleryAnalysisJobDispatcher(),
        )
        app.state.investigation_service = InvestigationService(
            InvestigationStore(database),
            CeleryAnalysisJobDispatcher(),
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
        app.state.voice_session_service = VoiceSessionService(
            investigation_service=app.state.investigation_service,
            contexts=voice_contexts,
            signed_url_provider=signed_url_provider,
            agent_id=settings.elevenlabs_agent_id,
        )
        app.state.voice_conversation_adapter = VoiceConversationAdapter(
            investigation_service=app.state.investigation_service,
            contexts=voice_contexts,
            poll_interval_seconds=settings.voice_poll_interval_seconds,
            response_timeout_seconds=settings.voice_response_timeout_seconds,
        )
        yield
    finally:
        await http_client.aclose()
        await database.close()


def create_app() -> FastAPI:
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

    @application.exception_handler(RepositoryNotFoundError)
    async def repository_not_found(
        _request: Request,
        error: RepositoryNotFoundError,
    ) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @application.exception_handler(GitHubRateLimitError)
    async def github_rate_limited(
        _request: Request,
        error: GitHubRateLimitError,
    ) -> JSONResponse:
        return JSONResponse(status_code=429, content={"detail": str(error)})

    @application.exception_handler(GitHubUpstreamError)
    async def github_unavailable(
        _request: Request,
        error: GitHubUpstreamError,
    ) -> JSONResponse:
        return JSONResponse(status_code=502, content={"detail": str(error)})

    @application.exception_handler(RepositoryAnalysisError)
    async def invalid_repository(
        _request: Request,
        error: RepositoryAnalysisError,
    ) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

    return application


app = create_app()
