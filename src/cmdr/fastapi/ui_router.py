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
        self.domain_catalog = server.domain_catalog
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

        @router.get("/", response_class=HTMLResponse, name="ui:home")
        async def home(request: Request):
            """Render the home page."""
            return self.templates.TemplateResponse(
                "home.html",
                {"request": request}
            )

        @router.get("/ui/status-partial", response_class=HTMLResponse, name="ui:status-partial")
        async def status_partial(request: Request):
            """Return partial HTML for status display (for HTMX)."""
            status_data = await self._get_status_data()
            return self.templates.TemplateResponse(
                "status_partial.html",
                {"request": request, "status": status_data}
            )

        # ====================================================================
        # Tree View Routes — PM section
        # ====================================================================

        @router.get("/ui/domains", response_class=HTMLResponse, name="pm:domains")
        async def pm_domains(request: Request):
            """Return domains list for tree view."""
            domains = [
                {"name": name, "description": item.description}
                for name, item in self.domain_catalog.pmdb_domains.items()
            ]
            return self.templates.TemplateResponse(
                "pm_domains.html",
                {"request": request, "domains": domains}
            )

        @router.get("/ui/TAP/task", response_class=HTMLResponse, name="pm:tap-task") 
        async def tap_task(request: Request):
            from cmdr.fastapi.app import TAPFocus
            if self.server.tap_focus is None:
                domain = next(iter(self.domain_catalog.pmdb_domains))
                db = self.domain_catalog.pmdb_domains[domain].db
                f_dict = dict(domain=domain, url_name="pm:", task_id=1)
                focus = self.server.tap_focus = TAPFocus(state=f_dict)
            else:
                focus = self.server.tap_focus
                db = self.domain_catalog.pmdb_domains[focus.state['domain']].db
            task = db.get_task_by_id(focus.state['task_id'])
            if not task:
                raise HTTPException(status_code=404, detail="Task not found")
            
            return self.templates.TemplateResponse(
                "tap_focus.html",
                {
                    "request": request,
                    "domain": focus.state['domain'],
                    "task": task
                }
            )

        @router.get("/ui/pm/{domain}/projects", response_class=HTMLResponse, name="pm:domain-projects")
        async def pm_projects(request: Request, domain: str):
            """Return projects for a domain."""
            db = self.domain_catalog.pmdb_domains[domain].db
            projects = db.get_projects()
            return self.templates.TemplateResponse(
                "pm_projects.html",
                {
                    "request": request,
                    "domain": domain,
                    "projects": projects
                }
            )

        @router.get("/ui/pm/{domain}/project/{project_id}/children", response_class=HTMLResponse, name="pm:project-children")
        async def pm_project_children(request: Request, domain: str, project_id: int):
            """Return phases and tasks for a project."""
            db = self.domain_catalog.pmdb_domains[domain].db
            project = db.get_project_by_id(project_id)
            if not project:
                raise HTTPException(status_code=404, detail="Project not found")

            phases = project.get_phases()
            all_tasks = project.get_tasks()
            direct_tasks = [t for t in all_tasks if t.phase_id is None]

            return self.templates.TemplateResponse(
                "pm_project_children.html",
                {
                    "request": request,
                    "domain": domain,
                    "project": project,
                    "phases": phases,
                    "tasks": direct_tasks
                }
            )

        @router.get("/ui/pm/{domain}/phase/{phase_id}/tasks", response_class=HTMLResponse, name="pm:phase-tasks")
        async def pm_phase_tasks(request: Request, domain: str, phase_id: int):
            """Return tasks for a phase."""
            db = self.domain_catalog.pmdb_domains[domain].db
            phase = db.get_phase_by_id(phase_id)
            if not phase:
                raise HTTPException(status_code=404, detail="Phase not found")

            tasks = phase.get_tasks()
            return self.templates.TemplateResponse(
                "pm_tasks.html",
                {
                    "request": request,
                    "domain": domain,
                    "phase": phase,
                    "tasks": tasks
                }
            )

        @router.get("/ui/pm/{domain}/phase/{phase_id}/tasks-partial", response_class=HTMLResponse, name="pm:phase-tasks-partial")
        async def pm_phase_tasks(request: Request, domain: str, phase_id: int):
            db = self.domain_catalog.pmdb_domains[domain].db
            phase = db.get_phase_by_id(phase_id)
            if not phase:
                raise HTTPException(status_code=404, detail="Phase not found")

            tasks = phase.get_tasks()
            return self.templates.TemplateResponse(
                "pm_tasks_partial.html",
                {
                    "request": request,
                    "domain": domain,
                    "phase": phase,
                    "tasks": tasks
                }
            )

        @router.get("/ui/pm/{domain}/task/{task_id}", response_class=HTMLResponse, name="pm:task-detail")
        async def pm_task(request: Request, domain: str, task_id: int):
            """Return detail view for a single task."""
            db = self.domain_catalog.pmdb_domains[domain].db
            task = db.get_task_by_id(task_id)
            if not task:
                raise HTTPException(status_code=404, detail="Task not found")

            return self.templates.TemplateResponse(
                "pm_task.html",
                {
                    "request": request,
                    "domain": domain,
                    "task": task
                }
            )

        @router.get("/ui/pm/{domain}/task/{task_id}/partial", response_class=HTMLResponse, name="pm:task-detail-partial")
        async def pm_task(request: Request, domain: str, task_id: int):
            db = self.domain_catalog.pmdb_domains[domain].db
            task = db.get_task_by_id(task_id)
            if not task:
                raise HTTPException(status_code=404, detail="Task not found")

            return self.templates.TemplateResponse(
                "pm_task_partial.html",
                {
                    "request": request,
                    "domain": domain,
                    "task": task
                }
            )

        return router
