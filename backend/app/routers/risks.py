from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import services
from ..ai import advisor
from ..database import get_db
from ..logic import risk as rules
from ..models import Project, Risk, RiskAssessment
from ..schemas import AIConsentIn, RiskIn
from ..security import ai_limiter, owned_project

router = APIRouter(prefix="/api/projects/{project_id}/risks", tags=["risks"])


def all_risks(db: Session, project_id: int) -> list[dict]:
    query = select(Risk).where(Risk.project_id == project_id).order_by(Risk.id)
    views = [services.risk_view(r) for r in db.scalars(query)]
    return sorted(views, key=lambda r: (r["status"] == "Closed", -r["severity"], r["id"]))


def get_risk(db: Session, project_id: int, risk_id: int) -> Risk:
    risk = db.get(Risk, risk_id)
    if risk is None or risk.project_id != project_id:
        raise HTTPException(404, "Risk not found")
    return risk


def limit_ai(data: AIConsentIn, project: Project):
    """Protects the free AI quota from being used up."""
    if data.use_ai and advisor.llm_configured():
        ai_limiter.check(str(project.owner_id))
        ai_limiter.record(str(project.owner_id))


def record_assessment(db: Session, risk: Risk):
    db.add(RiskAssessment(risk_id=risk.id, probability=risk.probability, impact=risk.impact,
                          severity=rules.severity(risk.probability, risk.impact)))


@router.get("")
def list_risks(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    return all_risks(db, project.id)


@router.post("", status_code=201)
def create_risk(data: RiskIn, project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    if data.task_id is not None:
        services.get_task(db, project.id, data.task_id)
    risk = Risk(project_id=project.id, **data.model_dump())
    db.add(risk)
    db.flush()
    record_assessment(db, risk)
    services.audit(db, project.id, project.owner_id, "risk", risk.id, "created", {"title": risk.title})
    db.commit()
    return services.risk_view(risk)


@router.put("/{risk_id}")
def update_risk(risk_id: int, data: RiskIn, project: Project = Depends(owned_project),
                db: Session = Depends(get_db)):
    risk = get_risk(db, project.id, risk_id)
    if data.task_id is not None:
        services.get_task(db, project.id, data.task_id)
    changes = services.apply_changes(risk, data.model_dump())
    if "probability" in changes or "impact" in changes:
        record_assessment(db, risk)
    if changes:
        services.audit(db, project.id, project.owner_id, "risk", risk.id, "updated", changes)
    db.commit()
    return services.risk_view(risk)


@router.delete("/{risk_id}", status_code=204)
def delete_risk(risk_id: int, project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    risk = get_risk(db, project.id, risk_id)
    services.audit(db, project.id, project.owner_id, "risk", risk.id, "deleted", {"title": risk.title})
    db.delete(risk)
    db.commit()


@router.post("/summary")
def summary(data: AIConsentIn, project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    limit_ai(data, project)
    return advisor.risk_summary(all_risks(db, project.id), data.use_ai)


@router.post("/{risk_id}/mitigation")
def suggest_mitigation(risk_id: int, data: AIConsentIn, project: Project = Depends(owned_project),
                       db: Session = Depends(get_db)):
    limit_ai(data, project)
    risk = services.risk_view(get_risk(db, project.id, risk_id))
    return advisor.mitigation(risk, data.use_ai)
