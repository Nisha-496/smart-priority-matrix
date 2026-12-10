# Project Blueprint: Smart Priority Matrix & AI Decision Assistant

**Status:** The design written before development. See PROGRESS.md for what was built.
**Constraint:** Every tool and service must be free.

## 1. Problem statement

When many tasks all look important, people choose by guesswork or by whoever asks loudest. Deadlines slip, blocked work goes unnoticed, and nobody remembers why a decision was made.

## 2. Objectives

1. Classify tasks by urgency and importance.
2. Rank them with a score that can be explained.
3. Record and rate project risks.
4. Track dependencies and deadline conflicts.
5. Give AI recommendations with reasons.
6. Keep a history of decisions and priority changes.

## 3. Target users

- **Primary:** individual professionals, project coordinators, project analysts.
- **Secondary:** project managers, students with many deadlines.

## 4. Use cases

| Who | Wants to | So that |
|---|---|---|
| Coordinator | see overdue and urgent tasks | they act on them first |
| Coordinator | see what is blocking other work | the team is not stuck |
| Analyst | record and rate risks | problems are handled early |
| Student | place assignments in the matrix | study time goes to the right work |
| Any user | ask the AI what to do first | they get a second opinion with reasons |
| Any user | review past decisions | they can explain why something changed |

## 5. User workflow

Register and log in → create a project → add tasks → app calculates scores → view the matrix → link dependencies → record risks → ask the AI → accept, edit or reject → review the dashboard and history.

## 6. Functional requirements

- Register, log in, log out.
- Create, edit, delete projects and tasks.
- Calculate priority score and quadrant.
- Move a task to another quadrant manually, with a reason.
- Add and remove dependencies; reject circular ones.
- Maintain a risk register with severity.
- Request AI recommendations; accept, edit or reject them.
- Record decision history.
- Show dashboard and analytics.

## 7. Non-functional requirements

| Requirement | Meaning |
|---|---|
| Security | Passwords are hashed; API keys stay on the backend |
| Privacy | A user can see only their own data |
| Reliability | The same inputs on the same date give the same score |
| Transparency | The app shows how each score was built |
| Speed | Normal pages respond in about 1 second with a few hundred tasks (target, to be tested) |
| Maintainability | Business rules are separate from API and database code |
| Resilience | The app works fully even when the AI service is unavailable |

## 8. Scope

| Level | Contents |
|---|---|
| 1. MVP | Login, projects, tasks, scoring, matrix, basic risks, basic dependencies, basic analytics, change history |
| 2. AI | Recommendations, risk summaries, mitigation ideas, accept or reject, decision history |
| 3. Later | Delay impact, advanced risk scoring, trends, reports, evaluating AI quality |

**Out of scope:** team roles, task assignment, notifications, mobile app, billing.

## 9. Architecture

```
Browser (React)
      |  REST API (JSON)
FastAPI backend
  |-- Business rules: scoring, quadrant, risk, dependencies
  |-- Database layer ---> PostgreSQL
  |-- AI service --------> free LLM (API or local)
```

The browser never talks to the AI directly, so the API key is never exposed.

### Free tools

| Need | Choice |
|---|---|
| Frontend, backend, database | React, FastAPI, PostgreSQL (installed locally) |
| Code hosting | GitHub free account |
| Testing | Pytest |
| AI | A free API tier (such as Google Gemini or Groq) or a local model through Ollama |
| Online demo | Free hosting tiers, chosen at deployment time |

Free tier limits and terms change, so they must be checked when we reach those modules. A local model needs a reasonably powerful computer. Use only made-up data with free AI services.

## 10. Database

| Table | Holds | Key links |
|---|---|---|
| users | name, email, password hash | |
| projects | name, description, scoring settings | owner → users |
| tasks | title, ratings, impact, effort, due date, status, manual quadrant | → projects |
| task_dependencies | predecessor, successor | both → tasks |
| priority_assessments | inputs, score, quadrant, time | → tasks |
| risks | title, owner, mitigation, status | → projects, optionally tasks |
| risk_assessments | probability, impact, severity, time | → risks |
| ai_recommendations | question, response, model, status | → projects, optionally tasks |
| decision_logs | original, suggested, final, reason, time | → tasks, users, optionally ai_recommendations |
| audit_logs | who changed what, old and new value | → users |

- **Primary key:** a unique id on every table.
- **Foreign key:** a column pointing to another table's id.
- **Constraints:** unique email; ratings 1 to 5; unique dependency pair; a task cannot depend on itself.
- **Indexes** (faster lookup): project id, due date, status, both dependency columns.
- **Ownership:** every record traces back to a project, and every project to one user.

