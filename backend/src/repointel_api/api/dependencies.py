from typing import Annotated, cast

from fastapi import Depends, Request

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
