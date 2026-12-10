"""Dashboard numbers, calculated with Pandas."""
from datetime import date

import pandas as pd
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import services
from ..database import get_db
from ..logic.scoring import PRIORITIES, QUADRANTS
from ..models import AIRecommendation, DecisionLog, PriorityAssessment, Project, Task
from ..security import owned_project
from .risks import all_risks

router = APIRouter(prefix="/api/projects/{project_id}", tags=["analytics"])


def counts(series: pd.Series, keys) -> dict:
    found = series.value_counts()
    return {k: int(found.get(k, 0)) for k in keys}


def evaluate_suggestions(db: Session, project_id: int) -> list[dict]:
    """How useful were the suggestions? Judged only by what the user did with them."""
    decided = db.execute(
        select(AIRecommendation.source, DecisionLog.action)
        .join(DecisionLog, DecisionLog.recommendation_id == AIRecommendation.id)
        .where(DecisionLog.project_id == project_id)
    ).all()
    if not decided:
        return []
    result = []
    for source, group in pd.DataFrame(decided, columns=["source", "action"]).groupby("source"):
        found = counts(group["action"], ("accepted", "edited", "rejected"))
        result.append({"source": source, **found,
                       "acceptance_rate": round(100 * found["accepted"] / len(group))})
    return result


@router.get("/analytics")
def analytics(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    views = services.task_views(db, project)
    columns = ["id", "title", "status", "priority", "quadrant", "urgency", "overdue", "blocked",
               "blocking_count", "days_left", "due_date", "score"]
    frame = pd.DataFrame(views, columns=columns)
    open_tasks = frame[~frame["status"].isin(services.CLOSED)]
    risks = [r for r in all_risks(db, project.id) if r["status"] != "Closed"]

    pending = db.scalars(select(AIRecommendation)
                         .where(AIRecommendation.project_id == project.id)
                         .order_by(AIRecommendation.id.desc()).limit(1)).first()
    awaiting = sum(1 for i in pending.items if i["status"] == "pending") if pending else 0

    upcoming = [v for v in views
                if v["status"] not in services.CLOSED and v["days_left"] is not None
                and 0 <= v["days_left"] <= 14]
    upcoming.sort(key=lambda v: v["days_left"])

    bottlenecks = sorted((v for v in views if v["blocking_count"]), key=lambda v: -v["blocking_count"])

    history = db.execute(
        select(PriorityAssessment.created_at, PriorityAssessment.task_id, PriorityAssessment.priority)
        .join(Task, Task.id == PriorityAssessment.task_id)
        .where(Task.project_id == project.id)
        .order_by(PriorityAssessment.id)
    ).all()
    trend = []
    if history:
        rows = pd.DataFrame(history, columns=["created_at", "task_id", "priority"])
        previous = rows.groupby("task_id")["priority"].shift()
        changed = rows[previous.notna() & (previous != rows["priority"])]
        by_day = changed.groupby(changed["created_at"].dt.date).size()
        trend = [{"date": day.isoformat(), "changes": int(n)} for day, n in by_day.items()]

    return {
        "recommendation_evaluation": evaluate_suggestions(db, project.id),
        "today": date.today().isoformat(),
        "totals": {
            "tasks": len(frame),
            "open": len(open_tasks),
            "done": int((frame["status"] == "Done").sum()),
            "high_priority": int((open_tasks["priority"] == "High").sum()),
            "urgent": int((open_tasks["urgency"] >= project.scoring_config["urgent_threshold"]).sum()),
            "overdue": int(open_tasks["overdue"].astype(bool).sum()),
            "blocked": int(open_tasks["blocked"].astype(bool).sum()),
            "critical_risks": sum(1 for r in risks if r["level"] == "Critical"),
            "awaiting_decisions": awaiting,
        },
        "by_quadrant": counts(open_tasks["quadrant"], QUADRANTS),
        "by_priority": counts(open_tasks["priority"], PRIORITIES),
        "risk_levels": {lvl: sum(1 for r in risks if r["level"] == lvl)
                        for lvl in ("Critical", "High", "Medium", "Low")},
        "upcoming": [{"id": v["id"], "title": v["title"], "due_date": v["due_date"],
                      "days_left": v["days_left"]} for v in upcoming[:5]],
        "bottlenecks": [{"id": v["id"], "title": v["title"], "waiting": v["blocking_count"]}
                        for v in bottlenecks[:5]],
        "priority_changes": trend,
    }
