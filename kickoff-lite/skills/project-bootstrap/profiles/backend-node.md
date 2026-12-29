---
title: Backend Node profile
summary: Node.js and TypeScript additions to the backend profile: node_version frontmatter, 400-line .ts budget, test, type check and lint.
keywords: [node, nodejs, typescript, express, fastify, backend, api]
status: confirmed
updated: 2026-12-29
extends: backend
---

# Profile: backend-node

Extends `backend`. Everything not listed here comes from `backend`.

## Extra frontmatter
package, endpoint, service, environment (local/staging/prod), node_version, framework (express/fastify/nest/other), language (ts/js)

## Budgets
Code: max 400 lines per .ts or .js file. Docs: default budgets.

## Never do
- Add packages globally or edit lockfiles by hand; use the project's package manager and commit its lockfile.
- Commit node_modules, dist or files that hold secrets.
- Add a dependency without noting why in the README or package notes.

## DONE means
Handler implemented, the project's tests pass, its type check (TypeScript) and lint are clean, documented, migration reversible or noted.

## Wrap-up additions
Record node version, new dependencies, environment variables added, and the real output of the tests, type check and lint.
