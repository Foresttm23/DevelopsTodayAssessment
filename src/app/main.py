from contextlib import asynccontextmanager

import httpx
import uvicorn
from fastapi import FastAPI
from loguru import logger

from src.app.api.v1 import api_router
from src.app.core.config import get_settings
from src.app.core.exceptions.definitions import SERVICE_ERROR_MAP
from src.app.core.exceptions.handler import global_exception_handler
from src.app.core.logging.setup import setup_logging
from src.app.infra.database.session import close_db, init_db
from src.app.infra.httpx_client import close_httpx, init_httpx


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()

    # Startup
    logger.info("Startup")
    settings = get_settings()
    init_db(settings.DATABASE_URL)
    init_httpx(
        timeout=httpx.Timeout(settings.HTTPX_TIMEOUT_SECONDS),
        limits=httpx.Limits(
            max_connections=settings.HTTPX_MAX_CONNECTIONS,
            max_keepalive_connections=settings.HTTPX_MAX_KEEPALIVE_CONNECTIONS,
        ),
    )

    yield

    # Shutdown
    logger.info("Shutdown")
    await close_httpx()
    await close_db()


app = FastAPI(lifespan=lifespan)

global_exception_handler(app, service_error_map=SERVICE_ERROR_MAP)

app.include_router(api_router, prefix="/api/v1")


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "src.app.main:app",
        host="0.0.0.0",
        port=settings.PORT,
        reload=True,
    )


if __name__ == "__main__":
    main()
