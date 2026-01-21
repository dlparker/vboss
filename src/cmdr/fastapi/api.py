"""REST API router with CRUD operations for task management."""
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel

from cmdr.store.models import ModelDB
from cmdr.fastapi.deps import get_db


router = APIRouter(prefix="/api", tags=["api"])


# ============================================================================
# Pydantic models for request/response
# ============================================================================

class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    parent_id: Optional[int] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    parent_id: Optional[int] = None


class ProjectResponse(BaseModel):
    project_id: int
    name: str
    description: Optional[str]
    parent_id: Optional[int]
    save_time: Optional[datetime]

    class Config:
        from_attributes = True


class PhaseCreate(BaseModel):
    name: str
    description: Optional[str] = None
    project_id: int
    follows_id: Optional[int] = None


class PhaseUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    follows_id: Optional[int] = None


class PhaseResponse(BaseModel):
    phase_id: int
    name: str
    description: Optional[str]
    project_id: int
    follows_id: Optional[int]
    save_time: Optional[datetime]

    class Config:
        from_attributes = True


class TaskCreate(BaseModel):
    name: str
    description: Optional[str] = None
    status: str = "ToDo"
    project_id: Optional[int] = None
    phase_id: Optional[int] = None


class TaskUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    project_id: Optional[int] = None
    phase_id: Optional[int] = None


class TaskResponse(BaseModel):
    task_id: int
    name: str
    description: Optional[str]
    status: str
    project_id: Optional[int]
    phase_id: Optional[int]
    save_time: Optional[datetime]

    class Config:
        from_attributes = True


class BlockerCreate(BaseModel):
    blocked_task_id: int
    blocking_task_id: int


class BlockerResponse(BaseModel):
    task_id: int
    name: str
    status: str


# ============================================================================
# Project endpoints
# ============================================================================

@router.get("/projects", response_model=list[ProjectResponse])
def list_projects(
    parent_id: Optional[int] = None,
    db: ModelDB = Depends(get_db)
):
    """List all projects, optionally filtered by parent."""
    if parent_id is not None:
        projects = db.get_projects_by_parent_id(parent_id)
    else:
        projects = db.get_projects()
    return [ProjectResponse(
        project_id=p.project_id,
        name=p.name,
        description=p.description,
        parent_id=p.parent_id,
        save_time=p.save_time
    ) for p in projects]


@router.get("/projects/{project_id}", response_model=ProjectResponse)
def get_project(project_id: int, db: ModelDB = Depends(get_db)):
    """Get a project by ID."""
    project = db.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectResponse(
        project_id=project.project_id,
        name=project.name,
        description=project.description,
        parent_id=project.parent_id,
        save_time=project.save_time
    )


