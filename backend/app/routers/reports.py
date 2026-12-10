"""CSV downloads that open in Excel or Google Sheets."""
import csv
import io

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from .. import services
from ..database import get_db
from ..models import Project
from ..security import owned_project
from .decisions import decisions
from .risks import all_risks

router = APIRouter(prefix="/api/projects/{project_id}/reports", tags=["reports"])


def safe_cell(value):
    """Spreadsheets run cells starting with = + - @ as formulas, so neutralise them."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def csv_file(name: str, columns: list[str], rows: list[dict]) -> Response:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(columns)
    writer.writerows([safe_cell(r.get(c)) for c in columns] for r in rows)
    return Response(
        buffer.getvalue().encode("utf-8-sig"),  # the BOM tells Excel the file is UTF-8
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}.csv"'},
    )


@router.get("/tasks.csv")
def tasks_report(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    columns = ["title", "status", "priority", "score", "quadrant", "importance", "urgency",
               "business_impact", "effort_hours", "due_date", "overdue", "blocked"]
    return csv_file("tasks", columns, services.task_views(db, project))


@router.get("/risks.csv")
def risks_report(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    columns = ["code", "title", "probability", "impact", "severity", "level", "status", "owner",
               "mitigation"]
    return csv_file("risks", columns, all_risks(db, project.id))


@router.get("/decisions.csv")
def decisions_report(project: Project = Depends(owned_project), db: Session = Depends(get_db)):
    columns = ["created_at", "task_title", "field", "original_value", "suggested_value",
               "final_value", "action", "reason"]
    return csv_file("decisions", columns, decisions(project, db))
