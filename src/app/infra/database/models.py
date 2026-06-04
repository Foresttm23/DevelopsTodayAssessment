from __future__ import annotations

import uuid
from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.app.core.names import ProjectStatus
from src.app.infra.database.base import CreatedAtMixin, OrchestratorBase, UpdatedAtMixin


class Project(OrchestratorBase, CreatedAtMixin, UpdatedAtMixin):
    """A travel Project which groups ProjectPlace items.

    Invariants:
    - status: 'active' or 'completed'
    - relationship `places` contains ProjectPlace entries
    """

    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[ProjectStatus] = mapped_column(
        Enum(ProjectStatus, native_enum=False),
        nullable=False,
        default=ProjectStatus.ACTIVE,
    )

    # One-to-many relationship to ProjectPlace
    places: Mapped[list["ProjectPlace"]] = relationship(
        "ProjectPlace",
        back_populates="project",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class ProjectPlace(OrchestratorBase, CreatedAtMixin, UpdatedAtMixin):
    """A place attached to a Project. External data (title) is cached here.

    Unique constraint on (project_id, external_id) prevents duplicates at DB level.
    """

    __tablename__ = "project_places"
    __table_args__ = (
        UniqueConstraint("project_id", "external_id", name="uq_project_external"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid4
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    external_id: Mapped[str] = mapped_column(String(128), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    visited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Backref to parent project
    project: Mapped[Project] = relationship(
        "Project", back_populates="places", lazy="joined"
    )