## 11. Priority scoring

Quadrant and score are separate. The quadrant says **what kind** of task it is. The score says **which comes first**.

### Quadrant

Important means importance is 4 or 5. Urgent means urgency is 4 or 5. The threshold is configurable.

### Score (0 to 100)

| Factor | Value | Weight |
|---|---|---|
| Importance | 1 to 5 | 35% |
| Urgency | 1 to 5 | 25% |
| Business impact | Low 1, Medium 3, High 5 | 15% |
| Deadline | overdue or within 1 day 5; within 3 days 4; 7 days 3; 14 days 2; later or none 1 | 15% |
| Blocking | open tasks waiting on this one, directly or indirectly: none 0, one 2, two 3, three or more 5 | 10% |

Factors on a 1 to 5 scale are converted with `(value - 1) / 4`. Blocking uses `value / 5`. Score is the weighted sum × 100.

**Example:** "Fix login security issue": importance 5, urgency 5, impact High, due in 2 days, blocks 1 task.
35 + 25 + 15 + 11.25 + 4 = **90.25, shown as 90**.

- Labels: High is 70 or more, Medium 40 to 69, Low below 40.
- Effort is not in the score. It breaks ties, smaller task first.
- A blocked task keeps its score but is left out of the "do next" list.
- These weights are a starting proposal, not a standard. We will test and adjust them.

## 12. Risk assessment

Severity = probability (1 to 5) × impact (1 to 5).

| Result | Level |
|---|---|
| 1 to 4 | Low |
| 5 to 9 | Medium |
| 10 to 14 | High |
| 15 to 25 | Critical |

Example: database integration delay, probability 4, impact 4, gives 16, which is Critical.

## 13. Dependency management

- A dependency means task B cannot start until task A is done.
- Only this "finish to start" type is supported.
- Both tasks must be in the same project.
- **Circular check:** before saving "B depends on A", the backend follows A's earlier tasks. If it reaches B, the link is rejected.
- **Blocked** is calculated from unfinished predecessors, not typed by the user.
- **Deadline conflict:** a predecessor is due after the task that needs it.
- **Delay impact:** list every task further down the chain.

## 14. Module dependency map

```
Setup → Backend → Database → Auth → Frontend → Tasks
Tasks → Scoring → Matrix
Tasks → Dependencies (feeds the blocking factor)
Tasks → Risks
Matrix + Dependencies + Risks → Decision logs → AI assistant → Analytics
```

## 15. Roadmap

Testing happens inside every module. Module 13 is a final full check.

| # | Module | Done when |
|---|---|---|
| 0 | Setup and planning | blueprint approved, tools installed, Git started |
| 1 | Backend foundation | API runs and a health check passes |
| 2 | Database | tables are created in PostgreSQL |
| 3 | Authentication | login works and users cannot see others' data |
| 4 | Frontend foundation | layout, navigation and login screens work |
| 5 | Projects and tasks | create, edit, delete work end to end |
| 6 | Scoring engine | tests pass for score and quadrant |
| 7 | Matrix | tasks display and can be moved |
| 8 | Dependencies | cycles are rejected, blocked tasks shown |
| 9 | Risks | register and risk matrix work |
| 10 | Decision logs | every override is recorded |
| 11 | AI assistant | suggestions can be accepted, edited, rejected |
| 12 | Dashboard and analytics | figures match the database |
| 13 | Testing and security | full test run recorded |
| 14 | Deployment and portfolio | demo, README, screenshots, video |

**Changes from the original order:** backend, database and login come before the frontend so screens connect to real data. Dependencies come before risks because scoring uses them. Decision logs come before AI because manual overrides already need recording.

**Rough estimate:** 10 to 12 weeks at about 2 hours a day. This is an assumption, not a commitment.

## 16. Risks to this development project

These are separate from risks recorded inside the application.

| Risk | Mitigation |
|---|---|
| Scope grows too large | Finish the MVP before AI features |
| Free AI limit or terms change | Keep the AI provider replaceable; app works without it |
| New technologies are hard to learn | One module at a time, with explanations |
| Code that cannot be explained in an interview | Review and explain each module before moving on |
| Work is lost | Commit to GitHub often |
| AI gives wrong advice | Validate output, show reasons, require approval |

## Design assumptions

| Question | Assumption |
|---|---|
| How is urgency set? | User rates it; the app may suggest raising it near a deadline |
| What does a manual move do? | Saved as an override with a reason; ratings stay unchanged |
| Who can see a project? | Only its owner |
| What does "awaiting decision" mean? | An AI recommendation not yet accepted or rejected |
| Which AI provider? | Decided at module 11 |
| Submission deadline? | Not yet known |
