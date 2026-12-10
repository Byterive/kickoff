#!/usr/bin/env python3
"""The release archive of the last commit holds every tracked file except the records and dev folders (stdlib only).

Usage: python test_archive.py. Exit 1 on any failure. It reads `git archive HEAD`, which follows the committed .gitattributes, so an
export-ignore pattern that matches at any depth is seen. Outside the plugin's own git checkout (an installed copy, a built release
folder) there is nothing to compare, so it prints SKIP and exits 0."""
import io
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORDS = {"CLAUDE.md", "PROJECT_BRIEF.md", "PROJECT_STATUS.md", "NEXT.md", "DECISIONS.md", "REQUIREMENTS.md", "OPEN_QUESTIONS.md", "OPEN_QUESTIONS.html"}
DEV_FILES = {"PATTERN_BRIEF_card-schema-2.md"}  # a draft brief kept in dev, export-ignored on purpose (Branding fix, 1.6.0)
DEV_DIRS = {".claude", ".kickoff", "_audit", "exchange", ".github"}  # at the repository root only
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {detail}"))
    if not ok:
        fails.append(name)


def may_be_left_out(path):
    top, slash, _ = path.partition("/")
    return path in RECORDS or path in DEV_FILES or bool(slash) and top in DEV_DIRS or path.rsplit("/", 1)[-1] == "INDEX.md"


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True)


top = git("rev-parse", "--show-toplevel") if shutil.which("git") else None
if not top or top.returncode != 0 or Path(top.stdout.decode("utf-8").strip()).resolve() != ROOT or git("rev-parse", "-q", "--verify", "HEAD").returncode != 0:
    print("SKIP not the plugin's own git checkout: no release archive to compare\n\n0 failure(s)")
    sys.exit(0)

tracked = {p for p in git("ls-tree", "-r", "-z", "--name-only", "HEAD").stdout.decode("utf-8").split("\0") if p}
made = git("archive", "--format=tar", "HEAD")
check("git archive HEAD runs", made.returncode == 0 and tracked, made.stderr[-300:])
if not fails:
    with tarfile.open(fileobj=io.BytesIO(made.stdout)) as tar:
        shipped = {m.name for m in tar.getmembers() if not m.isdir()}
    lost = sorted(p for p in tracked - shipped if not may_be_left_out(p))
    check("no shipped file is left out of the release archive (export-ignore in .gitattributes)", not lost, f"{len(lost)} left out: " + ", ".join(lost))
    leaked = sorted(p for p in shipped if p in RECORDS or "/" in p and p.split("/", 1)[0] in DEV_DIRS)
    check("no record file or dev folder is in the release archive", not leaked, ", ".join(leaked))

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
