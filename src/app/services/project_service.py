from datetime import datetime
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.core.exceptions.api import (
    BadRequestException,
    DuplicatePlaceException,
    MaxPlacesLimitExceededException,
    ProjectDeletionProtectedException,
    ProjectNotFoundException,
)
from src.app.core.names import ProjectStatus
from src.app.repositories.place_repo import ProjectPlaceRepository
from src.app.repositories.project_repo import ProjectRepository
from src.app.schemas.place import ProjectPlaceSchema
from src.app.schemas.project import ProjectSchema
from src.app.services.base import BaseService
from src.app.services.place_service import ProjectPlaceService


class ProjectService(BaseService[ProjectSchema, ProjectRepository]):
    """Service layer coordinating business logic for Projects.

    Enforces validations:
    - Verifies deletion conditions (rejections if any places are visited)
    - Validates place limits and duplication during inline project creation with places
    - Orchestrates transactions for project and place persistence
    """

    def __init__(
        self,
        session: AsyncSession,
        repo: ProjectRepository,
        place_repo: ProjectPlaceRepository,
        place_service: ProjectPlaceService,
    ):
        """Initialize service with dependencies."""
        super().__init__(session, repo)
        self.place_repo = place_repo
        self.place_service = place_service

    async def create_project(
        self,
        name: str,
        description: str | None = None,
        start_date: datetime | None = None,
        external_ids: list[str] | None = None,
    ) -> ProjectSchema:
        """Create a travel project in the system, optionally with initial places.

        Args:
            name: Name of the project.
            description: Optional project description.
            start_date: Optional project start date.
            external_ids: Optional list of external place IDs to add.

        Returns:
            The saved ProjectSchema with places loaded.
        """
        if not name or not name.strip():
            raise BadRequestException("Project name cannot be empty.")

        if external_ids:
            if len(external_ids) > 10:
                raise MaxPlacesLimitExceededException(
                    "A project may contain at most 10 places."
                )
            if len(set(external_ids)) != len(external_ids):
                raise DuplicatePlaceException(
                    "Duplicate external_id values found in project places."
                )

        # Create the ProjectSchema instance
        project = ProjectSchema(
            name=name.strip(),
            description=description,
            start_date=start_date,
            status=ProjectStatus.ACTIVE,
            places=[],
        )

        # Save project to database
        saved_project = await self.repo.save(project)

        # If external_ids are provided, validate and add them to the project
        if external_ids:
            for ext_id in external_ids:
                # Validates against AIC API
                title = await self.place_service.validate_and_get_title(ext_id)
                place = ProjectPlaceSchema(
                    project_id=saved_project.id,
                    external_id=ext_id,
                    title=title,
                    notes=None,
                    visited=False,
                )
                await self.place_repo.add_place_to_project(saved_project.id, place)

        await self.session.commit()

        # Reload the project with places populated
        loaded_project = await self.repo.get_project_with_places(saved_project.id)
        if not loaded_project:
            raise ProjectNotFoundException("Project not found after creation.")
        return loaded_project

    async def update_project(
        self,
        project_id: UUID,
        name: str | None = None,
        description: str | None = None,
        start_date: datetime | None = None,
    ) -> ProjectSchema:
        """Update project details (Name, Description, Start Date).

        Args:
            project_id: UUID of the project.
            name: Optional updated name.
            description: Optional updated description.
            start_date: Optional updated start date.

        Returns:
            The updated ProjectSchema.
        """
        project = await self.repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundException("Project not found.")

        if name is not None:
            if not name.strip():
                raise BadRequestException("Project name cannot be empty.")
            project.name = name.strip()

        if description is not None:
            project.description = description

        if start_date is not None:
            project.start_date = start_date

        saved_project = await self.repo.save(project)
        await self.session.commit()

        loaded_project = await self.repo.get_project_with_places(saved_project.id)
        if not loaded_project:
            raise ProjectNotFoundException("Project not found after update.")
        return loaded_project

    async def delete_project(self, project_id: UUID) -> bool:
        """Remove a project from the system.

        A project cannot be deleted if any of its places are already marked as visited.

        Args:
            project_id: UUID of the project to delete.

        Returns:
            True if project was successfully deleted.
        """
        project = await self.repo.get_project_with_places(project_id)
        if not project:
            raise ProjectNotFoundException("Project not found.")

        # Check delete constraint
        if project.has_visited_places():
            raise ProjectDeletionProtectedException(
                "A project cannot be deleted if any of its places are marked as visited."
            )

        deleted = await self.repo.delete_project(project_id)
        await self.session.commit()
        return deleted

    async def get_project(self, project_id: UUID) -> ProjectSchema:
        """Fetch a single project with all its places loaded.

        Args:
            project_id: UUID of the project.

        Returns:
            The ProjectSchema with places.
        """
        project = await self.repo.get_project_with_places(project_id)
        if not project:
            raise ProjectNotFoundException("Project not found.")
        return project

    async def list_projects(
        self, skip: int = 0, limit: int = 20
    ) -> tuple[list[ProjectSchema], int]:
        """Fetch a paginated list of projects.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            Tuple of (projects list, total count).
        """
        return await self.repo.get_all(skip, limit)
