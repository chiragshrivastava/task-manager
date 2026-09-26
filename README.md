# Team Project & Task Tracker

A lightweight internal tool for tracking projects and tasks across a team, built with
**FastAPI + PostgreSQL**. Built for the SDE practical assignment (Chirag Shrivastava).

## Features

- **JWT auth + Role-Based Access Control** — Admin / Manager / Employee, enforced on every endpoint.
- **Projects & Tasks CRUD** — one-to-many Project → Task relationship, tasks assignable to employees.
- **Normalized PostgreSQL schema** — 5 related tables with proper foreign keys.
- **Reporting** — tasks-per-project and tasks-per-employee, exportable as CSV or PDF.
- **Dashboard/analytics** — completed vs. pending counts, overdue tasks, workload distribution per
  employee, visualized with a small stacked bar chart.
- **Search, filter & pagination** on the task listing endpoint.
- **Bonus:** lightweight AI priority auto-tagger, Dockerized setup.

## Tech Stack

FastAPI · SQLAlchemy · PostgreSQL · Pydantic · python-jose (JWT) · passlib (bcrypt) · reportlab (PDF) ·
Chart.js (dashboard UI) · Docker / docker-compose

## Setup

### Option A — Docker (recommended, one command)

```bash
docker compose up --build
```

This starts Postgres, seeds demo data automatically, and starts the API on
`http://localhost:8000`.

### Option B — Local Python environment

Requires Python 3.11+.

By default, the project now uses a local SQLite database so it works on a normal Windows machine
without Docker or a local Postgres installation. If you want to use PostgreSQL instead, set
`DATABASE_URL` in `.env` to your PostgreSQL connection string.

```bash
python -m venv venv
source venv/bin/activate        
pip install -r requirements.txt

cp .env.example .env            
python seed.py                  
uvicorn app.main:app --reload
```

### Where to look once it's running

| What | URL |
|---|---|
| Interactive API docs (Swagger UI) | `http://localhost:8000/docs` |
| Alternative API docs (ReDoc) | `http://localhost:8000/redoc` |
| Minimal dashboard UI (login + chart) | `http://localhost:8000/dashboard-ui/index.html` |

> The assignment's "Swagger or Postman collection" deliverable is satisfied by FastAPI's
> auto-generated OpenAPI/Swagger UI at `/docs` — no separate file needed, and it's always
> in sync with the actual code.

### Demo accounts (created by `seed.py`)

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | Admin |
| `manager1` | `manager123` | Manager (owns "Website Revamp") |
| `alice` | `employee123` | Employee |
| `bob` | `employee123` | Employee |

Log in via `POST /auth/login` (form-encoded `username`/`password`) to get a JWT, then send it
as `Authorization: Bearer <token>` on subsequent requests.

## Architecture

```
app/
  main.py          # FastAPI app, router registration, table creation
  config.py        # Settings (env-driven)
  database.py      # SQLAlchemy engine/session
  models.py        # ORM models (5 tables)
  schemas.py       # Pydantic request/response models
  security.py      # Password hashing + JWT encode/decode
  dependencies.py  # get_current_user / require_roles() guards
  utils/
    ai_priority.py # Bonus: heuristic priority auto-tagger
  routers/
    auth.py        # Register, login, admin user management
    projects.py    # Project CRUD
    tasks.py       # Task CRUD, search/filter/pagination, comments
    dashboard.py    # Analytics summary
    reports.py      # CSV/PDF exports
static/index.html  # Minimal dashboard UI (login + Chart.js)
seed.py             # Demo data
```

### Database schema (5 tables)

- **users** — id, username, email, hashed_password, role (enum), is_active
- **projects** — id, name, description, manager_id → users.id
- **project_members** — many-to-many join table (project_id, user_id) representing team membership
- **tasks** — id, title, description, status, priority, project_id → projects.id,
  assignee_id → users.id, due_date
- **task_comments** — id, task_id → tasks.id, author_id → users.id, body

