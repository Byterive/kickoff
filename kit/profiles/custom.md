---
title: Custom profile
summary: How /kickoff builds a project-specific profile (skeleton, status tables, definitions, never-do, plugin preset) from a short interview.
keywords: [custom, profile, interview, preset]
status: confirmed
updated: 2026-11-14
---

# Profile: custom

Used when no built-in profile fits. Kickoff interviews the user (max 6 questions) and writes:
- `.kickoff/profile.md`: same sections as the built-in profiles (Folder skeleton, Extra frontmatter, PROJECT_STATUS.md tables, Status definitions, Never do, Wrap-up additions).
- `.kickoff/presets/custom.json`: `{ "keep": ["plugin-name", ...] }`, plugins this project needs (kickoff is always kept).

Questions: what is the project; folders it needs; what counts as done/passed/failed; what Claude must never do; which plugins it needs; save as a reusable profile name?
If the user gives a name, also save both files to `~/.claude/kickoff/profiles/<name>/` (profile.md, preset.json) so any project can pick it later.
Profile lookup order: project `.kickoff/` -> `~/.claude/kickoff/profiles/<name>/` -> this folder.

## Program hub
Ask once in the interview: "Is this folder a program hub (shared goals, decisions and messages for several projects,
read by DevHarbor)? No / Yes". On Yes (kit/PROGRAMS_CONTRACT.md):
- Phase 1 creates DECISIONS.md and REQUIREMENTS.md from `KIT/templates/program-hub/` instead of the plain templates
  (only when missing).
- At the end of Phase 1 run `python KIT/tools/programs.py --root . hub-init`, show the list, then add `--apply`. It adds
  only what is missing: DECISIONS.md, REQUIREMENTS.md, `programs/<sub>/README.md` per sub-program in program.json,
  `messages/`, `prompts/README.md`, the hub rule in CLAUDE.md (shared truth only, never edits member projects), and
  `messages` in the skip_dirs of tools/budgets.json.
- It never creates or overwrites program.json; the DevHarbor setup prompt supplies it. Run hub-init again after
  program.json exists, to add the sub-program folders.

## Default phases
Asked in the interview (when the tracking tier is `plan`): the phases this project goes through, as one line each. Written to `.kickoff/profile.md` under this heading so `plan.py init --profile custom` can use them.
