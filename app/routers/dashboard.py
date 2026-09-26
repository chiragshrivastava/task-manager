from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Task, Project, User, RoleEnum, TaskStatusEnum
from app.schemas import DashboardSummary, WorkloadItem
from app.dependencies import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


def _scope_tasks_query(db: Session, current_user: User):
    query = db.query(Task)
    if current_user.role == RoleEnum.admin:
        return query
    if current_user.role == RoleEnum.manager:
        managed_project_ids = [
            p.id for p in db.query(Project).filter(Project.manager_id == current_user.id).all()
        ]
        return query.filter(Task.project_id.in_(managed_project_ids))
    # employee: only their own tasks
    return query.filter(Task.assignee_id == current_user.id)


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    tasks = _scope_tasks_query(db, current_user).all()

    total_tasks = len(tasks)
    completed = sum(1 for t in tasks if t.status == TaskStatusEnum.done)
    pending = total_tasks - completed
    now = datetime.utcnow()
    overdue = sum(
        1 for t in tasks
        if t.due_date and t.due_date < now and t.status != TaskStatusEnum.done
    )

    # Workload distribution per employee (based on the visible task set).
    workload_map: dict[int, dict] = {}
    for t in tasks:
        if not t.assignee_id:
            continue
        entry = workload_map.setdefault(
            t.assignee_id,
            {"todo": 0, "in_progress": 0, "done": 0},
        )
        if t.status == TaskStatusEnum.todo:
            entry["todo"] += 1
        elif t.status == TaskStatusEnum.in_progress:
            entry["in_progress"] += 1
        else:
            entry["done"] += 1

    workload = []
    if workload_map:
        users = {u.id: u for u in db.query(User).filter(User.id.in_(workload_map.keys())).all()}
        for user_id, counts in workload_map.items():
            user = users.get(user_id)
            workload.append(
                WorkloadItem(
                    user_id=user_id,
                    username=user.username if user else "unknown",
                    total_tasks=counts["todo"] + counts["in_progress"] + counts["done"],
                    todo=counts["todo"],
                    in_progress=counts["in_progress"],
                    done=counts["done"],
                )
            )
    workload.sort(key=lambda w: w.total_tasks, reverse=True)

    return DashboardSummary(
        total_tasks=total_tasks,
        completed=completed,
        pending=pending,
        overdue=overdue,
        workload=workload,
    )
