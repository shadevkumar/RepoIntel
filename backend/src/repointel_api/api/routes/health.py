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


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", service="repointel-api")


@router.get("/ready", response_model=ReadinessResponse)
async def readiness(database: DatabaseDependency) -> ReadinessResponse:
    await database.ping()
    return ReadinessResponse(status="ready", database="connected")
