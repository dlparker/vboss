import logging
from pathlib import Path
from datetime import datetime
import time
import asyncio
from fastapi.templating import Jinja2Templates
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
logger = logging.getLogger("UIRouter")

def format_timestamp(ts):
    """Format Unix timestamp as readable datetime."""
    if ts is None:
        return None
    return datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')

def time_ago(ts):
    """Format Unix timestamp as relative time (e.g., '2 seconds ago')."""
    if ts is None:
        return None
    elapsed = time.time() - ts
    if elapsed < 60:
        return f"{int(elapsed)}s ago"
    elif elapsed < 3600:
        return f"{int(elapsed / 60)}m ago"
    elif elapsed < 86400:
        return f"{int(elapsed / 3600)}h ago"
    else:
        return f"{int(elapsed / 86400)}d ago"
    
class UIRouter:
    """Router for HTML UI pages using HTMX, Tailwind CSS, and daisyUI."""

    def __init__(self, server):
        self.server = server
        # Set up Jinja2 templates
        templates_dir = Path(__file__).parent / "templates"
        self.templates = Jinja2Templates(directory=str(templates_dir))
        # Add custom filters
        self.templates.env.filters['format_timestamp'] = format_timestamp
        self.templates.env.filters['time_ago'] = time_ago

    async def _get_status_data(self):
        return {
            "status": "running",
        }

    def become_router(self):
        router = APIRouter()

        @router.get("/", response_class=HTMLResponse)
        async def home(request: Request):
            """Render the home page."""
            return self.templates.TemplateResponse(
                "home.html",
                {"request": request}
            )

        @router.get("/ui/status-partial", response_class=HTMLResponse)
        async def status_partial(request: Request):
            """Return partial HTML for status display (for HTMX)."""
            # Get status from the server's index_router
            status_data = await self._get_status_data()
            return self.templates.TemplateResponse(
                "status_partial.html",
                {"request": request, "status": status_data}
            )

        # ====================================================================
        # Tree View Routes
        # ====================================================================

        @router.get("/tree", response_class=HTMLResponse)
        async def tree_page(request: Request):
            """Render the tree view page."""
            return self.templates.TemplateResponse(
                "tree.html",
                {"request": request}
            )

        @router.get("/ui/tree/domains", response_class=HTMLResponse)
        async def tree_domains(request: Request):
            """Return domains list for tree view."""
            api = self.server.kboard_service
            domains = [
                {"name": name, "description": item.get("description")}
                for name, item in api.domains.items()
            ]
            return self.templates.TemplateResponse(
                "tree_domains.html",
                {"request": request, "domains": domains}
            )

        @router.get("/ui/tree/domain/{domain}/projects", response_class=HTMLResponse)
        async def tree_domain_projects(request: Request, domain: str):
            """Return projects for a domain."""
            api = self.server.kboard_service
            db = api._get_db(domain)
            projects = db.get_projects()
            return self.templates.TemplateResponse(
                "tree_projects.html",
                {
                    "request": request,
                    "domain": domain,
                    "projects": projects
                }
            )

        @router.get("/ui/tree/domain/{domain}/project/{project_id}/children", response_class=HTMLResponse)
        async def tree_project_children(request: Request, domain: str, project_id: int):
            """Return phases and tasks for a project."""
            api = self.server.kboard_service
            db = api._get_db(domain)
            project = db.get_project_by_id(project_id)
            if not project:
                raise HTTPException(status_code=404, detail="Project not found")

            phases = project.get_phases()
            # Get tasks that are directly in the project (not in a phase)
            all_tasks = project.get_tasks()
            direct_tasks = [t for t in all_tasks if t.phase_id is None]

            return self.templates.TemplateResponse(
                "tree_project_children.html",
                {
                    "request": request,
                    "domain": domain,
                    "project": project,
                    "phases": phases,
                    "tasks": direct_tasks
                }
            )

        @router.get("/ui/tree/domain/{domain}/phase/{phase_id}/tasks", response_class=HTMLResponse)
        async def tree_phase_tasks(request: Request, domain: str, phase_id: int):
            """Return tasks for a phase."""
            api = self.server.kboard_service
            db = api._get_db(domain)
            phase = db.get_phase_by_id(phase_id)
            if not phase:
                raise HTTPException(status_code=404, detail="Phase not found")

            tasks = phase.get_tasks()
            return self.templates.TemplateResponse(
                "tree_tasks.html",
                {
                    "request": request,
                    "domain": domain,
                    "phase": phase,
                    "tasks": tasks
                }
            )

        return router
