---
title: Backend Rust profile
summary: Rust additions to the backend profile: rust_version frontmatter, 400-line .rs budget, tests, lint and format check.
keywords: [rust, backend, api, migrations]
status: confirmed
updated: 2026-12-29
extends: backend
---

# Profile: backend-rust

Extends `backend`. Everything not listed here comes from `backend`.

## Extra frontmatter
crate, endpoint, service, environment (local/staging/prod), rust_version, framework (axum/actix/rocket/other)

## Budgets
Code: max 400 lines per .rs file. Docs: default budgets.

## Never do
- Ignore lint warnings or silence them with `#[allow]` without a written reason.
- Commit /target or credentials.
- Add `unsafe` without a comment saying why it is sound.

## DONE means
Handler implemented, the project's tests pass, its lint (warnings count as errors) and format check are clean, documented, migration reversible or noted.

## Wrap-up additions
Record rust version, new crates, environment variables added, and the real output of the tests and lint.
