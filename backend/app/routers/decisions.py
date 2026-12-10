"""AI recommendations, the human decision on them, and history."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import services
from ..ai import advisor
from ..database import get_db
from ..models import AIRecommendation, AuditLog, DecisionLog, Project
from ..schemas import AskIn, DecideIn
from ..security import owned_project
from .risks import all_risks, limit_ai

router = APIRouter(prefix="/api/projects/{project_id}", tags=["decisions"])


def recommendation_view(r: AIRecommendation) -> dict:
    return {"id": r.id, "question": r.question, "source": r.source, "summary": r.summary,
            "notice": r.notice, "items": r.items, "created_at": r.created_at.isoformat() + "Z"}


@router.post("/recommendations", status_code=201)
def ask(data: AskIn, project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    tasks = [t for t in services.task_views(db, project) if t["status"] not in services.CLOSED]
    if not tasks:
        raise HTTPException(400, "Add at least one open task first")
    limit_ai(data, project)
    risks = [r for r in all_risks(db, project.id) if r["status"] != "Closed"]
    advice, source, notice = advisor.recommend(data.question, tasks, risks, data.use_ai)
    by_id = {t["id"]: t for t in tasks}
    items = [{**i.model_dump(), "title": by_id[i.task_id]["title"],
              "facts": advisor.task_facts(by_id[i.task_id]), "status": "pending"} for i in advice.items]
    record = AIRecommendation(project_id=project.id, question=data.question, source=source,
                              summary=advice.summary, notice=notice, items=items)
    db.add(record)
    db.commit()
    return recommendation_view(record)


@router.get("/recommendations")
def history(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    query = (select(AIRecommendation).where(AIRecommendation.project_id == project.id)
             .order_by(AIRecommendation.id.desc()).limit(20))
    return [recommendation_view(r) for r in db.scalars(query)]


@router.post("/recommendations/{recommendation_id}/decide")
def decide(recommendation_id: int, data: DecideIn, project: Project = Depends(owned_project),
           db: Session = Depends(get_db)):
    record = db.get(AIRecommendation, recommendation_id)
    if record is None or record.project_id != project.id:
        raise HTTPException(404, "Recommendation not found")
    item = next((i for i in record.items if i["task_id"] == data.task_id), None)
    if item is None:
        raise HTTPException(404, "This task is not part of the recommendation")
    if item["status"] != "pending":
        raise HTTPException(409, "You already decided on this suggestion")

    task = services.get_task(db, project.id, data.task_id)
    current = next(v for v in services.task_views(db, project) if v["id"] == task.id)["priority"]
    if data.action == "accepted":
        final = item["suggested_priority"]
    elif data.action == "edited":
        final = data.final_priority
    else:
        final = current

    if data.action != "rejected":  # only a human action changes a task
        task.priority_override = final

    db.add(DecisionLog(
        project_id=project.id, task_id=task.id, task_title=task.title, user_id=project.owner_id,
        recommendation_id=record.id, field="priority", original_value=current,
        suggested_value=item["suggested_priority"], final_value=final,
        action=data.action, reason=data.reason,
    ))
    # Assign a new list so SQLAlchemy notices the JSON change.
    record.items = [{**i, "status": data.action} if i["task_id"] == data.task_id else i
                    for i in record.items]
    services.snapshot_priorities(db, project)
    db.commit()
    return recommendation_view(record)


@router.get("/decisions")
def decisions(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    query = (select(DecisionLog).where(DecisionLog.project_id == project.id)
             .order_by(DecisionLog.id.desc()))
    return [{
        "id": d.id, "task_id": d.task_id, "task_title": d.task_title, "field": d.field,
        "original_value": d.original_value, "suggested_value": d.suggested_value,
        "final_value": d.final_value, "action": d.action, "reason": d.reason,
        "created_at": d.created_at.isoformat() + "Z",
    } for d in db.scalars(query)]


@router.get("/audit")
def audit_trail(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    query = (select(AuditLog).where(AuditLog.project_id == project.id)
             .order_by(AuditLog.id.desc()).limit(200))
    return [{"id": a.id, "entity": a.entity, "entity_id": a.entity_id, "action": a.action,
             "changes": a.changes, "created_at": a.created_at.isoformat() + "Z"}
            for a in db.scalars(query)]
