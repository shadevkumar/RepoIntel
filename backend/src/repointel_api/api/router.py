from fastapi import APIRouter

from repointel_api.api.routes.health import router as health_router
from repointel_api.api.routes.repositories import router as repositories_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health_router)
api_router.include_router(repositories_router)
