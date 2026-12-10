"""Registration, login and everything a user can do with their own account and data."""
from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from ..models import User
from ..schemas import DeleteAccountIn, LoginIn, PasswordChangeIn, RegisterIn
from ..security import (
    COOKIE, DUMMY_HASH, account_limiter, client_ip, current_user, hash_password, login_limiter,
    register_limiter, start_session, verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def profile(user: User) -> dict:
    return {"name": user.name, "email": user.email}


@router.post("/register", status_code=201)
def register(data: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    register_limiter.check(client_ip(request))
    register_limiter.record(client_ip(request))
    user = User(name=data.name, email=data.email.lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "An account with this email already exists")
    return {"token": start_session(response, user), "user": profile(user)}


@router.post("/login")
def login(data: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    key = f"{client_ip(request)}|{data.email.lower()}"
    login_limiter.check(key)
    account_limiter.check(data.email.lower())
    user = db.scalars(select(User).where(User.email == data.email.lower())).first()
    if not verify_password(data.password, user.password_hash if user else DUMMY_HASH) or user is None:
        login_limiter.record(key)
        account_limiter.record(data.email.lower())
        raise HTTPException(401, "Wrong email or password")
    login_limiter.reset(key)
    return {"token": start_session(response, user), "user": profile(user)}


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(COOKIE, path="/")


@router.get("/me")
def me(user: User = Depends(current_user)):
    return profile(user)


def require_password(user: User, password: str):
    key = f"password|{user.id}"
    login_limiter.check(key)
    if not verify_password(password, user.password_hash):
        login_limiter.record(key)
        raise HTTPException(403, "Your current password is wrong")
    login_limiter.reset(key)


@router.post("/password")
def change_password(data: PasswordChangeIn, response: Response,
                    user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_password(user, data.current_password)
    user.password_hash = hash_password(data.new_password)
    db.commit()
    # Every other session ends; this browser gets a new one.
    return {"token": start_session(response, user)}


@router.post("/delete-account", status_code=204)
def delete_account(data: DeleteAccountIn, response: Response,
                   user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_password(user, data.password)
    db.delete(user)  # the database cascades to projects and everything inside them
    db.commit()
    response.delete_cookie(COOKIE, path="/")


def row(record, skip=("password_hash",)) -> dict:
    result = {}
    for column in record.__table__.columns:
        if column.name not in skip:
            value = getattr(record, column.name)
            result[column.name] = value.isoformat() if isinstance(value, (date, datetime)) else value
    return result


@router.get("/export")
def export_data(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Everything stored about the signed-in user."""
    def rows(query):
        return [row(r) for r in db.scalars(query)]

    projects = []
    for p in db.scalars(select(models.Project).where(models.Project.owner_id == user.id)):
        tasks = rows(select(models.Task).where(models.Task.project_id == p.id))
        task_ids = [t["id"] for t in tasks]
        risks = rows(select(models.Risk).where(models.Risk.project_id == p.id))
        risk_ids = [r["id"] for r in risks]
        entry = row(p) | {"tasks": tasks, "risks": risks}
        entry["dependencies"] = rows(select(models.TaskDependency)
                                     .where(models.TaskDependency.successor_id.in_(task_ids)))
        entry["priority_assessments"] = rows(select(models.PriorityAssessment)
                                             .where(models.PriorityAssessment.task_id.in_(task_ids)))
        entry["risk_assessments"] = rows(select(models.RiskAssessment)
                                         .where(models.RiskAssessment.risk_id.in_(risk_ids)))
        for name, model in (("recommendations", models.AIRecommendation),
                            ("decisions", models.DecisionLog), ("audit", models.AuditLog)):
            entry[name] = rows(select(model).where(model.project_id == p.id))
        projects.append(entry)
    return {"account": row(user), "projects": projects}
