from uuid import UUID
import httpx
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from src.app.core.exceptions.api import (
    DuplicatePlaceException,
    ExternalAPIException,
    ExternalPlaceNotFoundException,
    MaxPlacesLimitExceededException,
    PlaceNotFoundException,
    ProjectNotFoundException,
)
from src.app.core.names import ProjectStatus
from src.app.infra.httpx_client import httpx_client_manager
from src.app.repositories.place_repo import ProjectPlaceRepository
from src.app.repositories.project_repo import ProjectRepository
from src.app.schemas.place import ProjectPlaceSchema
from src.app.services.base import BaseService


class ProjectPlaceService(BaseService[ProjectPlaceSchema, ProjectPlaceRepository]):
    """Service layer coordinating business logic for Project Places.

    Enforces validations:
    - Verifies place existence against Art Institute of Chicago API
    - Maximum of 10 places per project
    - No duplicate external places within the same project
    - Automatic project completion and active state transitions
    """

    def __init__(
        self,
        session: AsyncSession,
        repo: ProjectPlaceRepository,
        project_repo: ProjectRepository,
        external_api_base_url: str,
    ):
        """Initialize service with dependencies."""
        super().__init__(session, repo)
        self.project_repo = project_repo
        self.external_api_base_url = external_api_base_url

    async def validate_and_get_title(self, external_id: str) -> str:
        """Validate that the place exists in the Art Institute API and return its title.

        Args:
            external_id: The external artwork ID.

        Returns:
            The title of the artwork.

        Raises:
            ExternalPlaceNotFoundException: If the place is not found.
            ExternalAPIException: If there's an API error.
        """
        if not external_id or not external_id.strip():
            raise ExternalPlaceNotFoundException(
                "external_id must be a non-empty string"
            )

        client = await httpx_client_manager.client()
        q_url = f"{self.external_api_base_url}/search"
        title = None

        # 1. Attempt standard query parameter search (literally required by AGENTS.md)
        try:
            response = await client.get(q_url, params={"q": external_id})
            if response.status_code == 404:
                raise ExternalPlaceNotFoundException(
                    f"Place with external ID '{external_id}' not found."
                )
            response.raise_for_status()
            data = response.json()
            for item in data.get("data", []):
                if str(item.get("id")) == str(external_id):
                    title = item.get("title")
                    break
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                raise ExternalPlaceNotFoundException(
                    f"Place with external ID '{external_id}' not found."
                )
            logger.error(
                f"Art Institute search API returned status {e.response.status_code}: {e}"
            )
            raise ExternalAPIException(
                "Failed to validate place with Art Institute API due to external error."
            )
        except Exception as e:
            logger.error(f"Error calling Art Institute search API: {e}")
            raise ExternalAPIException(
                "Failed to validate place with Art Institute API."
            )

        # 2. Attempt field-specific term search fallback
        if not title:
            try:
                response = await client.get(
                    q_url, params={"query[term][id]": external_id}
                )
                response.raise_for_status()
                data = response.json()
                results = data.get("data", [])
                if results and str(results[0].get("id")) == str(external_id):
                    title = results[0].get("title")
            except Exception as e:
                logger.debug(f"Term search query fallback failed: {e}")

        # 3. Attempt direct details endpoint fallback
        if not title:
            try:
                direct_url = f"{self.external_api_base_url}/{external_id}"
                response = await client.get(direct_url)
                if response.status_code == 200:
                    data = response.json()
                    item = data.get("data", {})
                    if item and str(item.get("id")) == str(external_id):
                        title = item.get("title")
            except Exception as e:
                logger.debug(f"Direct ID lookup fallback failed: {e}")

        if not title:
            raise ExternalPlaceNotFoundException(
                f"Place with external ID '{external_id}' does not exist in Art Institute of Chicago API"
            )

        return title

    async def add_place_to_project(
        self, project_id: UUID, external_id: str, notes: str | None = None
    ) -> ProjectPlaceSchema:
        """Add a place to an existing project after validating constraints.

        Args:
            project_id: UUID of the project.
            external_id: External ID of the place from the API.
            notes: Optional user notes.

        Returns:
            The saved ProjectPlaceSchema.
        """
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundException("Project not found.")

        # Validate that the place exists in the Art Institute API and get its title
        title = await self.validate_and_get_title(external_id)

        # Enforce limits (maximum 10 places per project)
        current_count = await self.repo.count_places_in_project(project_id)
        if current_count >= 10:
            raise MaxPlacesLimitExceededException(
                "A project may contain at most 10 places."
            )

        # Prevent adding the same external place to the same project more than once
        exists = await self.repo.place_exists_in_project(project_id, external_id)
        if exists:
            raise DuplicatePlaceException("Place already exists in this project.")

        # Create ProjectPlaceSchema
        place = ProjectPlaceSchema(
            project_id=project_id,
            external_id=external_id,
            title=title,
            notes=notes,
            visited=False,
        )

        # Persist
        saved_place = await self.repo.add_place_to_project(project_id, place)

        # If project was completed, adding a new unvisited place reverts it to ACTIVE
        if project.status == ProjectStatus.COMPLETED:
            project.status = ProjectStatus.ACTIVE
            await self.project_repo.save(project)

        await self.session.commit()
        return saved_place

    async def update_place(
        self,
        project_id: UUID,
        place_id: UUID,
        notes: str | None = None,
        visited: bool | None = None,
    ) -> ProjectPlaceSchema:
        """Update notes and/or visited status of a project place.

        Args:
            project_id: UUID of the project.
            place_id: UUID of the place.
            notes: Optional updated notes.
            visited: Optional updated visited status.

        Returns:
            The updated ProjectPlaceSchema.
        """
        project = await self.project_repo.get_project_with_places(project_id)
        if not project:
            raise ProjectNotFoundException("Project not found.")

        place = await self.repo.get_place_by_id(project_id, place_id)
        if not place:
            raise PlaceNotFoundException("Place not found in this project.")

        update_data = {}
        if notes is not None:
            update_data["notes"] = notes
        if visited is not None:
            update_data["visited"] = visited

        updated_place = await self.repo.update_place(place_id, project_id, update_data)
        if not updated_place:
            raise PlaceNotFoundException("Place not found in this project.")

        # Auto-complete project status if all places are marked as visited, or make it active
        all_visited = await self.repo.all_places_visited(project_id)
        if all_visited:
            project.status = ProjectStatus.COMPLETED
        else:
            project.status = ProjectStatus.ACTIVE

        await self.project_repo.save(project)
        await self.session.commit()
        return updated_place

    async def list_places(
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
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundException("Project not found.")
        return await self.repo.get_places_for_project(project_id, skip, limit)

    async def get_place(self, project_id: UUID, place_id: UUID) -> ProjectPlaceSchema:
        """Fetch a single place from a project.

        Args:
            project_id: UUID of the project.
            place_id: UUID of the place.

        Returns:
            The ProjectPlaceSchema if found.
        """
        project = await self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFoundException("Project not found.")
        place = await self.repo.get_place_by_id(project_id, place_id)
        if not place:
            raise PlaceNotFoundException("Place not found in this project.")
        return place
