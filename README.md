# Task Management REST API

A backend service for managing tasks, built with **FastAPI**, **SQLAlchemy** and **PostgreSQL**. Users sign up, log in with **JWT**, and manage their own tasks. **Role-based access control (RBAC)** lets admins see and delete any task and manage user roles.

![Python](https://img.shields.io/badge/Python-3.12-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-009688) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791) ![Docker](https://img.shields.io/badge/Docker-ready-2496ED)

## Features

- CRUD endpoints for tasks, with filtering by status and pagination
- JWT login (OAuth2 password flow) with passwords hashed using bcrypt
- Two roles, `user` and `admin`, enforced by FastAPI dependencies
- Input validation with Pydantic: bad requests get a clear `422`
- Safe errors: unexpected exceptions are logged on the server, and the client only sees `Internal server error`
- 21 automated tests (pytest), including negative and access-control cases
- Runs with one command using Docker Compose (API + PostgreSQL)
- Interactive Swagger docs at `/docs`

## Access rules

| Action | User | Admin |
|---|---|---|
| Create task | own | own |
| View task / list tasks | own | any (`?all_users=true`) |
| Edit task | own | own only |
| Delete task | own | any |
| List users, change roles | no | yes (not their own role) |

Requests for another user's task return **404**, not 403, so a user can't even find out which task ids exist.

## Run it

**With Docker (API + PostgreSQL):**

```bash
cp .env.example .env        # then edit JWT_SECRET and ADMIN_EMAILS
docker compose up --build
```

**Locally (uses SQLite by default):**

```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs to try every endpoint in the browser.

## Try it with curl

```bash
# register
curl -X POST localhost:8000/auth/register -H "Content-Type: application/json" \
     -d '{"email":"me@example.com","password":"password123"}'

# log in and get a token
curl -X POST localhost:8000/auth/login -d "username=me@example.com&password=password123"

# create a task
curl -X POST localhost:8000/tasks -H "Authorization: Bearer <token>" \
     -H "Content-Type: application/json" -d '{"title":"Finish README"}'
```

## Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | Create an account |
| POST | `/auth/login` | Get a JWT access token |
| GET | `/auth/me` | Current user |
| POST | `/tasks` | Create a task |
| GET | `/tasks` | List tasks (`status`, `limit`, `offset`, `all_users`) |
| GET | `/tasks/{id}` | Get one task |
| PATCH | `/tasks/{id}` | Update some fields of a task |
| DELETE | `/tasks/{id}` | Delete a task |
| GET | `/users` | List users (admin) |
| PATCH | `/users/{id}/role` | Change a user's role (admin) |
| GET | `/health` | Health check |

## Tests

```bash
pytest -q
```

Tests run against an in-memory SQLite database, so they need no setup. They cover registration and login, forged and invalid tokens, validation errors, pagination and filters, and every RBAC rule in the table above.

## Project structure

```
app/
  main.py          app setup, error handler, routers
  config.py        settings from environment variables
  database.py      SQLAlchemy engine and session
  models.py        User and Task tables
  schemas.py       Pydantic request/response models
  security.py      bcrypt, JWT, current-user and admin checks
  routers/         auth, tasks, users endpoints
tests/             pytest suite
```

## What I'd add next

- Alembic migrations instead of `create_all`
- Refresh tokens and rate limiting on login
- GitHub Actions to run the tests on every push
