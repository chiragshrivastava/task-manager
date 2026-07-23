# TaskFlow — Task Manager (Django + Angular)

A full-stack Task Management application built as per the assignment spec:
- **Backend:** Django + Django REST Framework — CRUD API, validation, JWT auth, search, filter, pagination
- **Frontend:** Angular (standalone components) — task list, create/edit/delete, search, status filter, form validation, responsive modern UI

## Features

| Requirement | Status |
|---|---|
| CRUD API for Task (Title, Description, Status, Due Date) | ✅ |
| Input validation (backend + frontend) | ✅ |
| Postman collection | ✅ (`postman_collection.json`) |
| Task list, Create, Edit, Delete (Angular) | ✅ |
| Search by title | ✅ |
| Filter by status | ✅ |
| Validation messages in UI | ✅ |
| Git-friendly structure, clean code | ✅ |
| README with setup | ✅ (this file) |
| **Bonus:** Pagination | ✅ |
| **Bonus:** JWT Authentication | ✅ |
| **Bonus:** Responsive UI | ✅ |

## Tech Stack

- Backend: Python 3.12, Django, Django REST Framework, SimpleJWT, django-filter, django-cors-headers
- Frontend: Angular 19 (standalone components, signals), plain SCSS (no external UI kit)
- DB: SQLite (default, zero-config — swap easily for Postgres via `DATABASES` in `settings.py`)

---

## Project Structure

```
task-manager/
├── backend/                 # Django project
│   ├── config/               # Project settings, urls
│   ├── tasks/                 # Task app (models, serializers, views, urls)
│   ├── requirements.txt
│   └── manage.py
├── frontend/                 # Angular project
│   └── src/app/
│       ├── components/       # login, task-list, task-form
│       ├── services/         # auth.service.ts, task.service.ts
│       ├── interceptors/      # JWT auth interceptor
│       └── models/            # task.model.ts
├── postman_collection.json
└── README.md
```

---

## Backend Setup (Django)

```bash
cd backend
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate

# Create a login user for JWT auth (skip if you already have one)
python manage.py createsuperuser

python manage.py runserver
```

The API runs at **http://127.0.0.1:8000/api/**

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/login/` | Get JWT `access` + `refresh` tokens |
| POST | `/api/auth/refresh/` | Refresh an expired access token |
| GET | `/api/tasks/` | List tasks (supports `?search=`, `?status=`, `?page=`, `?ordering=`) |
| POST | `/api/tasks/` | Create a task |
| GET | `/api/tasks/{id}/` | Retrieve a task |
| PUT | `/api/tasks/{id}/` | Update a task |
| DELETE | `/api/tasks/{id}/` | Delete a task |

All `/api/tasks/` endpoints require `Authorization: Bearer <access_token>`.

**Sample login request:**
```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin12345"}'
```

Import `postman_collection.json` into Postman to test all endpoints quickly (update the `access_token` collection variable after logging in).

---

## Frontend Setup (Angular)

```bash
cd frontend
npm install
npm start          # runs `ng serve`
```

The app runs at **http://localhost:4200**

> The API base URL is configured in `frontend/src/environments/environment.ts` (`http://127.0.0.1:8000/api` by default). Update it if your backend runs elsewhere.

Log in on the screen using the Django user you created (e.g. `admin` / `admin12345`), then manage tasks from the dashboard:
- **+ New Task** to create
- **Edit / Delete** on any task card
- Search box (debounced) to search by title
- Status dropdown to filter
- Pagination controls at the bottom when there are more than 10 tasks

---

## Design/Validation Notes

- **Title** must be at least 3 characters (enforced both in Angular form and Django serializer, so the API is safe even if called directly).
- **Status** is restricted to `Pending / In Progress / Completed` via a dropdown, backed by a Django `TextChoices` enum.
- **Due Date** is required.
- Backend validation errors (e.g. from a direct API call) are surfaced in the Angular form too, not just client-side checks.
- JWT access tokens are stored in `localStorage` and attached automatically via an Angular `HttpInterceptor`.

## Approximate Time Taken

~2 hours (backend ~50 min, frontend ~60 min, polish/testing ~10 min).
