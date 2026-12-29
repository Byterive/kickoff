---
title: Project rules
summary: Working rules, checks and never-do list Claude follows in this project.
keywords: [rules, verify, never-do]
status: confirmed
updated: YYYY-MM-DD
---

# <project name>

Profile: <PROFILE>
Start every session by reading `NEXT.md`, `PROJECT_STATUS.md` and `INDEX.md`. Open other files only when an index or a summary says they are relevant.

## Working rules
- After each meaningful step, update the matching notes and PROJECT_STATUS.md, and refresh `updated:`.
- Not in the files: write UNKNOWN. Never invent settings, results, versions or sources.
- Sources that disagree: list both and mark CONFLICT. Never overwrite a conclusion silently: mark the old one `superseded` and link the new one.
- Keep files short: 300 lines per .md file, 15 .md files per folder, 400 lines per code file. Ask before raising a limit.
- Every .md file except README.md and INDEX.md starts with title, summary, keywords, status and updated.
- Ask before moving, renaming or deleting files, and before anything that cannot be undone or that others can see.
- Never read or commit secrets. Write down only where they are kept.
- Commit only when asked.
- Close a session with the wrap-up command of kickoff.

## How to verify (definition of done)
Work is done only when these pass and you report the command and its real output. Never say "should work". For user interface work, look at a screenshot you took.
- Build: UNKNOWN
- Test: UNKNOWN
- Lint or format: UNKNOWN

## Never do in this project
- UNKNOWN

## Mistakes Claude made before
(One line each: what went wrong, and the rule that prevents it.)
- none yet
