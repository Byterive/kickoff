---
title: Backend profile for FastAPI, Django, Flask and similar services
summary: Additions to the backend profile for FastAPI, Django and Flask services: framework frontmatter, tests and lint.
keywords: [backend-python, fastapi, django, backend, api]
status: confirmed
updated: 2026-12-30
extends: backend
---

# Backend profile for FastAPI, Django, Flask and similar services

Extends `backend`. Everything not listed here comes from `backend`.

## Extra frontmatter
package, endpoint, service, environment (local/staging/prod), runtime_version, framework (fastapi/django/flask/other)

## Budgets
Code: max 400 lines per source file. Docs: default budgets.

## Never do
- Add packages globally; keep them inside the project and say how in the README.
- Add a dependency without noting why in the README or package notes.
- Commit downloaded packages or credentials.

## DONE means
Handler implemented, the project's tests pass, its lint is clean, documented, migration reversible or noted.

## Wrap-up additions
Record the runtime version, new dependencies, environment variables added, and the real output of the tests and lint.
