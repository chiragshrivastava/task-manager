from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, EmailStr, ConfigDict

from app.models import RoleEnum, TaskStatusEnum, TaskPriorityEnum


# Auth

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: RoleEnum = RoleEnum.employee


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    role: RoleEnum
    is_active: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str


# Project

class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    manager_id: Optional[int] = None
    member_ids: Optional[List[int]] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    manager_id: Optional[int] = None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str]
    manager_id: Optional[int]
    created_at: datetime


# Task

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    project_id: int
    assignee_id: Optional[int] = None
    status: TaskStatusEnum = TaskStatusEnum.todo
    priority: Optional[TaskPriorityEnum] = None  # auto-tagged if omitted
    due_date: Optional[datetime] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assignee_id: Optional[int] = None
    status: Optional[TaskStatusEnum] = None
    priority: Optional[TaskPriorityEnum] = None
    due_date: Optional[datetime] = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str]
    status: TaskStatusEnum
    priority: TaskPriorityEnum
    project_id: int
    assignee_id: Optional[int]
    due_date: Optional[datetime]
    created_at: datetime
    updated_at: datetime


class PaginatedTasks(BaseModel):
    total: int
    page: int
    page_size: int
    results: List[TaskOut]


#Task Comments

class TaskCommentCreate(BaseModel):
    body: str


class TaskCommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    author_id: Optional[int]
    body: str
    created_at: datetime


#Dashboard

class WorkloadItem(BaseModel):
    user_id: int
    username: str
    total_tasks: int
    todo: int
    in_progress: int
    done: int


class DashboardSummary(BaseModel):
    total_tasks: int
    completed: int
    pending: int
    overdue: int
    workload: List[WorkloadItem]
