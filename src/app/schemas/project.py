from __future__ import annotations

from datetime import datetime
from typing import List
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from src.app.core.names import ProjectStatus

from .base import BaseDomainEntity, CreatedAtMixin, UpdatedAtMixin


class ProjectPlaceSchema(BaseDomainEntity, CreatedAtMixin, UpdatedAtMixin):
    """Domain entity representing a place attached to a Project.

    This is a rich entity: it performs lightweight validation and exposes
    convenience helpers used by the service layer.
    """

    project_id: UUID
    external_id: str = Field(..., max_length=128)
    title: str = Field(..., max_length=512)
    notes: str | None = None
    visited: bool = False

    @field_validator("external_id")
    def _external_id_must_not_be_empty(cls, v: str) -> str:  # type: ignore[override]
        if not v or not v.strip():
            raise ValueError("external_id must be a non-empty string")
        return v.strip()


class ProjectSchema(BaseDomainEntity, CreatedAtMixin, UpdatedAtMixin):
    """Domain entity representing a travel Project.

    Business rules enforced here (rich entity principle):
    - Max 10 places per project
    - No duplicate external_id values within a project's places
    """

    name: str = Field(..., max_length=255)
    description: str | None = None
    start_date: datetime | None = None
    status: ProjectStatus = ProjectStatus.ACTIVE
    places: List[ProjectPlaceSchema] = Field(default_factory=list)

    # Todo: verify the requirements
    @model_validator(mode="after")
    def _validate_places(self) -> "ProjectSchema":
        # Enforce maximum places constraint
        if self.places and len(self.places) > 10:
            raise ValueError("A project may contain at most 10 places")

        # Enforce no-duplicates constraint by external_id
        if self.places:
            external_ids = [p.external_id for p in self.places]
            if len(set(external_ids)) != len(external_ids):
                raise ValueError("Duplicate external_id values found in project places")

        return self

    # ============================================================================
    # Rich Entity Methods: Business rule validation and domain operations
    # These methods encapsulate domain logic used by services and repositories
    # ============================================================================

    def has_place(self, external_id: str) -> bool:
        """Check if a place with given external_id exists in this project.

        Args:
            external_id: External ID from Art Institute API.

        Returns:
            True if place exists, False otherwise.
        """
        return any(p.external_id == external_id for p in self.places)

    def has_visited_places(self) -> bool:
        """Check if any place in this project is marked as visited.

        Returns:
            True if at least one place is visited, False otherwise.
        """
        return any(p.visited for p in self.places)

    def all_places_visited(self) -> bool:
        """Check if all places in this project are marked as visited.

        Used to determine if project should auto-complete.

        Returns:
            True if all places visited or no places exist, False otherwise.
        """
        if not self.places:
            return False
        return all(p.visited for p in self.places)

    def can_be_deleted(self) -> bool:
        """Validate if this project can be deleted.

        A project can only be deleted if no places are marked as visited.

        Returns:
            True if safe to delete, False if deletion is prohibited.
        """
        return not self.has_visited_places()

    def place_count(self) -> int:
        """Get the number of places in this project.

        Returns:
            Number of places.
        """
        return len(self.places)

    def can_add_place(self, external_id: str) -> tuple[bool, str | None]:
        """Validate if a new place can be added to this project.

        Checks:
        1. Project doesn't have max 10 places
        2. Place with external_id doesn't already exist in project

        Args:
            external_id: External ID from Art Institute API.

        Returns:
            Tuple of (is_valid, error_message). If is_valid is True,
            error_message is None.
        """
        if len(self.places) >= 10:
            return False, "Maximum 10 places per project"
        if self.has_place(external_id):
            return False, "Place already exists in project"
        return True, None

    def add_place(self, place: ProjectPlaceSchema) -> None:
        """Add a place to this project with validation.

        Raises:
            ValueError: If place cannot be added (max places or duplicate).

        Args:
            place: ProjectPlaceSchema to add.
        """
        can_add, error = self.can_add_place(place.external_id)
        if not can_add:
            raise ValueError(error)
        self.places.append(place)

    def update_place_visited(self, place_id: UUID, visited: bool) -> bool:
        """Update the visited status of a place in this project.

        Args:
            place_id: UUID of the place.
            visited: New visited status.

        Returns:
            True if place was found and updated, False otherwise.
        """
        for place in self.places:
            if place.id == place_id:
                place.visited = visited
                return True
        return False

    def mark_completed_if_all_visited(self) -> None:
        """Auto-complete this project if all places are now visited.

        This is called when a place is marked as visited to automatically
        transition the project to 'completed' status.
        """
        if self.all_places_visited():
            self.status = ProjectStatus.COMPLETED
