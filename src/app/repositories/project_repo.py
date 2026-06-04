"""Repository for Project operations.

This module implements the ProjectRepository using the Data Mapper pattern,
delegating validation and business rules to the rich entity (ProjectSchema)
while handling persistence concerns.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.infra.database.models import Project
from src.app.repositories.base import BaseRepository
from src.app.schemas.project import ProjectSchema


class ProjectRepository(BaseRepository[Project, ProjectSchema]):
    """Repository for Project entity with rich domain entity validation.

    This repository handles all persistence operations for projects and
    leverages the ProjectSchema rich entity for business rule validation.
    """

    def __init__(self, session: AsyncSession):
        """Initialize ProjectRepository.

        Args:
            session: AsyncSession for database operations.
        """
        super().__init__(session, Project, ProjectSchema)

    async def get_all(
        self, skip: int = 0, limit: int = 20
    ) -> tuple[list[ProjectSchema], int]:
        """Fetch all projects with pagination.

        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            Tuple of (projects list, total count).
        """
        stmt = select(Project).order_by(Project.created_at.desc())
        return await self._get_paginated(stmt, skip, limit)

    async def delete_project(self, project_id: UUID) -> bool:
        """Delete a project and all its places.

        Deletion should be protected by service layer validation
        (checking for visited places first).

        Args:
            project_id: UUID of the project to delete.

        Returns:
            True if project was deleted, False if not found.
        """
        stmt = select(Project).where(Project.id == project_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if not model:
            return False

        await self.session.delete(model)
        await self.session.flush()
        return True

    async def get_project_with_places(self, project_id: UUID) -> ProjectSchema | None:
        """Fetch a project with all its places loaded.

        This method ensures the ProjectSchema is properly populated with
        the places relationship.

        Args:
            project_id: UUID of the project.

        Returns:
            Full ProjectSchema with places, or None if not found.
        """
        return await self.get_by_id(project_id)
