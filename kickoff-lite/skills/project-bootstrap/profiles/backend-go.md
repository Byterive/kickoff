---
title: Backend Go profile
summary: Go additions to the backend profile: go_version frontmatter, 400-line .go budget, the Go checks and tests.
keywords: [go, backend, api, migrations, deploy]
status: confirmed
updated: 2026-12-29
extends: backend
---

# Profile: backend-go

Extends `backend`. Also reached by the old name `go-backend`. Everything not listed here comes from `backend`.

## Extra frontmatter
package, endpoint, service, environment (local/staging/prod), go_version

## Budgets
Code: max 400 lines per .go file. Docs: default budgets.

## Never do
- Skip the Go checks or ignore their findings before calling work done.
- Vendor or commit /bin and test binaries.

## DONE means
Handler implemented, tests pass, the Go checks are clean, documented, migration reversible or noted.

## Wrap-up additions
Record go version, new dependencies, environment variables added, and the real output of the Go checks and tests.
