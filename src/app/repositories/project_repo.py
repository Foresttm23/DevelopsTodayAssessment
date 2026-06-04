"""Repository for Project and ProjectPlace operations.

This module implements the ProjectRepository using the Data Mapper pattern,
delegating validation and business rules to the rich entity (ProjectSchema)
while handling persistence concerns.
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.infra.database.models import Project, ProjectPlace
from src.app.repositories.base import BaseRepository
from src.app.schemas.project import ProjectPlaceSchema, ProjectSchema


class ProjectRepository(BaseRepository[Project, ProjectSchema]):
    """Repository for Project entity with rich domain entity validation.

    This repository handles all persistence operations for projects and
    leverages the ProjectSchema rich entity for business rule validation.

    Key patterns:
    - All queries return ProjectSchema (domain entities), never ORM models
    - Validation delegated to ProjectSchema where possible
    - Complex queries encapsulated in specialized methods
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

    async def get_places_for_project(
        self, project_id: UUID, skip: int = 0, limit: int = 20
    ) -> tuple[list[ProjectPlaceSchema], int]:
        """Fetch all places for a specific project with pagination.

        Args:
            project_id: UUID of the project.
            skip: Number of records to skip.
            limit: Maximum number of records to return.

        Returns:
            Tuple of (places list, total count).
        """
        stmt = (
            select(ProjectPlace)
            .where(ProjectPlace.project_id == project_id)
            .order_by(ProjectPlace.created_at.asc())
        )
        total_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.session.execute(total_stmt)
        total = total_result.scalar_one()

        paginated_stmt = stmt.offset(skip).limit(limit)
        result = await self.session.execute(paginated_stmt)
        places = [
            ProjectPlaceSchema.model_validate(model) for model in result.scalars().all()
        ]
        return places, total

    async def get_place_by_id(
        self, project_id: UUID, place_id: UUID
    ) -> ProjectPlaceSchema | None:
        """Fetch a single place from a project.

        Args:
            project_id: UUID of the project.
            place_id: UUID of the place.

        Returns:
            ProjectPlaceSchema if found, None otherwise.
        """
        stmt = select(ProjectPlace).where(
            and_(
                ProjectPlace.id == place_id,
                ProjectPlace.project_id == project_id,
            )
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()
        return ProjectPlaceSchema.model_validate(model) if model else None

    async def count_places_in_project(self, project_id: UUID) -> int:
        """Count the number of places in a project.

        Used to validate max 10 places constraint before adding new places.

        Args:
            project_id: UUID of the project.

        Returns:
            Number of places currently in the project.
        """
        stmt = select(func.count(ProjectPlace.id)).where(
            ProjectPlace.project_id == project_id
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def place_exists_in_project(
        self, project_id: UUID, external_id: str
    ) -> bool | None:
        """Check if a place with given external_id already exists in project.

        Used to enforce no-duplicates constraint.

        Args:
            project_id: UUID of the project.
            external_id: External ID from Art Institute API.

        Returns:
            True if place exists in project, False otherwise.
        """
        stmt = select(
            select(ProjectPlace)
            .where(
                and_(
                    ProjectPlace.project_id == project_id,
                    ProjectPlace.external_id == external_id,
                )
            )
            .exists()
        )
        result = await self.session.execute(stmt)
        return result.scalar()

    async def has_visited_places(self, project_id: UUID) -> bool | None:
        """Check if a project has any places marked as visited.

        Used to enforce delete protection: projects with visited places
        cannot be deleted.

        Args:
            project_id: UUID of the project.

        Returns:
            True if any place in project is marked visited, False otherwise.
        """
        stmt = select(
            select(ProjectPlace)
            .where(
                and_(
                    ProjectPlace.project_id == project_id,
                    ProjectPlace.visited == True,  # noqa: E712
                )
            )
            .exists()
        )
        result = await self.session.execute(stmt)
        return result.scalar()

    async def all_places_visited(self, project_id: UUID) -> bool:
        """Check if all places in a project are marked as visited.

        Used to auto-complete projects when last place is marked visited.

        Args:
            project_id: UUID of the project.

        Returns:
            True if all places visited or no places exist, False otherwise.
        """
        # Get count of unvisited places
        stmt = select(func.count(ProjectPlace.id)).where(
            and_(
                ProjectPlace.project_id == project_id,
                ProjectPlace.visited == False,  # noqa: E712
            )
        )
        result = await self.session.execute(stmt)
        unvisited_count = result.scalar_one()
        return unvisited_count == 0

    async def add_place_to_project(
        self, project_id: UUID, place_schema: ProjectPlaceSchema
    ) -> ProjectPlaceSchema:
        """Add a place to a project, persisting it to the database.

        Rich entity validation (max 10, no duplicates) should be performed
        in the service layer before calling this method. This method
        performs the actual persistence operation.

        Args:
            project_id: UUID of the project.
            place_schema: ProjectPlaceSchema instance to persist.

        Returns:
            Persisted ProjectPlaceSchema with database-generated fields.

        Raises:
            Exception: If database integrity constraints are violated.
        """
        place_model = ProjectPlace(
            project_id=project_id,
            external_id=place_schema.external_id,
            title=place_schema.title,
            notes=place_schema.notes,
            visited=place_schema.visited,
        )
        self.session.add(place_model)
        await self.session.flush()
        return ProjectPlaceSchema.model_validate(place_model)

    async def update_place(
        self, place_id: UUID, project_id: UUID, update_data: dict
    ) -> ProjectPlaceSchema | None:
        """Update a place within a project.

        Args:
            place_id: UUID of the place to update.
            project_id: UUID of the project (for validation).
            update_data: Dictionary of fields to update (notes, visited, etc).

        Returns:
            Updated ProjectPlaceSchema or None if place not found.
        """
        stmt = select(ProjectPlace).where(
            and_(
                ProjectPlace.id == place_id,
                ProjectPlace.project_id == project_id,
            )
        )
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if not model:
            return None

        # Update allowed fields
        if "notes" in update_data:
            model.notes = update_data["notes"]
        if "visited" in update_data:
            model.visited = update_data["visited"]

        await self.session.flush()
        return ProjectPlaceSchema.model_validate(model)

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
        stmt = select(Project).where(Project.id == project_id)
        result = await self.session.execute(stmt)
        model = result.scalar_one_or_none()

        if not model:
            return None

        return self.map_model_to_entity(model)
