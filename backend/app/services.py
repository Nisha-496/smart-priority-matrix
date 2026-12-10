"""Joins the pure rules to the database."""
from datetime import date

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .logic import dependencies as deps
from .logic import risk as risk_rules
from .logic import scoring
from .models import AuditLog, PriorityAssessment, Risk, Task, TaskDependency

CLOSED = ("Done", "Cancelled")


def project_tasks(db: Session, project_id: int) -> list[Task]:
    return list(db.scalars(select(Task).where(Task.project_id == project_id).order_by(Task.id)))


def project_edges(db: Session, project_id: int) -> list[TaskDependency]:
    query = (
        select(TaskDependency)
        .join(Task, Task.id == TaskDependency.successor_id)
        .where(Task.project_id == project_id)
        .order_by(TaskDependency.id)
    )
    return list(db.scalars(query))


def get_task(db: Session, project_id: int, task_id: int) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.project_id != project_id:
        raise HTTPException(404, "Task not found")
    return task


def task_views(db: Session, project, today: date | None = None) -> list[dict]:
    """Every task with its calculated score, quadrant and blocked state, best first."""
    today = today or date.today()
    tasks = project_tasks(db, project.id)
    by_id = {t.id: t for t in tasks}
    edges = [(e.predecessor_id, e.successor_id) for e in project_edges(db, project.id)]
    views = []
    for t in tasks:
        is_open = t.status not in CLOSED
        waiting = [i for i in deps.downstream(t.id, edges) if by_id[i].status not in CLOSED]
        blockers = [a for a, b in edges if b == t.id and by_id[a].status not in CLOSED]
        score, breakdown = scoring.score_task(
            t.importance, t.urgency, t.business_impact, t.due_date, today,
            len(waiting) if is_open else 0, project.scoring_config,
        )
        calculated_quadrant = scoring.quadrant_for(t.importance, t.urgency, project.scoring_config)
        calculated_priority = scoring.priority_label(score)
        days_left = (t.due_date - today).days if t.due_date else None
        views.append({
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "importance": t.importance,
            "urgency": t.urgency,
            "business_impact": t.business_impact,
            "effort_hours": t.effort_hours,
            "due_date": t.due_date.isoformat() if t.due_date else None,
            "status": t.status,
            "score": score,
            "breakdown": breakdown,
            "calculated_quadrant": calculated_quadrant,
            "quadrant": t.quadrant_override or calculated_quadrant,
            "quadrant_overridden": t.quadrant_override is not None,
            "calculated_priority": calculated_priority,
            "priority": t.priority_override or calculated_priority,
            "priority_overridden": t.priority_override is not None,
            "days_left": days_left,
            "overdue": is_open and days_left is not None and days_left < 0,
            "blocked": is_open and bool(blockers),
            "blocked_by": blockers if is_open else [],
            "blocking_count": len(waiting) if is_open else 0,
            "waiting_ids": waiting if is_open else [],
            "urgency_hint": is_open and days_left is not None and days_left <= 2 and t.urgency < 4,
        })
    order = {"High": 0, "Medium": 1, "Low": 2}
    # Open first, then the human's priority, then score; smaller effort breaks ties.
    views.sort(key=lambda v: (v["status"] in CLOSED, order[v["priority"]], -v["score"],
                              v["effort_hours"] or float("inf"), v["id"]))
    return views


def risk_view(r: Risk) -> dict:
    value = risk_rules.severity(r.probability, r.impact)
    return {
        "id": r.id, "code": f"R-{r.id:02d}", "title": r.title, "description": r.description,
        "probability": r.probability, "impact": r.impact, "severity": value,
        "level": risk_rules.level(value), "owner": r.owner, "mitigation": r.mitigation,
        "status": r.status, "task_id": r.task_id,
    }


def snapshot_priorities(db: Session, project) -> None:
    """Save a history row for each task whose score, quadrant or priority changed."""
    db.flush()
    for view in task_views(db, project):
        last = db.scalars(
            select(PriorityAssessment)
            .where(PriorityAssessment.task_id == view["id"])
            .order_by(PriorityAssessment.id.desc())
            .limit(1)
        ).first()
        current = (view["score"], view["quadrant"], view["priority"])
        if last is None or (last.score, last.quadrant, last.priority) != current:
            db.add(PriorityAssessment(
                task_id=view["id"], importance=view["importance"], urgency=view["urgency"],
                score=view["score"], quadrant=view["quadrant"], priority=view["priority"],
            ))


def audit(db: Session, project_id, user_id, entity, entity_id, action, changes=None):
    db.add(AuditLog(project_id=project_id, user_id=user_id, entity=entity,
                    entity_id=entity_id, action=action, changes=changes or {}))


def apply_changes(obj, data: dict) -> dict:
    """Update an object and return what actually changed, for the audit log."""
    changes = {}
    for key, value in data.items():
        old = getattr(obj, key)
        if old != value:
            changes[key] = [str(old), str(value)]
            setattr(obj, key, value)
    return changes
