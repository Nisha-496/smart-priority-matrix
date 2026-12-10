import copy

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import services
from ..database import get_db
from ..logic.scoring import DEFAULT_CONFIG
from ..models import Project, User
from ..schemas import ProjectIn, ScoringConfig
from ..security import current_user, owned_project

router = APIRouter(prefix="/api/projects", tags=["projects"])


def view(p: Project) -> dict:
    return {"id": p.id, "name": p.name, "description": p.description,
            "scoring_config": p.scoring_config}


@router.get("")
def list_projects(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(Project).where(Project.owner_id == user.id).order_by(Project.id)
    return [view(p) for p in db.scalars(query)]


@router.post("", status_code=201)
def create_project(data: ProjectIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    project = Project(owner_id=user.id, scoring_config=copy.deepcopy(DEFAULT_CONFIG), **data.model_dump())
    db.add(project)
    db.flush()
    services.audit(db, project.id, user.id, "project", project.id, "created")
    db.commit()
    return view(project)


@router.put("/{project_id}")
def update_project(data: ProjectIn, project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    changes = services.apply_changes(project, data.model_dump())
    if changes:
        services.audit(db, project.id, project.owner_id, "project", project.id, "updated", changes)
    db.commit()
    return view(project)


@router.put("/{project_id}/scoring")
def update_scoring(data: ScoringConfig, project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    changes = services.apply_changes(project, {"scoring_config": data.model_dump()})
    if changes:
        services.audit(db, project.id, project.owner_id, "project", project.id, "scoring", changes)
        services.snapshot_priorities(db, project)
    db.commit()
    return view(project)


@router.delete("/{project_id}", status_code=204)
def delete_project(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    db.delete(project)  # the database removes everything belonging to it
    db.commit()
