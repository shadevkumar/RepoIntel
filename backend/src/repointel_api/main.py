from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from repointel_api.api.router import api_router
from repointel_api.config import get_settings
from repointel_api.domain.errors import (
    GitHubRateLimitError,
    GitHubUpstreamError,
    RepositoryAnalysisError,
    RepositoryNotFoundError,
)
from repointel_api.services.ai.groq import GroqUnderstandingEnricher
from repointel_api.services.github.client import GitHubClient
from repointel_api.services.repository_analysis import RepositoryAnalysisService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    http_client = httpx.AsyncClient(timeout=httpx.Timeout(20.0))
    app.state.http_client = http_client
    understanding_enricher = (
        GroqUnderstandingEnricher(
            http_client,
            api_key=settings.groq_api_key.get_secret_value(),
            model=settings.groq_model,
        )
        if settings.groq_api_key
        else None
    )
    app.state.repository_analysis_service = RepositoryAnalysisService(
        GitHubClient(http_client=http_client, token=settings.github_token),
        understanding_enricher=understanding_enricher,
        cache_ttl_seconds=settings.analysis_cache_ttl_seconds,
        max_cache_entries=settings.analysis_cache_max_entries,
    )
    yield
    await http_client.aclose()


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
