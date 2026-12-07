#!/usr/bin/env python3
"""Regenerate INDEX.md files and check budgets with the plugin's own scripts (stdlib only).

Usage: python reindex.py [project_root] [--profile NAME]
Runs the plugin's build_index.py and check_budgets.py on the project. The project's own tools/build_index.py runs instead only when you
trusted that exact file (kit/tools/trust.py); the project's tools/check_budgets.py never runs, its tools/budgets.json is read as data.
A cloned repository's tools/ code therefore never runs from /kickoff:reindex, /kickoff:wrapup or the doctor. Exit 1 on a failure or a budget violation.
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trust_lib  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # a piped stdout is cp1252 on Windows; folder names may not be
env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
a = sys.argv[1:]
profile = None
if a and a[-1] == "--profile":
    sys.exit("--profile needs a name")
if "--profile" in a[:-1]:
    i = a.index("--profile")
    profile = a[i + 1]
    del a[i:i + 2]
root = Path(a[0]).resolve() if a else Path.cwd()
if not (root / "PROJECT_STATUS.md").exists():
    sys.exit(f"{root} is not a kickoff project (no PROJECT_STATUS.md)")
bundled = HERE / "build_index.py"
index = trust_lib.choose(root, bundled)
budgets = root / "tools" / "budgets.json"
which = "the project's own, trusted build_index.py" if index != str(bundled) else "the plugin's build_index.py"
print(f"index  : {which}")
r1 = subprocess.run([sys.executable, index, str(root), "--verbose"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
print((r1.stdout + r1.stderr).rstrip())
cmd = [sys.executable, str(HERE / "check_budgets.py"), str(root)] + (["--budgets", str(budgets)] if budgets.is_file() else []) + (["--profile", profile] if profile else [])
r2 = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
print("budgets: " + ("pass" if r2.returncode == 0 else "violations" if "BUDGET VIOLATIONS" in r2.stdout else "ERROR (the budget check itself failed, e.g. a damaged tools/budgets.json)"))
print((r2.stdout + r2.stderr).rstrip())
sys.exit(1 if r1.returncode or r2.returncode else 0)