All foreign keys use appropriate `ON DELETE` behavior (`CASCADE` for dependent child rows like
tasks/comments, `SET NULL` for optional references like a task's assignee) so deleting a project
or a user doesn't leave orphaned rows or crash the app.

**Indexes:** every foreign key column, plus `status`, `priority`, and `due_date` on `tasks`
(the columns the task list and dashboard filter/aggregate on most), are indexed to keep the
listing and analytics queries fast as data grows.

### Role-Based Access Control

| Action | Admin | Manager | Employee |
|---|---|---|---|
| Create/manage users | ✅ (any role) | list only | ❌ |
| Create project | ✅ | ✅ (becomes owner) | ❌ |
| Edit/delete any project | ✅ | own projects only | ❌ |
| View projects | all | own projects | projects they're a member of |
| Create/delete task | ✅ | ✅ (own projects only) | ❌ |
| Edit task | any field | any field, own projects only | **status field only**, own assigned tasks only |
| View tasks | all | tasks in own projects | own assigned tasks only |
| Dashboard / reports | all data | scoped to own projects | scoped to own tasks |

RBAC is enforced with a single reusable `require_roles(*roles)` FastAPI dependency plus explicit
ownership checks inside each handler (e.g. "is this manager the owner of this project?") — so
permission logic lives in one obvious place per endpoint rather than being scattered.

### Query efficiency

- List/filter endpoints build one SQLAlchemy query with filters applied conditionally, then a
  single `.count()` + `.offset().limit()` for pagination — no N+1 loops over the full table.
- Indexed columns back every filter used on the hot path (`tasks.status`, `tasks.priority`,
  `tasks.project_id`, `tasks.assignee_id`, `tasks.due_date`).
- `joinedload()` is used where a project's members are needed alongside the project row to avoid
  extra round-trips.
- No caching layer was added given the assignment's scope — see "trade-offs" below.

### API design

Standard REST resource routes (`/projects`, `/tasks`, `/tasks/{id}/comments`, ...), correct status
codes (`201` on create, `204` on delete, `403`/`404`/`401` as appropriate), and a consistent JSON
error shape via FastAPI's `HTTPException`. Pagination, search and filters are query parameters on
`GET /tasks` (`search`, `status`, `priority`, `project_id`, `assignee_id`, `page`, `page_size`).

### Bonus features implemented

1. **AI priority auto-tagging** (`app/utils/ai_priority.py`) — when a task is created without an
   explicit `priority`, a lightweight keyword-based classifier tags it Low/Medium/High from its
   title/description (e.g. "urgent production outage" → High). It's implemented as a pure function
   at a clean seam, so swapping in a real LLM call (e.g. the Anthropic API) later is a one-function
   change with no callers to touch.
2. **Dockerized setup** — `Dockerfile` + `docker-compose.yml` bring up Postgres and the API with
   one command and seed demo data automatically.
3. **Minimal dashboard UI** (`static/index.html`) — a small login form and a Chart.js stacked bar
   chart of workload distribution, served directly by FastAPI at `/dashboard-ui/index.html`, so the
   "simple chart" analytics requirement has something visual to look at without building a full
   separate frontend app.

### Trade-offs & things I'd change for a real production system

- **Schema migrations:** the app uses `Base.metadata.create_all()` on startup instead of Alembic.
  That's fine for standing up a fresh assignment environment in one command, but it can't express
  versioned schema changes — Alembic would be the first thing I'd add for a real deployment.
- **Caching:** none added. At this data scale it wasn't needed; in production I'd cache the
  dashboard summary (it's an aggregate over potentially many rows) with a short TTL, e.g. Redis,
  invalidated on task writes.
- **Employee project visibility:** employees can see a project's tasks list scoped to *their own
  assigned tasks*, not the whole project's task list, to keep the default posture conservative.
  A "view teammates' tasks in my project" mode would be a reasonable follow-up if the business
  wants more visibility for individual contributors.
- **Not implemented (explicit stretch goals, out of time-box):** WebSocket status-change
  notifications and a live deployment link. Both are straightforward additions on top of this
  structure (FastAPI supports WebSocket routes natively; the app is already container-ready for
  Render/Railway) but were deprioritized to keep the core requirements solid within the deadline.

## Example workflow (curl)

```bash
# 1. Log in as the manager
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=manager1&password=manager123" | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# 2. Create a task (priority auto-tagged since it's omitted)
curl -s -X POST http://localhost:8000/tasks \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"title":"Urgent: fix checkout bug","project_id":1,"assignee_id":3}'

# 3. Search/filter/paginate tasks
curl -s "http://localhost:8000/tasks?search=checkout&status=To%20Do&page=1&page_size=10" \
  -H "Authorization: Bearer $TOKEN"

# 4. Export a report
curl -s "http://localhost:8000/reports/tasks-per-employee?format=pdf" \
  -H "Authorization: Bearer $TOKEN" -o report.pdf
```
