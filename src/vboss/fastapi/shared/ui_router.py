import logging
from pathlib import Path
from datetime import datetime
import time
import asyncio
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse

logger = logging.getLogger("UIRouter")


class UIRouter:

    def __init__(self, server):
        self.server = server
        self.templates = server.templates
        self.dpm_manager = server.dpm_manager

    async def _get_status_data(self):
        return {
            "status": "running",
        }

    def become_router(self):
        router = APIRouter()

        @router.get("/", response_class=HTMLResponse, name="ui:home")
        async def home(request: Request):
            """Render the home page."""
            return self.templates.TemplateResponse(
                "home.html",
                {"request": request}
            )

        @router.get("/status-partial", response_class=HTMLResponse, name="ui:status-partial")
        async def status_partial(request: Request):
            """Return partial HTML for status display (for HTMX)."""
            status_data = await self._get_status_data()
            return self.templates.TemplateResponse(
                "status_partial.html",
                {"request": request, "status": status_data}
            )

        @router.get("/TAP/task", response_class=HTMLResponse, name="pm:tap-task") 
        async def tap_task(request: Request):
            from vboss.fastapi.server import TAPFocus
            if self.server.tap_focus is None:
                domain = self.dpm_manager.get_default_domain()
                db = self.dpm_manager.get_db_for_domain(domain)
                f_dict = dict(domain=domain, url_name="pm:", task_id=1)
                focus = self.server.tap_focus = TAPFocus(state=f_dict)
            else:
                focus = self.server.tap_focus
                db = self.dpm_manager.get_db_for_domain(focus.state['domain'])
            task = db.get_task_by_id(focus.state['task_id'])
            if not task:
                raise HTTPException(status_code=404, detail="Task not found")

            return self.templates.TemplateResponse(
                "tap_dpm_task.html",
                {
                    "request": request,
                    "domain": focus.state['domain'],
                    "task": task
                }
            )
        
        return router
