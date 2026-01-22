from contextlib import asynccontextmanager

from fastapi import FastAPI

from cmdr.store.models import ModelDB
from cmdr.fastapi.api import KBoardService
from cmdr.fastapi.ui_router import UIRouter


class CmdrServer:

    def __init__(self, config: dict):
        self.config = config
        self.db_catalog = {}
        for name, path in config['databases'].items():
            assert path.exists()
            self.db_catalog[name] = ModelDB(store_dir=path.parent, name_override=path.name)
        self.title = "Cmdr API",
        self.description = "Task management REST API",
        self.api_version =  "0.1.0"
        self.app = FastAPI(title=self.title,
                           description=self.description,
                           version=self.api_version,
                           lifespan=self.lifespan)

        self.kboard_service = KBoardService(self)
        for name, db in self.db_catalog.items():
            self.kboard_service.add_domain(name, db)
            
        self.app.include_router(self.kboard_service.become_router())
        self.ui_router = UIRouter(self)
        self.app.include_router(self.ui_router.become_router())

    def add_router(self, router):
        self.app.include_router(router)

    async def shutdown(self):
        self.db.close()
        
    @asynccontextmanager
    async def lifespan(self, app: FastAPI):
        """Application lifespan handler for startup/shutdown."""
        # Startup
        yield
        # Shutdown
        await self.shutdown()
