from fastapi import APIRouter

from src.app.api.v1.places import router as places_router
from src.app.api.v1.projects import router as projects_router

api_router = APIRouter()
api_router.include_router(projects_router)
api_router.include_router(places_router)
