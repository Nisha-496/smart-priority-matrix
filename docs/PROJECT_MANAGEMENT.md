# Project management documents

This is a solo portfolio project. These documents describe it as it is; there was no client or team. The requirements and use cases are in PROJECT_BLUEPRINT.md.

## 1. Project charter

| Item | Detail |
|---|---|
| Name | Smart Priority Matrix & AI Decision Assistant |
| Purpose | Help users choose what to work on first, with reasons |
| Owner | MCA student (project owner) |
| Success | MVP works end to end, tests pass, owner can explain it |
| Constraints | Free tools only |

## 2. Scope statement

- **In:** accounts, projects, tasks, scoring, matrix, dependencies, risks, recommendations, decision history, dashboard.
- **Out:** team roles, task assignment, notifications, mobile app, billing.

## 3. Stakeholders

| Stakeholder | Interest |
|---|---|
| Project owner | Learning and portfolio |
| Intended users | Clear priorities |
| Recruiters and interviewers | Evidence of skills |

## 4. User stories

| As a | I want | Accepted when |
|---|---|---|
| user | to add tasks with ratings | a score and quadrant appear |
| user | to move a task | a reason is required and recorded |
| coordinator | to link tasks | blocked tasks show and loops are refused |
| coordinator | to record risks | severity and level are calculated |
| user | recommendations | nothing changes until I decide |
| user | a history | I can see original, suggested and final values |

## 5. Work breakdown structure

1. Planning: blueprint, scope
2. Backend: API, database, login
3. Rules: scoring, risk, dependencies
4. Frontend: eight screens
5. Intelligence: advisor, decisions
6. Quality: tests, browser check
7. Delivery: documents, GitHub, deployment, demo

## 6. Timeline

Development started in December 2026. Deployment is the next milestone.

## 7. Development risk register

These are risks to building this project, not records inside the app.

| ID | Risk | P | I | Mitigation | Status |
|---|---|---|---|---|---|
| D-1 | Free AI tier changes | 3 | 2 | Provider is a setting; rule fallback | Mitigated |
| D-2 | Package downloads fail on weak internet | 3 | 2 | Pinned versions, retry | Open |
| D-3 | Password guessing when deployed | 3 | 4 | Attempt limits added | Mitigated |
| D-4 | Work lost without version control | 3 | 5 | Push to GitHub | Mitigated |
| D-5 | AI states wrong facts during a demo | 4 | 3 | Verified facts shown; explain the limitation | Open |

## 8. Priority matrix for remaining work

| | Urgent | Not urgent |
|---|---|---|
| **Important** | Deploy | Record a narrated demo |
| **Less important** | | Visual polish |

## 9. Dependency register

CI check, then deployment, then the live link in the README, then a narrated demo.

## 10. Decision log

| Decision | Reason |
|---|---|
| Free tools only | No budget |
| Backend before frontend | Screens connect to real data |
| Rule-based fallback | App works without AI |
| SQLite by default, PostgreSQL supported | Easy setup, same code |
| Local model for AI testing | Free and keeps data on the computer |
| Cookie sessions instead of browser storage | Safer against script theft |

## 11. Test plan

Unit tests for rules, API tests for behaviour and security, a manual or scripted browser walkthrough, and the same tests on PostgreSQL. Results are in TEST_REPORT.md.
