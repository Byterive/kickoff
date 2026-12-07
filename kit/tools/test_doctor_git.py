#!/usr/bin/env python3
"""doctor.py must not crash when git is not installed (stdlib only, temp folders only). Usage: python test_doctor_git.py. Exit 1 on any failure."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {str(detail)[:500]}"))
    if not ok:
        fails.append(name)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "proj"
    (root / ".git").mkdir(parents=True)                      # looks like a git project; nothing in it is a real repository
    (root / "PROJECT_STATUS.md").write_text("---\ntitle: S\nsummary: s\nkeywords: [a]\nstatus: draft\nupdated: 2026-12-03\n---\n# S\nCommit abcdef1 is mentioned.\n", encoding="utf-8")
    (root / "NEXT.md").write_text("---\ntitle: N\nsummary: n\nkeywords: [a]\nstatus: draft\nupdated: 2026-12-03\n---\n# N\nNothing is committed yet.\n", encoding="utf-8")
    (root / "DECISIONS.md").write_text("# D\n", encoding="utf-8")
    empty = Path(tmp) / "empty-path"
    empty.mkdir()
    env = {"PATH": str(empty), "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""), "HOME": tmp, "USERPROFILE": tmp}
    r = subprocess.run([sys.executable, str(HERE / "doctor.py"), str(root)], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, cwd=tmp)
    out = r.stdout + r.stderr
    check("git not installed: no traceback", "Traceback" not in out and "FileNotFoundError" not in out, out[-600:])
    check("git not installed: the doctor still finishes and prints its summary line", "fail," in r.stdout and "warn" in r.stdout, out[-400:])
    check("git not installed: no false 'commit hash git cannot find' warning and no stale NEXT.md warning from a failed git call",
          "git cannot find" not in out and "talks about uncommitted work" not in out and "was updated" not in out, out[-600:])
    check("git not installed: the output holds no folder path", str(tmp) not in out, out[-300:])

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
