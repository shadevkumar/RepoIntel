"""Liveness and database-readiness probes for local orchestration."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from repointel_api.api.dependencies import DatabaseDependency

router = APIRouter(tags=["system"])


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: Literal["repointel-api"]


class ReadinessResponse(BaseModel):
    status: Literal["ready"]
    database: Literal["connected"]


@router.get("/health")
def health() -> HealthResponse:
    """Report process liveness without depending on external services."""

    return HealthResponse(status="ok", service="repointel-api")


@router.get("/ready")
async def readiness(database: DatabaseDependency) -> ReadinessResponse:
    """Report readiness only after PostgreSQL accepts a query."""

    await database.ping()
    return ReadinessResponse(status="ready", database="connected")
