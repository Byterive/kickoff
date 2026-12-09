---
description: "Show the project cards of the sibling projects you listed in .kickoff/siblings.json: state, phase, next step, blockers, questions, stale or fresh"
argument-hint: "[--json]"
allowed-tools: Bash(python:*)
---

Read only. This shows the cards (`.kickoff/card.json`, `kit/CARD_SCHEMA.md`) of the projects I listed in `.kickoff/siblings.json`, and nothing else.

1. Run `python "${CLAUDE_PLUGIN_ROOT}/kit/tools/siblings.py"` in the project (always the plugin's copy). With `--json` pass it through. It reads only the folders in `.kickoff/siblings.json`, their card, their `plan.json` (to check a step reference) and the time of their last commit. It writes nothing.
2. Show its output as it is: one line per project, then the `Warnings:` line. Do not add folder paths. The output does not print the listed projects' folder paths, but a path written inside a card's text can appear.
3. If it prints `NO SIBLINGS`, tell me what it says and show this example for the file, without creating it: `{"paths": ["../project-b", "../project-c"]}`. Paths are relative to this project or absolute, at most 50. Never create or edit `siblings.json` on your own.
4. A `Warnings:` entry is only reported. Do not open a sibling's files to explain it, and never edit a sibling's card.
