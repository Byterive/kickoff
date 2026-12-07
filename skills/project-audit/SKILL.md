---
name: project-audit
description: Read-only inventory of an existing project into _audit/ (components, status, data sources, scripts, results, findings, gaps). Use before bootstrapping a project that already has files, or when asked to audit or inventory a project.
---

# project-audit

Input: PROFILE. When it is missing, run `python <skill base dir>/../../kit/tools/profiles.py list --root <root>` and show the result yourself as a plain numbered list (not AskUserQuestion), one line each with name, source and summary, in the order the script prints it (project and saved user profiles first, then the built-ins); leave out the built-in `custom` row and the `(this project)` row (tell me if it exists: it is used for any name here) and end with "custom (new)"; if a name is in two places show both and say which is used (project beats user beats built-in); never offer an `unreadable` row. Follow `<skill base dir>/../../kit/AUDIT_PROMPT.md` and the profile file found in this order: `<root>/.kickoff/profile.md`, `<root>/.kickoff/profiles/<PROFILE>.md`, `~/.claude/kickoff/profiles/<PROFILE>/profile.md`, `<skill base dir>/../../kit/profiles/<PROFILE>.md`.

Strictly read-only except for the new `_audit/` folder: no moving, renaming, deleting or tool installs. Cite source paths for every claim, write UNKNOWN instead of guessing, flag CONFLICT. Work one top-level folder at a time and log progress in `_audit/PROGRESS.md`. Every _audit .md has frontmatter. Write every path relative to the project root (`src/app.py`), never absolute (no drive letters, no user folders), so the audit is safe to commit. End with `_audit/SUMMARY.md` and `_audit/PROJECT_STATUS.draft.md`, then STOP and show the summary.
