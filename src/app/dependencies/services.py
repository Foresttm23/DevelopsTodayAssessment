from typing import Annotated

from fastapi import Depends

from src.app.dependencies.database import DBSessionDep
from src.app.dependencies.repositories import (
    ProjectPlaceRepositoryDep,
    ProjectRepositoryDep,
)
from src.app.services.place_service import ProjectPlaceService
from src.app.services.project_service import ProjectService


def get_project_place_service(
    session: DBSessionDep,
    repo: ProjectPlaceRepositoryDep,
    project_repo: ProjectRepositoryDep,
) -> ProjectPlaceService:
    """FastAPI dependency to retrieve ProjectPlaceService.

    Args:
        session: Injected async database session.
        repo: Injected ProjectPlaceRepository.
        project_repo: Injected ProjectRepository.

    Returns:
        An instance of ProjectPlaceService.
    """
    from src.app.core.config import get_settings

    settings = get_settings()
    return ProjectPlaceService(
        session=session,
        repo=repo,
        project_repo=project_repo,
        external_api_base_url=settings.EXTERNAL_API_BASE_URL,
    )


ProjectPlaceServiceDep = Annotated[
    ProjectPlaceService, Depends(get_project_place_service)
]


def get_project_service(
    session: DBSessionDep,
    repo: ProjectRepositoryDep,
    place_repo: ProjectPlaceRepositoryDep,
    place_service: ProjectPlaceServiceDep,
) -> ProjectService:
    """FastAPI dependency to retrieve ProjectService.

    Args:
        session: Injected async database session.
        repo: Injected ProjectRepository.
        place_repo: Injected ProjectPlaceRepository.
        place_service: Injected ProjectPlaceService.

    Returns:
        An instance of ProjectService.
    """
    return ProjectService(
        session=session,
        repo=repo,
        place_repo=place_repo,
        place_service=place_service,
    )


ProjectServiceDep = Annotated[ProjectService, Depends(get_project_service)]
