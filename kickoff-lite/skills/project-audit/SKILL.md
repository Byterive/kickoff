---
name: project-audit
description: Read-only inventory of an existing project into _audit/ (components, status, data sources, scripts, results, findings, gaps). Use before setting up a project that already has files, or when asked to audit or inventory a project.
---

# project-audit

Input: PROFILE, one of: backend-go, backend-node, backend-python, backend-rust, backend, claude-plugin, data-research, desktop-app, frontend-react, frontend-vue, frontend, mobile-app, netsuite, personal-utilities, trading-research, unity, utility. When it is missing, show these names as a plain numbered list and ask. "Me" and "I" are the user.

Do not move, rename, delete or restructure anything, and install nothing. Write only to the folder `_audit/`. If it already holds a finished audit, ask me before you replace it. The status tables per profile are in [status-tables.md](status-tables.md), in this skill's folder. If the project has its own `.kickoff/profile.md`, tell me, and ask whether to use the tables in that one. If you cannot read the tables, say so and ask: do not make them up.

## Rules
- Cite the source file path, and the line or section, for every claim.
- Not stated anywhere: write UNKNOWN. Never guess. Sources that disagree: list both and mark CONFLICT.
- Read the real code, settings and reports. Do not trust file names alone.
- Go one top-level folder at a time and add to the audit files as you go. Record progress in `_audit/PROGRESS.md`, so that an interrupted session can continue.
- Do not open files that hold secrets. Record only where they are.
- Write every path relative to the project root, never with a drive letter or a user folder, so that the audit is safe to commit.
- Every .md in `_audit/` starts with title, summary (one specific sentence), keywords, `status: draft` and updated.

## Files to write in _audit/
1. `inventory.md`: every component, feature, script or module, as name | purpose | path | status | evidence
2. `status-tables.md`: the status tables of the profile
3. `data-and-sources.md`: data files, links, services, environments, and where credentials are kept (never their values)
4. `knowledge.md`: notes, docs and decisions, as topic | path | one-line summary
5. `scripts.md`: path | purpose | inputs | outputs | runnable as it is? | used by
6. `results.md`: reports, test output, builds and logs, as path | what produced it | takeaway
7. `findings.md`: conclusions with evidence and confidence (HIGH, MEDIUM, LOW), confirmed ones apart from claimed ones
8. `other.md`: what else exists, such as notebooks, screenshots, open to-dos, abandoned work, duplicates, dead links, and secrets that must not be committed
9. `gaps.md`: what is untested, undocumented or missing, ranked by value
10. `SUMMARY.md`: counts per category, statuses, the top 10 gaps and the top risks
11. `PROJECT_STATUS.draft.md`: a draft status page with the tables of the profile

## Finish
Stop and show `SUMMARY.md`. Create no other structure until I say so.
