---
title: Backend profile
summary: Shared folder skeleton, status tables, budgets and never-do rules for backend services; language secondaries (backend-go, backend-python) extend it.
keywords: [backend, api, service, migrations, deploy, family]
status: confirmed
updated: 2026-12-29
---

# Profile: backend

Main profile of the backend family. Secondaries (`backend-go`, `backend-python`) say `extends: backend` and add only what differs. Old name `go-backend` is an alias of `backend-go`.

## Folder skeleton
docs/architecture | docs/api (endpoint notes + OpenAPI link) | docs/data (schemas, migrations log)
| docs/runbooks (deploy, rollback, incidents) | docs/config (environment variables: names/purpose only) | docs/decisions | tools/

## Extra frontmatter
package, endpoint, service, environment (local/staging/prod), language, runtime_version

## PROJECT_STATUS.md tables
- Endpoints: method+path | handler | auth | tests | status (PLANNED/WIP/DONE) | doc link
- Migrations: id | purpose | applied in (local/staging/prod) | reversible?
- Services/deploys: service | environment | version | date | health
- Tests: package | coverage % | last run | failures
- Gaps and next steps

## Budgets
Code: max 400 lines per source file. Docs: default budgets.

## Default phases
Offered in the setup interview as the first phases, one per line.
- Design
- Build
- Staging
- Production

## Never do
- Commit secrets or files that hold them (document names only).
- Run destructive migrations or touch prod without explicit approval.
- Change public API contracts silently (log in docs/decisions).
- Disable tests to pass CI.

## DONE means
Handler implemented, tests pass, documented, migration reversible or noted.

## Wrap-up additions
Record the runtime version, new dependencies, environment variables added, and the real output of the test and lint commands.
