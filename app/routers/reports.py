import csv
import io
from collections import defaultdict
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Task, Project, User, RoleEnum
from app.dependencies import get_current_user

router = APIRouter(prefix="/reports", tags=["Reports"])


def _scope_tasks_query(db: Session, current_user: User):
    query = db.query(Task)
    if current_user.role == RoleEnum.admin:
        return query
    if current_user.role == RoleEnum.manager:
        managed_project_ids = [
            p.id for p in db.query(Project).filter(Project.manager_id == current_user.id).all()
        ]
        return query.filter(Task.project_id.in_(managed_project_ids))
    return query.filter(Task.assignee_id == current_user.id)


def _csv_response(headers: list[str], rows: list[list], filename: str) -> StreamingResponse:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(headers)
    writer.writerows(rows)
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _pdf_response(title: str, headers: list[str], rows: list[list], filename: str) -> StreamingResponse:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = [Paragraph(title, styles["Title"]), Spacer(1, 12)]

    table_data = [headers] + [[str(cell) for cell in row] for row in rows]
    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e50")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f4f6f7")]),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    buffer.seek(0)
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/tasks-per-project")
def tasks_per_project(
    format: Literal["csv", "pdf"] = Query("csv"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tasks = _scope_tasks_query(db, current_user).all()
    projects = {p.id: p.name for p in db.query(Project).all()}

    counts: dict[str, list] = defaultdict(lambda: [0, 0, 0, 0])  # todo, in_progress, done, total
    for t in tasks:
        pname = projects.get(t.project_id, f"Project #{t.project_id}")
        row = counts[pname]
        if t.status.value == "To Do":
            row[0] += 1
        elif t.status.value == "In Progress":
            row[1] += 1
        else:
            row[2] += 1
        row[3] += 1

    headers = ["Project", "To Do", "In Progress", "Done", "Total"]
    rows = [[name, *vals] for name, vals in sorted(counts.items())]

    if format == "pdf":
        return _pdf_response("Tasks per Project", headers, rows, "tasks_per_project.pdf")
    return _csv_response(headers, rows, "tasks_per_project.csv")


@router.get("/tasks-per-employee")
def tasks_per_employee(
    format: Literal["csv", "pdf"] = Query("csv"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tasks = _scope_tasks_query(db, current_user).all()
    users = {u.id: u.username for u in db.query(User).all()}

    counts: dict[str, list] = defaultdict(lambda: [0, 0, 0, 0])
    for t in tasks:
        uname = users.get(t.assignee_id, "Unassigned") if t.assignee_id else "Unassigned"
        row = counts[uname]
        if t.status.value == "To Do":
            row[0] += 1
        elif t.status.value == "In Progress":
            row[1] += 1
        else:
            row[2] += 1
        row[3] += 1

    headers = ["Employee", "To Do", "In Progress", "Done", "Total"]
    rows = [[name, *vals] for name, vals in sorted(counts.items())]

    if format == "pdf":
        return _pdf_response("Tasks per Employee", headers, rows, "tasks_per_employee.pdf")
    return _csv_response(headers, rows, "tasks_per_employee.csv")
