from pathlib import Path
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI

from cmdr.store.models import ModelDB
from cmdr.fastapi.api import KBoardService
from cmdr.fastapi.ui_router import UIRouter


class CmdrServer:

    def __init__(self, config_path: str):
        with open(config_path) as f:
            config = json.load(f)
        assert "databases" in config
        assert isinstance(config['databases'], dict)
        for name, data in config['databases'].items():
            assert "path" in data
            assert "description" in data
            path_str = data['path']
            if path_str.startswith('/'):
                path = Path(path_str)
            elif path_str.startswith('./'):
                path = config_path.parent / path_str
            else:
                raise Exception(f"cannot figure out path string {path_str}")
            assert path.exists()
            config['databases'][name]['path'] = path
        self.kboard_service = KBoardService(self)
        self.db_catalog = {}
        for name, info in config['databases'].items():
            path = info['path']
            db = ModelDB(store_dir=path.parent, name_override=path.name)
            description = info['description']
            self.db_catalog[name] = dict(name=name,
                                         path=path,
                                         db=db,
                                         description=description)
            self.kboard_service.add_domain(name, db, path, description)
            
        self.config = config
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
