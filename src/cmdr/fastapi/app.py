"""FastAPI application factory."""
from contextlib import asynccontextmanager

from fastapi import FastAPI

from cmdr.fastapi.api import router as api_router
from cmdr.fastapi.deps import configure, close_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup/shutdown."""
    # Startup
    yield
    # Shutdown
    close_db()


def create_app(
    db_dir: str = ".",
    db_name: str = "cmdr.sqlite",
    title: str = "Cmdr API",
    description: str = "Task management REST API",
    version: str = "0.1.0"
) -> FastAPI:
    """Create and configure the FastAPI application.

    Args:
        db_dir: Directory for the database file
        db_name: Name of the database file
        title: API title
        description: API description
        version: API version

    Returns:
        Configured FastAPI application
    """
    # Configure database settings
    configure(db_dir=db_dir, db_name=db_name)

    app = FastAPI(
        title=title,
        description=description,
        version=version,
        lifespan=lifespan
    )

    # Include REST API router
    app.include_router(api_router)

    # Future: UI router can be added here
    from cmdr.fastapi.ui_router import UIRouter
    ui_router = UIRouter(None)
    app.include_router(ui_router.become_router())

    return app


# Default application instance for running with uvicorn
app = create_app()
