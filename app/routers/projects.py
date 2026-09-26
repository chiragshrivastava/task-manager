from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Project, ProjectMember, User, RoleEnum
from app.schemas import ProjectCreate, ProjectUpdate, ProjectOut
from app.dependencies import get_current_user, require_roles

router = APIRouter(prefix="/projects", tags=["Projects"])


def _project_or_404(db: Session, project_id: int) -> Project:
    project = db.query(Project).options(joinedload(Project.members)).filter(
        Project.id == project_id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def _assert_can_manage(project: Project, current_user: User):
    """Admins can manage any project. Managers can only manage projects they own."""
    if current_user.role == RoleEnum.admin:
        return
    if current_user.role == RoleEnum.manager and project.manager_id == current_user.id:
        return
    raise HTTPException(status_code=403, detail="You do not have permission to modify this project")


@router.post(
    "",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles(RoleEnum.admin, RoleEnum.manager))],
)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    manager_id = payload.manager_id
    # Managers can only create projects they themselves manage.
    if current_user.role == RoleEnum.manager:
        manager_id = current_user.id

    project = Project(name=payload.name, description=payload.description, manager_id=manager_id)
    db.add(project)
    db.flush()  # get project.id before adding members

    member_ids = set(payload.member_ids or [])
    if manager_id:
        member_ids.add(manager_id)
    for uid in member_ids:
        db.add(ProjectMember(project_id=project.id, user_id=uid))

    db.commit()
    db.refresh(project)
    return project


@router.get("", response_model=List[ProjectOut])
def list_projects(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Project)
    if current_user.role == RoleEnum.admin:
        pass  # see everything
    elif current_user.role == RoleEnum.manager:
        query = query.filter(Project.manager_id == current_user.id)
    else:  # employee: only projects they're a member of
        member_project_ids = [
            m.project_id for m in db.query(ProjectMember).filter(
                ProjectMember.user_id == current_user.id
            ).all()
        ]
        query = query.filter(Project.id.in_(member_project_ids))
    return query.order_by(Project.id).all()


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    project = _project_or_404(db, project_id)
    if current_user.role == RoleEnum.employee:
        is_member = any(m.user_id == current_user.id for m in project.members)
        if not is_member:
            raise HTTPException(status_code=403, detail="You are not a member of this project")
    elif current_user.role == RoleEnum.manager and project.manager_id != current_user.id:
        raise HTTPException(status_code=403, detail="You do not manage this project")
    return project


@router.put("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = _project_or_404(db, project_id)
    _assert_can_manage(project, current_user)

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)

    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(RoleEnum.admin)),
):
    """Deleting a project is restricted to Admins to prevent accidental data loss."""
    project = _project_or_404(db, project_id)
    db.delete(project)
    db.commit()
