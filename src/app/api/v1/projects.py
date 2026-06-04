from uuid import UUID

from fastapi import APIRouter, Query, status

from src.app.core.config import get_settings
from src.app.dependencies.services import ProjectServiceDep
from src.app.schemas.base import PaginatedResponse
from src.app.schemas.project import ProjectSchema
from src.app.schemas.requests import ProjectCreate, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post(
    "",
    response_model=ProjectSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new travel project",
)
async def create_project(
    payload: ProjectCreate,
    project_service: ProjectServiceDep,
) -> ProjectSchema:
    """Create a new travel project.

    Allows adding an initial array of places by providing their external IDs
    from the Art Institute of Chicago API.
    """
    return await project_service.create_project(
        name=payload.name,
        description=payload.description,
        start_date=payload.start_date,
        external_ids=payload.places,
    )


@router.get(
    "",
    response_model=PaginatedResponse[ProjectSchema],
    summary="List all travel projects",
)
async def list_projects(
    project_service: ProjectServiceDep,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1),
) -> PaginatedResponse[ProjectSchema]:
    """Retrieve a paginated list of travel projects."""
    settings = get_settings()
    # Enforce max limit constraint from settings
    effective_limit = min(limit, settings.MAX_PAGINATION_LIMIT)

    items, total = await project_service.list_projects(
        skip=skip, limit=effective_limit
    )
    return PaginatedResponse[ProjectSchema](
        items=items,
        total=total,
        skip=skip,
        limit=effective_limit,
    )


@router.get(
    "/{id}",
    response_model=ProjectSchema,
    summary="Get project by ID",
)
async def get_project(
    id: UUID,
    project_service: ProjectServiceDep,
) -> ProjectSchema:
    """Retrieve a single travel project by its ID, with all its places loaded."""
    return await project_service.get_project(project_id=id)


@router.patch(
    "/{id}",
    response_model=ProjectSchema,
    summary="Update project by ID",
)
async def update_project(
    id: UUID,
    payload: ProjectUpdate,
    project_service: ProjectServiceDep,
) -> ProjectSchema:
    """Update general information of a project (Name, Description, Start Date)."""
    return await project_service.update_project(
        project_id=id,
        name=payload.name,
        description=payload.description,
        start_date=payload.start_date,
    )


@router.delete(
    "/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete project by ID",
)
async def delete_project(
    id: UUID,
    project_service: ProjectServiceDep,
) -> None:
    """Delete a travel project.

    Prohibits deletion if any place within the project has already been marked
    as visited.
    """
    await project_service.delete_project(project_id=id)
