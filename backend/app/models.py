"""Database tables."""
from datetime import date, datetime, timezone

from sqlalchemy import JSON, CheckConstraint, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def fk(target, ondelete="CASCADE", **kwargs):
    return mapped_column(ForeignKey(target, ondelete=ondelete), index=True, **kwargs)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(default=now)


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = fk("users.id")
    name: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text, default="")
    scoring_config: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=now)


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint("importance BETWEEN 1 AND 5"),
        CheckConstraint("urgency BETWEEN 1 AND 5"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = fk("projects.id")
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    importance: Mapped[int]
    urgency: Mapped[int]
    business_impact: Mapped[str] = mapped_column(String(10), default="Medium")
    effort_hours: Mapped[float | None]
    due_date: Mapped[date | None] = mapped_column(index=True)
    status: Mapped[str] = mapped_column(String(20), default="Pending", index=True)
    # Human overrides. The calculated values are never overwritten.
    quadrant_override: Mapped[str | None] = mapped_column(String(20))
    priority_override: Mapped[str | None] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(default=now)
    completed_at: Mapped[datetime | None]


class TaskDependency(Base):
    __tablename__ = "task_dependencies"
    __table_args__ = (
        UniqueConstraint("predecessor_id", "successor_id"),
        CheckConstraint("predecessor_id <> successor_id"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    predecessor_id: Mapped[int] = fk("tasks.id")
    successor_id: Mapped[int] = fk("tasks.id")


class PriorityAssessment(Base):
    __tablename__ = "priority_assessments"
    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = fk("tasks.id")
    importance: Mapped[int]
    urgency: Mapped[int]
    score: Mapped[int]
    quadrant: Mapped[str] = mapped_column(String(20))
    priority: Mapped[str] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(default=now)


class Risk(Base):
    __tablename__ = "risks"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = fk("projects.id")
    task_id: Mapped[int | None] = fk("tasks.id", ondelete="SET NULL")
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    probability: Mapped[int]
    impact: Mapped[int]
    owner: Mapped[str] = mapped_column(String(100), default="")
    mitigation: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="Open")
    created_at: Mapped[datetime] = mapped_column(default=now)


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"
    id: Mapped[int] = mapped_column(primary_key=True)
    risk_id: Mapped[int] = fk("risks.id")
    probability: Mapped[int]
    impact: Mapped[int]
    severity: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(default=now)


class AIRecommendation(Base):
    __tablename__ = "ai_recommendations"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = fk("projects.id")
    question: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(100))  # model name, or "rule-based"
    summary: Mapped[str] = mapped_column(Text)
    notice: Mapped[str] = mapped_column(Text, default="")
    items: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=now)


class DecisionLog(Base):
    __tablename__ = "decision_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = fk("projects.id")
    task_id: Mapped[int | None] = fk("tasks.id", ondelete="SET NULL")
    task_title: Mapped[str] = mapped_column(String(200))  # kept if the task is deleted
    user_id: Mapped[int] = fk("users.id")
    recommendation_id: Mapped[int | None] = fk("ai_recommendations.id", ondelete="SET NULL")
    field: Mapped[str] = mapped_column(String(20))  # priority | quadrant
    original_value: Mapped[str] = mapped_column(String(20))
    suggested_value: Mapped[str | None] = mapped_column(String(20))
    final_value: Mapped[str] = mapped_column(String(20))
    action: Mapped[str] = mapped_column(String(20))  # accepted | rejected | edited | manual
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(default=now)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = fk("projects.id")
    user_id: Mapped[int] = fk("users.id")
    entity: Mapped[str] = mapped_column(String(30))
    entity_id: Mapped[int]
    action: Mapped[str] = mapped_column(String(20))
    changes: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(default=now)
