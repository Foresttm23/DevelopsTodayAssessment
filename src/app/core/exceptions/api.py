class BaseAppException(Exception):
    """Base for all application-level errors."""


class BadRequestException(BaseAppException):
    """Raised for HTTP 400."""


class UnauthorizedException(BaseAppException):
    """Raised for HTTP 401."""


class NotFoundException(BaseAppException):
    """Raised for HTTP 404."""


class ProjectNotFoundException(NotFoundException):
    """Raised when a travel project is not found."""


class PlaceNotFoundException(NotFoundException):
    """Raised when a project place is not found."""


class ProjectDeletionProtectedException(BadRequestException):
    """Raised when trying to delete a project with visited places."""


class MaxPlacesLimitExceededException(BadRequestException):
    """Raised when a project has reached the limit of 10 places."""


class DuplicatePlaceException(BadRequestException):
    """Raised when trying to add a place that already exists in the project."""


class ExternalPlaceNotFoundException(BadRequestException):
    """Raised when a place cannot be found in the third-party API."""


class ExternalAPIException(BaseAppException):
    """Raised when there is an error communicating with the external API."""
