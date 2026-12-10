"""Tasks, manual overrides and dependencies."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import services
from ..database import get_db
from ..logic import dependencies as deps
from ..models import DecisionLog, Project, Task, TaskDependency, now
from ..schemas import DependencyIn, OverrideIn, TaskIn
from ..security import owned_project

router = APIRouter(prefix="/api/projects/{project_id}", tags=["tasks"])


def one_view(db, project, task_id):
    return next(v for v in services.task_views(db, project) if v["id"] == task_id)


@router.get("/tasks")
def list_tasks(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    return services.task_views(db, project)


@router.post("/tasks", status_code=201)
def create_task(data: TaskIn, project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    task = Task(project_id=project.id, **data.model_dump())
    task.completed_at = now() if task.status == "Done" else None
    db.add(task)
    db.flush()
    services.audit(db, project.id, project.owner_id, "task", task.id, "created", {"title": task.title})
    services.snapshot_priorities(db, project)
    db.commit()
    return one_view(db, project, task.id)


@router.put("/tasks/{task_id}")
def update_task(task_id: int, data: TaskIn, project: Project = Depends(owned_project),
                db: Session = Depends(get_db)):
    task = services.get_task(db, project.id, task_id)
    changes = services.apply_changes(task, data.model_dump())
    if "status" in changes:
        task.completed_at = now() if task.status == "Done" else None
    if changes:
        services.audit(db, project.id, project.owner_id, "task", task.id, "updated", changes)
        services.snapshot_priorities(db, project)
    db.commit()
    return one_view(db, project, task.id)


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    task = services.get_task(db, project.id, task_id)
    services.audit(db, project.id, project.owner_id, "task", task.id, "deleted", {"title": task.title})
    db.delete(task)
    services.snapshot_priorities(db, project)
    db.commit()


@router.post("/tasks/{task_id}/override")
def override(task_id: int, data: OverrideIn, project: Project = Depends(owned_project),
             db: Session = Depends(get_db)):
    task = services.get_task(db, project.id, task_id)
    before = one_view(db, project, task_id)
    setattr(task, f"{data.field}_override", data.value)
    final = data.value or before[f"calculated_{data.field}"]
    db.add(DecisionLog(
        project_id=project.id, task_id=task.id, task_title=task.title, user_id=project.owner_id,
        field=data.field, original_value=before[data.field], final_value=final,
        action="manual", reason=data.reason,
    ))
    services.snapshot_priorities(db, project)
    db.commit()
    return one_view(db, project, task_id)


@router.get("/dependencies")
def list_dependencies(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    tasks = {t.id: t for t in services.project_tasks(db, project.id)}
    result = []
    for e in services.project_edges(db, project.id):
        before, after = tasks[e.predecessor_id], tasks[e.successor_id]
        conflict = bool(
            before.due_date and after.due_date and before.due_date > after.due_date
            and before.status not in services.CLOSED and after.status not in services.CLOSED
        )
        result.append({"id": e.id, "predecessor_id": before.id, "successor_id": after.id,
                       "deadline_conflict": conflict})
    return result


@router.post("/dependencies", status_code=201)
def add_dependency(data: DependencyIn, project: Project = Depends(owned_project),
                   db: Session = Depends(get_db)):
    services.get_task(db, project.id, data.predecessor_id)
    services.get_task(db, project.id, data.successor_id)
    edges = [(e.predecessor_id, e.successor_id) for e in services.project_edges(db, project.id)]
    if (data.predecessor_id, data.successor_id) in edges:
        raise HTTPException(409, "This dependency already exists")
    if deps.creates_cycle(edges, data.predecessor_id, data.successor_id):
        raise HTTPException(409, "Not allowed: this would create a circular dependency")
    link = TaskDependency(**data.model_dump())
    db.add(link)
    db.flush()
    services.audit(db, project.id, project.owner_id, "dependency", link.id, "created", data.model_dump())
    services.snapshot_priorities(db, project)
    db.commit()
    return {"id": link.id, **data.model_dump()}


@router.delete("/dependencies/{dependency_id}", status_code=204)
def remove_dependency(dependency_id: int, project: Project = Depends(owned_project),
                      db: Session = Depends(get_db)):
    link = next((e for e in services.project_edges(db, project.id) if e.id == dependency_id), None)
    if link is None:
        raise HTTPException(404, "Dependency not found")
    services.audit(db, project.id, project.owner_id, "dependency", link.id, "deleted")
    db.delete(link)
    services.snapshot_priorities(db, project)
    db.commit()


@router.get("/tasks/{task_id}/impact")
def delay_impact(task_id: int, project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    """Which open tasks are affected if this one is late."""
    services.get_task(db, project.id, task_id)
    edges = [(e.predecessor_id, e.successor_id) for e in services.project_edges(db, project.id)]
    views = {v["id"]: v for v in services.task_views(db, project)}
    affected = [views[i] for i in deps.downstream(task_id, edges)]
    return [{"id": v["id"], "title": v["title"], "due_date": v["due_date"], "priority": v["priority"]}
            for v in affected if v["status"] not in services.CLOSED]
