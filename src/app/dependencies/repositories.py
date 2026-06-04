from typing import Annotated

from fastapi import Depends

from src.app.dependencies.database import DBSessionDep
from src.app.repositories.place_repo import ProjectPlaceRepository
from src.app.repositories.project_repo import ProjectRepository


def get_project_repository(session: DBSessionDep) -> ProjectRepository:
    """FastAPI dependency to retrieve ProjectRepository.

    Args:
        session: Injected async database session.

    Returns:
        An instance of ProjectRepository.
    """
    return ProjectRepository(session)


ProjectRepositoryDep = Annotated[ProjectRepository, Depends(get_project_repository)]


def get_project_place_repository(
    session: DBSessionDep,
) -> ProjectPlaceRepository:
    """FastAPI dependency to retrieve ProjectPlaceRepository.

    Args:
        session: Injected async database session.

    Returns:
        An instance of ProjectPlaceRepository.
    """
    return ProjectPlaceRepository(session)


ProjectPlaceRepositoryDep = Annotated[
    ProjectPlaceRepository, Depends(get_project_place_repository)
]
