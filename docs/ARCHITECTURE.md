# Architecture

```mermaid
flowchart LR
  UI[React in browser] -->|REST, JSON| API[FastAPI routers]
  API --> S[services.py]
  S --> L[logic: score, risk, dependencies]
  S --> DB[(PostgreSQL or SQLite)]
  API --> AI[ai/advisor.py]
  AI -.optional.-> LLM[Language model]
```

| Folder | Responsibility |
|---|---|
| backend/app/logic | Pure rules, with no database or web code |
| backend/app/routers | API endpoints |
| backend/app/services.py | Joins rules to stored data |
| backend/app/ai | Suggestions and output validation |
| backend/app/models.py | Database tables |
| backend/app/schemas.py | Input validation |
| backend/app/security.py | Passwords, tokens, ownership |
| frontend/src/pages | One file per screen |

## Database

```mermaid
erDiagram
  users ||--o{ projects : owns
  projects ||--o{ tasks : contains
  projects ||--o{ risks : has
  projects ||--o{ ai_recommendations : has
  projects ||--o{ decision_logs : has
  projects ||--o{ audit_logs : has
  tasks ||--o{ task_dependencies : "is predecessor"
  tasks ||--o{ task_dependencies : "is successor"
  tasks ||--o{ priority_assessments : history
  tasks |o--o{ risks : "may relate"
  tasks |o--o{ decision_logs : about
  risks ||--o{ risk_assessments : history
  ai_recommendations |o--o{ decision_logs : leads_to
```

## Decisions

| Decision | Reason |
|---|---|
| Score and blocked state are calculated when read | They change with the date, so a stored value would go stale |
| History tables store snapshots | Needed for trends |
| Manual changes are stored as overrides | The calculated value stays visible |
| Another user's data returns 404 | Does not reveal that it exists |
| Decision log keeps the task title | History survives task deletion |
| Standard library `scrypt` for passwords | Secure hashing without another package |
| Session in an `httpOnly` cookie | Page scripts cannot read the token |
| Token carries a password fingerprint | Changing the password ends old sessions without a sessions table |
| AI needs consent on each request | Project text is not sent silently |
| Facts shown beside AI text | Models make factual mistakes |
| All packages pinned | An indirect update broke the container |
| Charts made with CSS | No chart library needed for simple bars |
| One HTTP format for all AI providers | The provider can be changed in settings |

## API

All paths except register, login and health need a login token. FastAPI generates full documentation at `/docs`.

| Area | Paths |
|---|---|
| Auth and account | `/api/auth/register`, `/login`, `/logout`, `/me`, `/password`, `/export`, `/delete-account` |
| Projects | `/api/projects`, `/{id}`, `/{id}/scoring` |
| Tasks | `/{id}/tasks`, `/tasks/{task}/override`, `/tasks/{task}/impact` |
| Dependencies | `/{id}/dependencies` |
| Risks | `/{id}/risks`, `/risks/summary`, `/risks/{risk}/mitigation` |
| Decisions | `/{id}/recommendations`, `/recommendations/{rec}/decide`, `/decisions`, `/audit` |
| Analytics | `/{id}/analytics` |
| Reports | `/{id}/reports/tasks.csv`, `risks.csv`, `decisions.csv` |
