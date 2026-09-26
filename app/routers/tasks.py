from datetime import datetime
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Task, Project, TaskComment, User, RoleEnum, TaskStatusEnum, TaskPriorityEnum
from app.schemas import (
    TaskCreate, TaskUpdate, TaskOut, PaginatedTasks, TaskCommentCreate, TaskCommentOut,
)
from app.dependencies import get_current_user, require_roles
from app.utils.ai_priority import auto_tag_priority

router = APIRouter(prefix="/tasks", tags=["Tasks"])


def _task_or_404(db: Session, task_id: int) -> Task:
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


def _project_or_404(db: Session, project_id: int) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _assert_can_manage_project(project: Project, current_user: User):
    if current_user.role == RoleEnum.admin:
        return
    if current_user.role == RoleEnum.manager and project.manager_id == current_user.id:
        return
    raise HTTPException(status_code=403, detail="You do not have permission for this project")


@router.post(
    "",
    response_model=TaskOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(RoleEnum.admin, RoleEnum.manager))],
)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _project_or_404(db, payload.project_id)
    _assert_can_manage_project(project, current_user)

    priority = payload.priority or auto_tag_priority(payload.title, payload.description)

    task = Task(
        title=payload.title,
        description=payload.description,
        project_id=payload.project_id,
        assignee_id=payload.assignee_id,
        status=payload.status,
        priority=priority,
        due_date=payload.due_date,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("", response_model=PaginatedTasks)
def list_tasks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    search: Optional[str] = Query(None, description="Search in task title/description"),
    status_filter: Optional[TaskStatusEnum] = Query(None, alias="status"),
    priority: Optional[TaskPriorityEnum] = None,
    project_id: Optional[int] = None,
    assignee_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    query = db.query(Task)

    # --- Role-based visibility scope ---
    if current_user.role == RoleEnum.admin:
        pass
    elif current_user.role == RoleEnum.manager:
        managed_project_ids = [
            p.id for p in db.query(Project).filter(Project.manager_id == current_user.id).all()
        ]
        query = query.filter(Task.project_id.in_(managed_project_ids))
    else:  # employee: only tasks assigned to them
        query = query.filter(Task.assignee_id == current_user.id)

    # --- Filters ---
    if search:
        like = f"%{search}%"
        query = query.filter(or_(Task.title.ilike(like), Task.description.ilike(like)))
    if status_filter:
        query = query.filter(Task.status == status_filter)
    if priority:
        query = query.filter(Task.priority == priority)
    if project_id:
        query = query.filter(Task.project_id == project_id)
    if assignee_id:
        query = query.filter(Task.assignee_id == assignee_id)

    total = query.count()
    results = (
        query.order_by(Task.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedTasks(total=total, page=page, page_size=page_size, results=results)


@router.get("/{task_id}", response_model=TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    task = _task_or_404(db, task_id)
    if current_user.role == RoleEnum.employee and task.assignee_id != current_user.id:
        raise HTTPException(status_code=403, detail="This task is not assigned to you")
    if current_user.role == RoleEnum.manager:
        project = _project_or_404(db, task.project_id)
        if project.manager_id != current_user.id:
            raise HTTPException(status_code=403, detail="You do not manage this task's project")
    return task


@router.put("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _task_or_404(db, task_id)
    updates = payload.model_dump(exclude_unset=True)

    if current_user.role == RoleEnum.employee:
        # Employees may only update the status of their own assigned task.
        if task.assignee_id != current_user.id:
            raise HTTPException(status_code=403, detail="This task is not assigned to you")
        if set(updates.keys()) - {"status"}:
            raise HTTPException(
                status_code=403,
                detail="Employees may only update a task's status",
            )
    else:
        project = _project_or_404(db, task.project_id)
        _assert_can_manage_project(project, current_user)

    for field, value in updates.items():
        setattr(task, field, value)
    task.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.manager)),
):
    task = _task_or_404(db, task_id)
    project = _project_or_404(db, task.project_id)
    _assert_can_manage_project(project, current_user)
    db.delete(task)
    db.commit()


# ---------- Task comments (exercises the task_comments table) ----------

@router.post("/{task_id}/comments", response_model=TaskCommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(
    task_id: int,
    payload: TaskCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = _task_or_404(db, task_id)
    if current_user.role == RoleEnum.employee and task.assignee_id != current_user.id:
        raise HTTPException(status_code=403, detail="This task is not assigned to you")
    comment = TaskComment(task_id=task_id, author_id=current_user.id, body=payload.body)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.get("/{task_id}/comments", response_model=List[TaskCommentOut])
def list_comments(
    task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    task = _task_or_404(db, task_id)
    if current_user.role == RoleEnum.employee and task.assignee_id != current_user.id:
        raise HTTPException(status_code=403, detail="This task is not assigned to you")
    return db.query(TaskComment).filter(TaskComment.task_id == task_id).order_by(TaskComment.created_at).all()
