from pathlib import Path
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI

from cmdr.store.models import ModelDB, DomainCatalog
from cmdr.fastapi.api import PMDBAPIService
from cmdr.fastapi.ui_router import UIRouter


class CmdrServer:

    def __init__(self, config_path: str):
        self.domain_catalog = DomainCatalog.from_json_config(config_path)
        self.kboard_service = PMDBAPIService(self)
            
        self.title = "Cmdr API",
        self.description = "Task management REST API",
        self.api_version =  "0.1.0"
        self.app = FastAPI(title=self.title,
                           description=self.description,
                           version=self.api_version,
                           lifespan=self.lifespan)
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
