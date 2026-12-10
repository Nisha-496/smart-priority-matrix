# Testing (December 2026)

## Automated unit and API tests

| Environment | Result |
|---|---|
| SQLite, Windows | 43 passed |
| Linux container | 43 passed |
| PostgreSQL 17 | 43 passed |

Covered: scoring and deadline boundaries, risk levels, cycle detection, ownership, validation, overrides, recommendation rules, invalid and failing AI output, consent, blocked-task ordering, analytics, cookie flags, forged tokens, login limit, password change, export, account deletion, security headers, CSV safety.

## Browser test (`e2e/run.mjs`, Microsoft Edge)

All steps passed with no unexpected console errors: wrong password, login, reload, task add/edit/delete/filter, matrix move and drag, cycle refusal, delay impact, risk add/delete/summary, accept and reject, history, settings, project create/delete, narrow screen, three CSV downloads, data export, password change, logout, account deletion.

## Production container

Built from the `Dockerfile` and run against PostgreSQL: health, website, HSTS header, registration, `Secure` cookie, task scoring and analytics worked.

## Real AI model

See [AI_EVALUATION.md](AI_EVALUATION.md). The connection works; answers contain errors.

## Bugs found and fixed

| Bug | Cause |
|---|---|
| Blank page | Windows served `.js` files as `text/plain` |
| Every request failed in the container | A newer indirect package (`opentelemetry-api`) was incompatible; all versions are now pinned |
| Model stated wrong facts | See AI evaluation (reduced, not eliminated) |

## Not tested

- The GitHub CI workflow and any real hosting service
- Hosted AI providers (Groq, Gemini)
- Other browsers, real phones, screen readers, load and speed targets
- Frontend unit tests (none written)
- Independent security review
