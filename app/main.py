from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.routers import auth, projects, tasks, dashboard, reports

# NOTE: For a real production system, use Alembic migrations instead of
# create_all(). This is a deliberate scope trade-off documented in the
# README -- create_all() is fine for spinning up a fresh assignment
# environment but doesn't support versioned schema changes.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Team Project & Task Tracker",
    description=(
        "Internal tool for tracking projects and tasks across a team, with "
        "JWT auth, role-based access control, reporting, and analytics."
    ),
    version="1.0.0",
)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(tasks.router)
app.include_router(dashboard.router)
app.include_router(reports.router)

app.mount("/dashboard-ui", StaticFiles(directory="static", html=True), name="dashboard-ui")


@app.get("/", tags=["Health"])
def root():
    return {
        "status": "ok",
        "docs": "/docs",
        "dashboard_ui": "/dashboard-ui/index.html",
    }
