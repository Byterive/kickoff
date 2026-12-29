---
title: Desktop app profile
summary: Folder skeleton, status tables, budgets and never-do rules for local desktop apps (default stack Tauri, Rust, React/TypeScript, SQLite).
keywords: [desktop, tauri, rust, react, sqlite, windows]
status: confirmed
updated: 2026-10-31
---

# Profile: desktop-app

## Folder skeleton
docs/product (definition, non-goals, flows) | docs/architecture (modules, data model, diagrams) | docs/safety (permissions, scan and process rules)
| docs/decisions | docs/acceptance | src/ (UI) | src-tauri/ (native layer) | tools/

## Extra frontmatter
module, layer (ui/native/data), platform (windows/mac/linux), stack

## PROJECT_STATUS.md tables
- Modules: module | layer | responsibility | status (PLANNED/WIP/DONE) | doc link
- Flows: flow | screens | status | acceptance link
- Acceptance criteria: id | criterion | verified how | status (PASSED/FAILED/UNKNOWN)
- Risks: risk | impact | mitigation | owner
- Unresolved decisions: question | options | needed by
- Gaps and next steps

## Budgets
Code: max 400 lines per file (.rs, .ts, .tsx included). Skips `target/`, `node_modules/`, `src-tauri/gen/`.

## Default phases
Offered in the setup interview as the first phases, one per line.
- Design
- Build
- Packaging
- Beta
- Release

## Never do
Write, move or delete user data as a side effect; read or scan outside folders the user selected; launch processes except through the allowlisted native commands with argument-safe invocation; run write operations on a user's Git repo; commit secrets; start building before the plan is approved.

## DONE means
Feature works in a built app, acceptance criteria verified, no write access added outside its scope, documented. Verify commands (`cargo check`, `npm run build`, `tauri build`) are only used if FOUND in the repo.

## Wrap-up additions
Record the stack versions, new native commands and permissions added, and the real output of the verify commands.
