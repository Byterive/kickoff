---
description: "Health check: status freshness, CLAUDE.md size, budgets, plugin set, stale plugin installs, risky permissions, program hub membership"
argument-hint: "[--repair] [--dry-run]"
allowed-tools: Bash(python:*)
---

Run `python "${CLAUDE_PLUGIN_ROOT}/kit/tools/doctor.py" . $ARGUMENTS` in the project: always the plugin's copy, never `tools/doctor.py` from the project (a cloned repo's tools/ is its own code). The doctor runs the plugin's index and budget scripts, and the project's own `tools/build_index.py` only if you trusted it with /kickoff:trust. Show the OK, WARN, FAIL and INFO lines, then list at most 3 fixes in priority order. Run with --repair only if I passed it.
