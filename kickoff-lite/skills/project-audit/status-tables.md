---
title: Status tables per profile
summary: The status tables an audit fills in, one set per project profile.
keywords: [audit, status, tables, profile]
status: confirmed
updated: 2026-12-29
---

# Status tables per profile

## backend-go
The tables of backend.

## backend-node
The tables of backend.

## backend-python
The tables of backend.

## backend-rust
The tables of backend.

## backend
- Endpoints: method+path | handler | auth | tests | status (PLANNED/WIP/DONE) | doc link
- Migrations: id | purpose | applied in (local/staging/prod) | reversible?
- Services/deploys: service | env | version | date | health
- Tests: package | coverage % | last run | failures
- Gaps and next steps

## claude-plugin
- Phases: phase | goal | status (PLANNED/IN_PROGRESS/DONE) | exit evidence
- Surfaces: surface | minimum version | what draws | status (PASSED/DOUBTFUL/FAILED/UNKNOWN)
- Features: feature | phase | data source | status
- Risks: risk | impact | mitigation
- Unresolved decisions: id | question | recommendation
- Gaps and next steps

## data-research
- Questions: question | status (OPEN/ANSWERED/DROPPED) | evidence link
- Datasets: name | provider | range | how obtained | quirks
- Experiments: id | question | method | parameters | result | sample size | confidence
- Gaps: untested question x dataset x method, ranked

## desktop-app
- Modules: module | layer | responsibility | status (PLANNED/WIP/DONE) | doc link
- Flows: flow | screens | status | acceptance link
- Acceptance criteria: id | criterion | verified how | status (PASSED/FAILED/UNKNOWN)
- Risks: risk | impact | mitigation | owner
- Unresolved decisions: question | options | needed by
- Gaps and next steps

## frontend-react
The tables of frontend.

## frontend-vue
The tables of frontend.

## frontend
- Screens: name | route | status (PLANNED/WIP/DONE) | tests | design link
- Components: name | used in | states covered (empty/loading/error) | tests
- Browser and device matrix: browser/device | build | result | issues
- Accessibility checks: item | status | note
- Gaps and next steps

## mobile-app
- Features/screens: name | platform | status (IDEA/WIP/DONE) | tests | doc link
- Device matrix: device/OS version | build | result | issues
- Releases: version | build | platform | store status (draft/review/live) | date
- Store compliance checklist: item | status
- Gaps and next steps

## netsuite
- Environments: account alias | sandbox or production | auth id name | where the credentials are kept | notes (never the account ID, a token or a password; if an auth id name contains the account ID, write an alias)
- Customizations: name | type | script_id/internal ID | env | status (DESIGN/DEV/SANDBOX-TESTED/PROD) | doc link
- Deployments: date | item | from env -> to env | by | rollback plan
- Test cases: scenario | env | expected | actual | pass/fail
- Open requirements and risks (governance limits, permissions)
- Gaps and next steps

## personal-utilities
- Tools: name | what it does | works on | last run | status (WORKS/BROKEN/IDEA) | known issues
- Ideas backlog
- Next steps

## trading-research
- Setups: name | source lesson | status PASSED/FAILED/DOUBTFUL/UNTESTED | evidence link
- Tests: setup | direction | assets | timeframe | date range | spot/futures | leverage | fees+slippage | script | result | trades, win%, PF, return, max DD
- Assets x setups coverage matrix
- Data sources: provider | assets | timeframe | range | quirks (e.g. bid/ask swaps, DST)
- Gaps: untested setup x direction x asset x spot/futures x leverage, ranked

## unity
- Features: feature | system | status (IDEA/WIP/DONE/CUT) | owner | evidence/link
- Bugs: id | symptom | repro | severity | status
- Builds: platform | version | date | result | known issues
- Playtests: date | build | tester | findings link
- Gaps and next steps

## utility
- Tools: name | what it does | works on | last run | status (WORKS/BROKEN/IDEA) | known issues
- Next steps
