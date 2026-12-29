---
title: Custom profile
summary: How setup builds a profile for one project (folders, status tables, definitions, never-do rules) from a short interview.
keywords: [custom, profile, interview]
status: confirmed
updated: 2026-12-29
---

# Profile: custom

Used when no built-in profile fits. Ask me at most 5 questions, with a suggestion for each:
1. What is the project?
2. Which folders does it need?
3. What counts as done, passed or failed?
4. What must Claude never do?
5. Which phases does it go through?

Then draft `.kickoff/profile.md` for the project, with the same sections as the built-in profiles: Folder skeleton, Extra frontmatter, PROJECT_STATUS.md tables, Budgets, Default phases, Never do, DONE means, Wrap-up additions. Show it to me, add it to the list of files, and write it only after my yes. With `--dry-run`, only show it.
