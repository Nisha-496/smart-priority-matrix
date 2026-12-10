"""Create a demo account with made-up data.  Run:  python seed_demo.py

Login: demo@example.com / demo12345   (for local demos only)
"""
from datetime import date, timedelta

from sqlalchemy import select

from app import services
from app.database import Base, SessionLocal, engine
from app.logic.scoring import DEFAULT_CONFIG
from app.models import Project, Risk, RiskAssessment, Task, TaskDependency, User
from app.security import hash_password

EMAIL = "demo@example.com"


def main():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalars(select(User).where(User.email == EMAIL)).first():
            print("Demo account already exists. Nothing changed.")
            return
        user = User(name="Demo User", email=EMAIL, password_hash=hash_password("demo12345"))
        db.add(user)
        db.flush()
        project = Project(owner_id=user.id, name="Website Relaunch",
                          description="Made-up demo data", scoring_config=DEFAULT_CONFIG)
        db.add(project)
        db.flush()

        # title, importance, urgency, impact, hours, due in days, status
        rows = [
            ("Database design", 5, 4, "High", 8, 2, "In Progress"),
            ("Backend API development", 5, 3, "High", 16, 6, "Pending"),
            ("Frontend integration", 4, 3, "Medium", 12, 10, "Pending"),
            ("Testing", 4, 2, "Medium", 8, 14, "Pending"),
            ("Fix login security issue", 5, 5, "High", 4, 1, "Pending"),
            ("Send meeting reminder", 2, 5, "Low", 0.5, 1, "Pending"),
            ("Change button colour", 1, 1, "Low", 1, None, "Pending"),
            ("Write technical documentation", 4, 2, "Medium", 6, -2, "Pending"),
            ("Plan next month's work", 4, 1, "Medium", 3, 25, "Pending"),
        ]
        tasks = []
        for title, importance, urgency, impact, hours, due, status in rows:
            task = Task(project_id=project.id, title=title, importance=importance, urgency=urgency,
                        business_impact=impact, effort_hours=hours, status=status,
                        due_date=None if due is None else date.today() + timedelta(days=due))
            db.add(task)
            tasks.append(task)
        db.flush()
        for before, after in [(0, 1), (1, 2), (2, 3)]:
            db.add(TaskDependency(predecessor_id=tasks[before].id, successor_id=tasks[after].id))

        for title, probability, impact, mitigation, task in [
            ("Database integration delay", 4, 4, "Start integration testing early", tasks[0]),
            ("Client feedback arrives late", 3, 3, "", None),
        ]:
            risk = Risk(project_id=project.id, title=title, probability=probability, impact=impact,
                        mitigation=mitigation, owner="Project Coordinator",
                        task_id=task.id if task else None)
            db.add(risk)
            db.flush()
            db.add(RiskAssessment(risk_id=risk.id, probability=probability, impact=impact,
                                  severity=probability * impact))
        services.snapshot_priorities(db, project)
        db.commit()
        print(f"Demo ready. Log in with {EMAIL} / demo12345")


if __name__ == "__main__":
    main()