@router.post("/projects", response_model=ProjectResponse, status_code=201)
def create_project(data: ProjectCreate, db: ModelDB = Depends(get_db)):
    """Create a new project."""
    try:
        project = db.add_project(
            name=data.name,
            description=data.description,
            parent_id=data.parent_id
        )
        return ProjectResponse(
            project_id=project.project_id,
            name=project.name,
            description=project.description,
            parent_id=project.parent_id,
            save_time=project.save_time
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/projects/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    data: ProjectUpdate,
    db: ModelDB = Depends(get_db)
):
    """Update a project."""
    project = db.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if data.name is not None:
        project.name = data.name
    if data.description is not None:
        project.description = data.description
    if data.parent_id is not None:
        project.parent_id = data.parent_id

    try:
        project.save()
        return ProjectResponse(
            project_id=project.project_id,
            name=project.name,
            description=project.description,
            parent_id=project.parent_id,
            save_time=project.save_time
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/projects/{project_id}", status_code=204)
def delete_project(project_id: int, db: ModelDB = Depends(get_db)):
    """Delete a project."""
    project = db.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    project.delete_from_db()


@router.get("/projects/{project_id}/phases", response_model=list[PhaseResponse])
def list_project_phases(project_id: int, db: ModelDB = Depends(get_db)):
    """List phases for a project in order."""
    project = db.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    phases = project.get_phases()
    return [PhaseResponse(
        phase_id=p.phase_id,
        name=p.name,
        description=p.description,
        project_id=p.project_id,
        follows_id=p.follows_id,
        save_time=p.save_time
    ) for p in phases]


@router.get("/projects/{project_id}/tasks", response_model=list[TaskResponse])
def list_project_tasks(project_id: int, db: ModelDB = Depends(get_db)):
    """List tasks for a project."""
    project = db.get_project_by_id(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    tasks = project.get_tasks()
    return [TaskResponse(
        task_id=t.task_id,
        name=t.name,
        description=t.description,
        status=t.status,
        project_id=t.project_id,
        phase_id=t.phase_id,
        save_time=t.save_time
    ) for t in tasks]


# ============================================================================
# Phase endpoints
# ============================================================================

@router.get("/phases", response_model=list[PhaseResponse])
def list_phases(
    project_id: Optional[int] = None,
    db: ModelDB = Depends(get_db)
):
    """List phases, optionally filtered by project."""
    if project_id is not None:
        phases = db.get_phases_by_project_id(project_id)
    else:
        # Get all phases from all projects
        phases = []
        for project in db.get_projects():
            phases.extend(project.get_phases())
    return [PhaseResponse(
        phase_id=p.phase_id,
        name=p.name,
        description=p.description,
        project_id=p.project_id,
        follows_id=p.follows_id,
        save_time=p.save_time
    ) for p in phases]


@router.get("/phases/{phase_id}", response_model=PhaseResponse)
def get_phase(phase_id: int, db: ModelDB = Depends(get_db)):
    """Get a phase by ID."""
    phase = db.get_phase_by_id(phase_id)
    if not phase:
        raise HTTPException(status_code=404, detail="Phase not found")
    return PhaseResponse(
        phase_id=phase.phase_id,
        name=phase.name,
        description=phase.description,
        project_id=phase.project_id,
        follows_id=phase.follows_id,
        save_time=phase.save_time
    )


@router.post("/phases", response_model=PhaseResponse, status_code=201)
def create_phase(data: PhaseCreate, db: ModelDB = Depends(get_db)):
    """Create a new phase."""
    try:
        phase = db.add_phase(
            name=data.name,
            description=data.description,
            project_id=data.project_id,
            follows_id=data.follows_id
        )
        return PhaseResponse(
            phase_id=phase.phase_id,
            name=phase.name,
            description=phase.description,
            project_id=phase.project_id,
            follows_id=phase.follows_id,
            save_time=phase.save_time
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/phases/{phase_id}", response_model=PhaseResponse)
def update_phase(
    phase_id: int,
    data: PhaseUpdate,
    db: ModelDB = Depends(get_db)
):
    """Update a phase."""
    phase = db.get_phase_by_id(phase_id)
    if not phase:
        raise HTTPException(status_code=404, detail="Phase not found")

    if data.name is not None:
        phase.name = data.name
    if data.description is not None:
        phase.description = data.description
    if data.follows_id is not None:
        phase.follows_id = data.follows_id

    try:
        phase.save()
        # Refresh to get updated follows_id
        phase = db.get_phase_by_id(phase_id)
        return PhaseResponse(
            phase_id=phase.phase_id,
            name=phase.name,
            description=phase.description,
            project_id=phase.project_id,
            follows_id=phase.follows_id,
            save_time=phase.save_time
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/phases/{phase_id}", status_code=204)
def delete_phase(phase_id: int, db: ModelDB = Depends(get_db)):
    """Delete a phase."""
    phase = db.get_phase_by_id(phase_id)
    if not phase:
        raise HTTPException(status_code=404, detail="Phase not found")
    phase.delete_from_db()


@router.get("/phases/{phase_id}/tasks", response_model=list[TaskResponse])
def list_phase_tasks(phase_id: int, db: ModelDB = Depends(get_db)):
    """List tasks for a phase."""
    phase = db.get_phase_by_id(phase_id)
    if not phase:
        raise HTTPException(status_code=404, detail="Phase not found")
    tasks = phase.get_tasks()
    return [TaskResponse(
        task_id=t.task_id,
        name=t.name,
        description=t.description,
        status=t.status,
        project_id=t.project_id,
        phase_id=t.phase_id,
        save_time=t.save_time
    ) for t in tasks]


# ============================================================================
# Task endpoints
# ============================================================================

@router.get("/tasks", response_model=list[TaskResponse])
def list_tasks(
    status: Optional[str] = None,
    project_id: Optional[int] = None,
    phase_id: Optional[int] = None,
    db: ModelDB = Depends(get_db)
):
    """List tasks with optional filters."""
    if status is not None:
        tasks = db.get_tasks_by_status(status)
    elif project_id is not None:
        tasks = db.get_tasks_by_project_id(project_id)
    elif phase_id is not None:
        tasks = db.get_tasks_by_phase_id(phase_id)
    else:
        tasks = db.get_tasks()
    return [TaskResponse(
        task_id=t.task_id,
        name=t.name,
        description=t.description,
        status=t.status,
        project_id=t.project_id,
        phase_id=t.phase_id,
        save_time=t.save_time
    ) for t in tasks]


@router.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: ModelDB = Depends(get_db)):
    """Get a task by ID."""
    task = db.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskResponse(
        task_id=task.task_id,
        name=task.name,
        description=task.description,
        status=task.status,
        project_id=task.project_id,
        phase_id=task.phase_id,
        save_time=task.save_time
    )


@router.post("/tasks", response_model=TaskResponse, status_code=201)
def create_task(data: TaskCreate, db: ModelDB = Depends(get_db)):
    """Create a new task."""
    try:
        task = db.add_task(
            name=data.name,
            description=data.description,
            status=data.status,
            project_id=data.project_id,
            phase_id=data.phase_id
        )
        return TaskResponse(
            task_id=task.task_id,
            name=task.name,
            description=task.description,
            status=task.status,
            project_id=task.project_id,
            phase_id=task.phase_id,
            save_time=task.save_time
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    data: TaskUpdate,
    db: ModelDB = Depends(get_db)
):
    """Update a task."""
    task = db.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if data.name is not None:
        task.name = data.name
    if data.description is not None:
        task.description = data.description
    if data.status is not None:
        task.status = data.status
    if data.project_id is not None:
        task.project_id = data.project_id
    if data.phase_id is not None:
        task.phase_id = data.phase_id

    try:
        task.save()
        return TaskResponse(
            task_id=task.task_id,
            name=task.name,
            description=task.description,
            status=task.status,
            project_id=task.project_id,
            phase_id=task.phase_id,
            save_time=task.save_time
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, db: ModelDB = Depends(get_db)):
    """Delete a task."""
    task = db.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    task.delete_from_db()


# ============================================================================
# Blocker endpoints
# ============================================================================

@router.get("/tasks/{task_id}/blockers", response_model=list[BlockerResponse])
def list_task_blockers(
    task_id: int,
    include_done: bool = False,
    db: ModelDB = Depends(get_db)
):
    """List tasks that block this task."""
    task = db.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    blockers = task.get_blockers(only_not_done=not include_done)
    return [BlockerResponse(
        task_id=b.task_id,
        name=b.name,
        status=b.status
    ) for b in blockers]


@router.post("/tasks/{task_id}/blockers", status_code=201)
def add_blocker(
    task_id: int,
    data: BlockerCreate,
    db: ModelDB = Depends(get_db)
):
    """Add a blocker to a task."""
    if task_id != data.blocked_task_id:
        raise HTTPException(
            status_code=400,
            detail="URL task_id must match blocked_task_id"
        )

    blocked_task = db.get_task_by_id(data.blocked_task_id)
    if not blocked_task:
        raise HTTPException(status_code=404, detail="Blocked task not found")

    blocking_task = db.get_task_by_id(data.blocking_task_id)
    if not blocking_task:
        raise HTTPException(status_code=404, detail="Blocking task not found")

    try:
        blocked_task.add_blocker(blocking_task)
        return {"message": "Blocker added"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/tasks/{task_id}/blockers/{blocker_id}", status_code=204)
def remove_blocker(
    task_id: int,
    blocker_id: int,
    db: ModelDB = Depends(get_db)
):
    """Remove a blocker from a task."""
    task = db.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    blocker_task = db.get_task_by_id(blocker_id)
    if not blocker_task:
        raise HTTPException(status_code=404, detail="Blocker task not found")

    task.delete_blocker(blocker_task)


@router.get("/tasks/{task_id}/blocks", response_model=list[BlockerResponse])
def list_tasks_blocked_by(task_id: int, db: ModelDB = Depends(get_db)):
    """List tasks that are blocked by this task."""
    task = db.get_task_by_id(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    blocked = task.blocks_tasks()
    return [BlockerResponse(
        task_id=b.task_id,
        name=b.name,
        status=b.status
    ) for b in blocked]
