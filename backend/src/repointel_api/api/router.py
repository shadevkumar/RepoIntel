"""Versioned public router assembled from feature-focused route modules."""

from fastapi import APIRouter

from repointel_api.api.routes.analysis_jobs import router as analysis_jobs_router
from repointel_api.api.routes.health import router as health_router
from repointel_api.api.routes.investigations import router as investigations_router
from repointel_api.api.routes.repositories import router as repositories_router
from repointel_api.api.routes.voice import router as voice_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(repositories_router)
api_router.include_router(analysis_jobs_router)
api_router.include_router(investigations_router)
api_router.include_router(voice_router)
