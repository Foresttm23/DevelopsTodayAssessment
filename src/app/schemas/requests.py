from datetime import datetime
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    start_date: datetime | None = None
    places: list[str] | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=1000)
    start_date: datetime | None = None


class PlaceCreate(BaseModel):
    external_id: str = Field(..., min_length=1, max_length=128)
    notes: str | None = Field(default=None, max_length=2000)


class PlaceUpdate(BaseModel):
    notes: str | None = Field(default=None, max_length=2000)
    visited: bool | None = None
