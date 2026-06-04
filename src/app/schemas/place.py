from __future__ import annotations

from uuid import UUID

from pydantic import Field, field_validator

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
