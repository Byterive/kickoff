---
description: "Undo what /kickoff created: removes recorded files that are still unchanged and the pre-commit hook setup installs; dry run first"
argument-hint: "[--apply]"
allowed-tools: Bash(python:*)
---

Run `python "${CLAUDE_PLUGIN_ROOT}/kit/tools/undo.py"` (dry run) in the project and show the list: what would be removed, what is kept because it was edited, and what existed before and was only changed (use git for those). Show the `.git/hooks/pre-commit` line too: the hook is removed only if it is identical to the hook setup installs, and any other or edited hook is kept. Secret files (`.env`, `.env.*`, `*.pem`, `*.key`, `secrets/`) are never read or removed; one listed by an older record is shown as kept. Ask me to confirm, and only then re-run with `--apply`. If it says nothing is recorded, say that bootstrap ran without a snapshot and offer `git status` to review by hand. If undo prints "refused" it found an unsafe path in the manifest (absolute, `..`, or through a symlink or junction) and changed nothing: show me the lines and stop; do not edit the manifest or work around it. Never delete anything outside this list.
