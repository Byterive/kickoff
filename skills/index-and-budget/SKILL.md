---
name: index-and-budget
description: Regenerate INDEX.md files and enforce documentation/code budgets in a kickoff project. Use before committing, before ending a session, or when asked to reindex or check budgets.
---

# index-and-budget

1. Find the project root (folder containing PROJECT_STATUS.md).
2. Run `python "${CLAUDE_PLUGIN_ROOT}/kit/tools/reindex.py" . --profile <PROFILE>` (profile is named in CLAUDE.md; omit the flag if unknown; if `${CLAUDE_PLUGIN_ROOT}` is not set use `<skill base dir>/../../kit/tools/reindex.py`). It runs the plugin's index and budget scripts and reads the project's `tools/budgets.json` as data. The project's own `tools/build_index.py` runs only if I trusted it with /kickoff:trust; its `tools/check_budgets.py` never runs (a cloned repo's tools/ is its own code).
3. For every violation: missing frontmatter or empty summary -> write a specific one-sentence summary; file too long -> split into focused files with their own frontmatter, or condense; too many files in a folder -> create subfolders. Re-run both tools until clean.
4. Never raise a budget in `tools/budgets.json` without asking the user first.
5. Report which files you changed and the final tool output.
