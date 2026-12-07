from pathlib import Path
from dataclasses import dataclass, field
import uuid
import time
import json
from contextlib import asynccontextmanager

from fastapi import FastAPI

from jinja2_fragments.fastapi import Jinja2Blocks
from jinja2 import Environment, ChoiceLoader, FileSystemLoader  # For multiple directories
from jinja2 import Environment, FileSystemLoader, select_autoescape

from dpm.fastapi.dpm.api_router import PMDBAPIService
from dpm.fastapi.dpm.ui_router import PMDBUIRouter
from dpm.fastapi.server import DPMManager, template_paths as dpm_templates
from vboss.fastapi.shared.api_router import TAPAPIService
from vboss.fastapi.shared.ui_router import UIRouter
from dpm.fastapi.dpm.ui_crud_router import PMDBCrudRouter
from dpm.fastapi.dpm.ui_kanban_router import PMDBKanbanRouter
from dpm.fastapi.dpm.ui_notes_router import PMDBNotesRouter
from dpm.fastapi.sw.ui_router import SWUIRouter
from dpm.fastapi.sw.ui_kanban_router import SWKanbanRouter
from dpm.fastapi.sw.ui_criteria_router import SWCriteriaRouter
from dpm.fastapi.sw.ui_report_router import SWReportRouter
from dpm.fastapi.sw.api_router import SWAPIService

@dataclass
class TAPFocus:
    state: dict = field(default_factory=dict)
    focus_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    create_time: float = field(default_factory=time.time)

class VBossServer:

    def __init__(self, config_path: str):
        self.dpm_manager = DPMManager(Path(config_path))
        # Set up Jinja2 templates
        app_root = Path(__file__).parent.resolve()

        
        env = Environment(
            loader=ChoiceLoader([
                FileSystemLoader(str(app_root / "shared" / "templates")),  # Shared base.html, etc.
                FileSystemLoader(dpm_templates['dpm']), 
                FileSystemLoader(dpm_templates['sw']),
            ]),
            autoescape=select_autoescape("html", "jinja2"),
            # Optional: add other env settings like trim_blocks=True, lstrip_blocks=True
        )
        #self.templates = Jinja2Templates(env=env)
        self.templates = Jinja2Blocks(env=env)
        self.pmdb_service = PMDBAPIService(self, self.dpm_manager)
        self.pmui_router = PMDBUIRouter(self, self.dpm_manager)
        self.pmui_crud_router = PMDBCrudRouter(self, self.dpm_manager)
        self.pmui_kanban_router = PMDBKanbanRouter(self, self.dpm_manager)
        self.pmui_notes_router = PMDBNotesRouter(self, self.dpm_manager)
        self.sw_ui_router = SWUIRouter(self, self.dpm_manager)
        self.sw_kanban_router = SWKanbanRouter(self, self.dpm_manager)
        self.sw_criteria_router = SWCriteriaRouter(self, self.dpm_manager)
        self.sw_report_router = SWReportRouter(self, self.dpm_manager)
        self.sw_api_service = SWAPIService(self, self.dpm_manager)
        self.tap_service = TAPAPIService(self)
        self.ui_router = UIRouter(self)
        self.title = "VBoss API"
        self.description = "Task management REST API"
        self.api_version =  "0.1.0"
        self.app = FastAPI(title=self.title,
                           description=self.description,
                           version=self.api_version,
                           lifespan=self.lifespan)
        self.app.include_router(self.ui_router.become_router())
        self.app.include_router(self.pmdb_service.become_router(), prefix="/pm/api")
        self.app.include_router(self.sw_api_service.become_router(), prefix="/pm/api")
        self.app.include_router(self.pmui_router.become_router(), prefix="/pm")
        self.app.include_router(self.pmui_crud_router.become_router())
        self.app.include_router(self.pmui_kanban_router.become_router())
        self.app.include_router(self.pmui_notes_router.become_router())
        self.app.include_router(self.sw_kanban_router.become_router())
        self.app.include_router(self.sw_criteria_router.become_router())
        self.app.include_router(self.sw_report_router.become_router())
        self.app.include_router(self.sw_ui_router.become_router())
        self.app.include_router(self.tap_service.become_router(), prefix="/tap/api")
        self.tap_focus = None

    def add_router(self, router):
        self.app.include_router(router)

    async def shutdown(self):
        await self.dpm_manager.shutdown()
        
    @asynccontextmanager
    async def lifespan(self, app: FastAPI):
        """Application lifespan handler for startup/shutdown."""
        # Startup
        yield
        # Shutdown
        await self.shutdown()
