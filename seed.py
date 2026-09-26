
from datetime import datetime, timedelta

from app.database import Base, engine, SessionLocal
from app.models import User, Project, ProjectMember, Task, RoleEnum, TaskStatusEnum, TaskPriorityEnum
from app.security import hash_password

Base.metadata.create_all(bind=engine)
db = SessionLocal()

if db.query(User).count() > 0:
    print("Database already has data -- skipping seed. Delete the DB to reseed.")
else:
    admin = User(username="admin", email="admin@example.com",
                 hashed_password=hash_password("admin123"), role=RoleEnum.admin)
    manager1 = User(username="manager1", email="manager1@example.com",
                     hashed_password=hash_password("manager123"), role=RoleEnum.manager)
    alice = User(username="alice", email="alice@example.com",
                 hashed_password=hash_password("employee123"), role=RoleEnum.employee)
    bob = User(username="bob", email="bob@example.com",
               hashed_password=hash_password("employee123"), role=RoleEnum.employee)
    db.add_all([admin, manager1, alice, bob])
    db.flush()

    project = Project(name="Website Revamp", description="Redesign the public marketing site",
                       manager_id=manager1.id)
    db.add(project)
    db.flush()

    db.add_all([
        ProjectMember(project_id=project.id, user_id=manager1.id),
        ProjectMember(project_id=project.id, user_id=alice.id),
        ProjectMember(project_id=project.id, user_id=bob.id),
    ])

    now = datetime.utcnow()
    db.add_all([
        Task(title="Fix critical production login bug", description="Urgent: users can't log in",
             project_id=project.id, assignee_id=alice.id, status=TaskStatusEnum.in_progress,
             priority=TaskPriorityEnum.high, due_date=now - timedelta(days=1)),  # overdue
        Task(title="Design new homepage hero section", description="Nice-to-have visual refresh",
             project_id=project.id, assignee_id=bob.id, status=TaskStatusEnum.todo,
             priority=TaskPriorityEnum.low, due_date=now + timedelta(days=7)),
        Task(title="Write API documentation", description="Document all public endpoints",
             project_id=project.id, assignee_id=alice.id, status=TaskStatusEnum.done,
             priority=TaskPriorityEnum.medium, due_date=now - timedelta(days=3)),
        Task(title="Set up CI pipeline", description="Automate tests on push",
             project_id=project.id, assignee_id=bob.id, status=TaskStatusEnum.in_progress,
             priority=TaskPriorityEnum.medium, due_date=now + timedelta(days=2)),
    ])

    db.commit()
    print("Seed data created:")
    print("  admin    / admin123")
    print("  manager1 / manager123")
    print("  alice    / employee123")
    print("  bob      / employee123")

db.close()
