from uuid import UUID

from fastapi import APIRouter, Query, status

from src.app.core.config import get_settings
from src.app.dependencies.services import ProjectPlaceServiceDep
from src.app.schemas.base import PaginatedResponse
from src.app.schemas.place import ProjectPlaceSchema
from src.app.schemas.requests import PlaceCreate, PlaceUpdate

router = APIRouter(prefix="/projects", tags=["places"])


@router.post(
    "/{id}/places",
    response_model=ProjectPlaceSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Add a place to a project",
)
async def add_place(
    id: UUID,
    payload: PlaceCreate,
    place_service: ProjectPlaceServiceDep,
) -> ProjectPlaceSchema:
    """Add a place to an existing travel project.

    Performs validation against the Art Institute of Chicago API, checks the
    maximum limit of 10 places, and prevents duplicates.
    """
    return await place_service.add_place_to_project(
        project_id=id,
        external_id=payload.external_id,
        notes=payload.notes,
    )


@router.get(
    "/{id}/places",
    response_model=PaginatedResponse[ProjectPlaceSchema],
    summary="List all places for a project",
)
async def list_places(
    id: UUID,
    place_service: ProjectPlaceServiceDep,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1),
) -> PaginatedResponse[ProjectPlaceSchema]:
    """Retrieve all places associated with a specific travel project."""
    settings = get_settings()
    effective_limit = min(limit, settings.MAX_PAGINATION_LIMIT)

    items, total = await place_service.list_places(
        project_id=id, skip=skip, limit=effective_limit
    )
    return PaginatedResponse[ProjectPlaceSchema](
        items=items,
        total=total,
        skip=skip,
        limit=effective_limit,
    )


@router.get(
    "/{id}/places/{place_id}",
    response_model=ProjectPlaceSchema,
    summary="Get place by ID within project",
)
async def get_place(
    id: UUID,
    place_id: UUID,
    place_service: ProjectPlaceServiceDep,
) -> ProjectPlaceSchema:
    """Retrieve details of a single place within a travel project."""
    return await place_service.get_place(project_id=id, place_id=place_id)


@router.patch(
    "/{id}/places/{place_id}",
    response_model=ProjectPlaceSchema,
    summary="Update place notes and/or visited status",
)
async def update_place(
    id: UUID,
    place_id: UUID,
    payload: PlaceUpdate,
    place_service: ProjectPlaceServiceDep,
) -> ProjectPlaceSchema:
    """Update user notes and/or the visited status of a place.

    Automatically handles project completion status changes if all places
    become visited or if a new place is added.
    """
    return await place_service.update_place(
        project_id=id,
        place_id=place_id,
        notes=payload.notes,
        visited=payload.visited,
    )
