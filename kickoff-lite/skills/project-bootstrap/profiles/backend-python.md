---
title: Backend Python profile
summary: Python additions to the backend profile: python_version frontmatter, tests and lint.
keywords: [python, fastapi, django, backend, api]
status: confirmed
updated: 2026-12-29
extends: backend
---

# Profile: backend-python

Extends `backend`. Everything not listed here comes from `backend`.

## Extra frontmatter
package, endpoint, service, environment (local/staging/prod), python_version, framework (fastapi/django/flask/other)

## Budgets
Code: max 400 lines per .py file. Docs: default budgets.

## Never do
- Add packages globally; use a virtual environment and record it in the README.
- Add a dependency without noting it in the requirements file.
- Commit the virtual environment or credentials.

## DONE means
Handler implemented, the project's tests pass, its lint is clean, documented, migration reversible or noted.

## Wrap-up additions
Record python version, new dependencies, environment variables added, and the real output of the tests and lint.
