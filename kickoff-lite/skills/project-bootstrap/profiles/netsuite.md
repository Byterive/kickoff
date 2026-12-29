---
title: NetSuite profile
summary: Folder skeleton, status tables, budgets and never-do rules for NetSuite customization projects (SuiteScript, records, workflows).
keywords: [netsuite, suitescript, saved search, workflow, sandbox]
status: confirmed
updated: 2026-12-29
---

# Profile: netsuite

## Folder skeleton
docs/requirements | docs/scripts (one note per SuiteScript: type, trigger, records) | docs/records (custom records/fields, internal IDs)
| docs/searches (saved searches, criteria) | docs/workflows | docs/integrations | docs/deployments (environment log) | docs/decisions | src/ (SuiteScripts)

## Extra frontmatter
script_id, script_type (UserEvent/Client/Suitelet/MapReduce/Scheduled/RESTlet), record_type, environment (sandbox/prod), deployment_id, api_version

## PROJECT_STATUS.md tables
- Environments: account alias | sandbox or production | auth id name | where the credentials are kept | notes (never the account ID, a token or a password; if an auth id name contains the account ID, write an alias)
- Customizations: name | type | script_id/internal ID | environment | status (DESIGN/DEV/SANDBOX-TESTED/PROD) | doc link
- Deployments: date | item | from environment -> to environment | by | rollback plan
- Test cases: scenario | environment | expected | actual | pass/fail
- Open requirements and risks (governance limits, permissions)
- Gaps and next steps

## Budgets
Code: max 400 lines per script file (split into modules). Docs: default.

## Default phases
Offered in the setup interview as the first phases, one per line.
- Discovery
- Sandbox build
- UAT
- Production release

## Never do
Touch production or deploy to it without explicit approval; commit account IDs/tokens/credentials;
change standard records/workflows without documenting; skip governance-limit checks; delete custom records or fields.

## DONE means
Tested in sandbox with logged test cases, permissions verified, deployment record and rollback written.

## Wrap-up additions
Record internal IDs created, environment touched, governance/usage concerns, and what was tested.
