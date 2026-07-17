from fastapi import APIRouter

from repointel_api.api.dependencies import RepositoryAnalysisServiceDependency
from repointel_api.domain.repository import AnalyzeRepositoryRequest, RepositoryAnalysis

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.post("/analyze", response_model=RepositoryAnalysis)
async def analyze_repository(
    request: AnalyzeRepositoryRequest,
    service: RepositoryAnalysisServiceDependency,
) -> RepositoryAnalysis:
    return await service.analyze(request.repository_url)
