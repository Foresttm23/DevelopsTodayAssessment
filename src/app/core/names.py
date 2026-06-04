"""Enum definitions for core domain concepts.

This module contains all enum types used throughout the application,
providing type-safe status values instead of raw strings.
"""

from enum import StrEnum


class ProjectStatus(StrEnum):
    """Status enumeration for travel projects.

    Attributes:
        ACTIVE: Project is actively being planned or in progress
        COMPLETED: Project is completed (all places have been visited)
    """

    ACTIVE = "active"
    COMPLETED = "completed"
