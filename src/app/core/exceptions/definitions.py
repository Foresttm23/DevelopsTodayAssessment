from src.app.core.exceptions.api import (
    BadRequestException,
    DuplicatePlaceException,
    ExternalAPIException,
    ExternalPlaceNotFoundException,
    MaxPlacesLimitExceededException,
    NotFoundException,
    PlaceNotFoundException,
    ProjectDeletionProtectedException,
    ProjectNotFoundException,
    UnauthorizedException,
)
from src.app.core.exceptions.base import ErrorDefinition
from src.app.core.exceptions.system import (
    MissingHeaderException,
    MissingRequestStateException,
    SessionNotInitializedException,
)

GENERAL_ERROR_MAP = {
    BadRequestException: ErrorDefinition(
        code="bad_request",
        status_code=400,
        detail="The request parameters are invalid.",
    ),
    UnauthorizedException: ErrorDefinition(
        code="unauthorized",
        status_code=401,
        detail="Unauthorized access.",
    ),
    NotFoundException: ErrorDefinition(
        code="not_found",
        status_code=404,
        detail="The requested resource was not found.",
    ),
}


SYSTEM_ERROR_MAP = {
    MissingHeaderException: ErrorDefinition(
        code="sys_missing_header",
        status_code=400,
        detail="A required security header is missing.",
    ),
    MissingRequestStateException: ErrorDefinition(
        code="sys_internal_state_error",
        status_code=500,
        detail="Internal server state error.",
    ),
    SessionNotInitializedException: ErrorDefinition(
        code="sys_session_error",
        status_code=500,
        detail="Database session was not properly initialized.",
    ),
}


SERVICE_ERROR_MAP = {
    ProjectNotFoundException: ErrorDefinition(
        code="project_not_found",
        status_code=404,
        detail="Project not found.",
    ),
    PlaceNotFoundException: ErrorDefinition(
        code="place_not_found",
        status_code=404,
        detail="Place not found in this project.",
    ),
    ProjectDeletionProtectedException: ErrorDefinition(
        code="project_deletion_protected",
        status_code=400,
        detail="A project cannot be deleted if any of its places are marked as visited.",
    ),
    MaxPlacesLimitExceededException: ErrorDefinition(
        code="max_places_limit_exceeded",
        status_code=400,
        detail="A project may contain at most 10 places.",
    ),
    DuplicatePlaceException: ErrorDefinition(
        code="duplicate_place",
        status_code=400,
        detail="Place already exists in this project.",
    ),
    ExternalPlaceNotFoundException: ErrorDefinition(
        code="external_place_not_found",
        status_code=400,
        detail="The place does not exist in the Art Institute of Chicago API.",
    ),
    ExternalAPIException: ErrorDefinition(
        code="external_api_error",
        status_code=500,
        detail="Error communicating with the Art Institute of Chicago API.",
    ),
}
