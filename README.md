# Smart Priority Matrix & AI Decision Assistant

A web app for working out what to do first. It scores tasks, places them in an Eisenhower matrix, tracks dependencies and risks, suggests an order, and keeps a record of the decisions you take.

![Dashboard](docs/screenshots/02-dashboard.png)

| Matrix | Suggestions from a local model |
|---|---|
| ![Matrix](docs/screenshots/04-matrix.png) | ![Assistant](docs/screenshots/11-ai-model.png) |

[Demo video](docs/demo/demo.webm) (no sound)

## What it does

- Scores each task from 0 to 100 and shows how the number was built. Weights can be changed.
- Four-quadrant matrix with drag and drop. A manual move needs a reason.
- Task dependencies: loops are refused, blocked work is marked, and you can see what a delay would affect.
- Risk register with a 5 × 5 matrix.
- Suggestions you can accept, edit or reject, with a decision log and audit trail.
- Dashboard and CSV export.
- Accounts: private projects, password change, data download, account deletion.

## How the AI part works

Scores, quadrants and dependency checks are ordinary code. A language model is optional and can only suggest; it cannot change any data. Its reply is validated, facts from the database are shown next to it, and nothing is sent to it without your permission. Small models still get things wrong. I noted the errors I saw in [docs/AI_EVALUATION.md](docs/AI_EVALUATION.md).

With no model configured, suggestions come from fixed rules.

## Built with

React, Vite, FastAPI, SQLAlchemy, PostgreSQL or SQLite, Pandas, Pytest, Playwright, Docker.

## Running it

You need Python 3.13 and Node.js 22 or newer. On Windows:

```powershell
powershell -ExecutionPolicy Bypass -File start.ps1
```

Then open http://127.0.0.1:8000. API docs are at `/docs`.

For some sample data, run this inside `backend`:

```powershell
.\.venv\Scripts\python.exe seed_demo.py
```

It creates `demo@example.com` / `demo12345`. Use it on your own machine only.

While developing, run the two servers separately:

```powershell
cd backend;  .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
cd frontend; npm run dev
```

To use PostgreSQL, run `docker compose up -d`, copy `backend/.env.example` to `backend/.env` and uncomment `DATABASE_URL`. Model settings live in the same file.

## Tests

```powershell
cd backend; .\.venv\Scripts\python.exe -m pytest
cd frontend; npm install; npm run build
cd e2e; npm install; npm test
```

The browser test uses Microsoft Edge.

## Docs

- [Design notes](docs/PROJECT_BLUEPRINT.md)
- [Architecture and database](docs/ARCHITECTURE.md)
- [Testing](docs/TEST_REPORT.md)
- [Project planning](docs/PROJECT_MANAGEMENT.md)
- [Deployment](docs/DEPLOYMENT.md)

## Not done yet

- Email verification and password reset
- Database migrations
- Sharing a project with other people
- Per-user time zones (the server's date is used)
- Login limits are kept in memory, so they assume a single server process
