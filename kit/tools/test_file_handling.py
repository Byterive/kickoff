#!/usr/bin/env python3
"""Tests for 1.5.1 file handling (stdlib only): undo refuses a linked before.json or manifest.json, tools print non-ASCII names on a
cp1252 output, the index and budget scripts leave a subfolder with its own .git alone. Usage: python test_file_handling.py"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

T = Path(__file__).resolve().parent
fails = []
FM = "---\ntitle: T\nsummary: Test file.\nkeywords: [t]\nstatus: draft\nupdated: 2026-12-08\n---\n"
NARROW = dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0")  # what a piped output gets on Windows
NAME = "Á→note"  # the arrow cannot be encoded in cp1252; the UTF-8 bytes of the A cannot be decoded as cp1252


def check(label, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + label + ("" if ok else "  " + ascii(str(detail)[-300:])))
    if not ok:
        fails.append(label)


def run(tool, *args, env=NARROW):
    return subprocess.run([sys.executable, str(T / tool), *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)


def make_link(kind, target, link):
    try:
        if kind == "junction":
            return os.name == "nt" and subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True).returncode == 0
        os.link(target, link) if kind == "hard link" else os.symlink(target, link)
        return True
    except OSError:
        return False


# ---- undo and a linked record file -------------------------------------------------------------------------------
for kind in ("symlink", "junction", "hard link"):
    for name in ("before.json", "manifest.json"):
        for state in ("a target", "no target")[:1 if kind == "hard link" else 2]:  # a hard link cannot dangle
            with tempfile.TemporaryDirectory() as d:
                r, out = Path(d) / "p", Path(d) / "outside"
                (r / ".kickoff").mkdir(parents=True)
                (r / "made.txt").write_text("x", encoding="utf-8")
                if kind == "junction":
                    out.mkdir()
                    (out / "keep").write_text("precious", encoding="utf-8")
                else:
                    out.write_text("precious", encoding="utf-8")
                link = r / ".kickoff" / name
                label = f"undo refuses {name} as a {kind} with {state}, in every mode"
                if not make_link(kind, out, link):
                    print(f"SKIP {label} (this system does not allow creating the {kind})")
                    continue
                if state == "no target":
                    (out / "keep").unlink() if kind == "junction" else out.unlink()
                    out.rmdir() if kind == "junction" else None
                results = [run("undo.py", r, *flags) for flags in (("--snapshot",), ("--record",), (), ("--apply",))]
                untouched = not out.exists() if state == "no target" else (out / "keep" if kind == "junction" else out).read_text(encoding="utf-8") == "precious"
                check(label, all(p.returncode != 0 and "refused" in p.stderr and "Traceback" not in p.stderr for p in results)
                      and untouched and (r / "made.txt").exists(), [p.stderr[-80:] for p in results])
                os.rmdir(link) if kind == "junction" else link.unlink(missing_ok=True)  # an unguarded apply removes it

# ---- non-ASCII names on a cp1252 output ---------------------------------------------------------------------------
with tempfile.TemporaryDirectory() as d:
    r = Path(d)
    (r / "PROJECT_STATUS.md").write_text(FM, encoding="utf-8")
    (r / "tools").mkdir()
    for f in ("check_budgets.py", "build_index.py", "budgets.json"):
        (r / "tools" / f).write_bytes((T / f).read_bytes())
    (r / NAME).mkdir()
    (r / NAME / f"{NAME}.md").write_text("no front matter\n", encoding="utf-8")
    p = run("build_index.py", r, "--verbose")
    check("build_index prints a non-ASCII name", p.returncode == 0 and NAME in p.stdout and "Unicode" not in p.stderr, p.stderr)
    p = run("check_budgets.py", r)
    check("check_budgets prints a non-ASCII name", p.returncode == 1 and f"{NAME}.md: missing frontmatter" in p.stdout, p.stderr)
    (r / NAME / "INDEX.md").unlink()
    p = run("doctor.py", r)
    check("doctor reads the index output with a non-ASCII name", "Traceback" not in p.stderr and "Unicode" not in p.stderr and NAME in p.stdout, p.stderr or p.stdout)
    (r / ".kickoff").mkdir(exist_ok=True)
    (r / ".kickoff" / "manifest.json").write_text(json.dumps({"created": {f"{NAME}/{NAME}.md": hashlib.sha256(b"x").hexdigest()}, "changed": []}), encoding="utf-8")
    p = run("undo.py", r)
    check("undo prints a non-ASCII name", p.returncode == 0 and NAME in p.stdout, p.stderr)

LIBRARIES = {"doctor_extra.py"}  # imported by a tool that sets the output itself
silent = [f.name for f in sorted(T.glob("*.py")) if not f.name.startswith(("test_", "smoke_")) and not f.name.endswith("_lib.py")
          and f.name not in LIBRARIES and "print(" in f.read_text(encoding="utf-8") and 'reconfigure(encoding="utf-8"' not in f.read_text(encoding="utf-8")]
check("every tool that prints sets UTF-8 output", not silent, silent)

# ---- a subfolder with its own .git is another project ------------------------------------------------------------
with tempfile.TemporaryDirectory() as d:
    r = Path(d)
    (r / "PROJECT_STATUS.md").write_text(FM, encoding="utf-8")
    for sub in ("plain", "cloned", "module", "wrap/inner"):
        (r / sub).mkdir(parents=True)
        (r / sub / "page.md").write_text("no front matter\n" if sub != "plain" else FM, encoding="utf-8")
    (r / "cloned" / ".git").mkdir()
    (r / "module" / ".git").write_text("gitdir: ../elsewhere\n", encoding="utf-8")  # what a submodule or worktree has
    (r / "wrap" / "inner" / ".git").mkdir()
    (r / "module" / "INDEX.md").write_text("<!-- GENERATED by tools/build_index.py. Do not edit. -->\nold\n", encoding="utf-8")
    p = run("build_index.py", r)
    root_index = (r / "INDEX.md").read_text(encoding="utf-8")
    check("the indexer writes nothing inside a nested repository", not (r / "cloned" / "INDEX.md").exists() and not (r / "wrap" / "inner" / "INDEX.md").exists()
          and (r / "module" / "INDEX.md").read_text(encoding="utf-8").endswith("old\n"), p.stdout)
    check("the root index links the ordinary folder only", "plain/INDEX.md" in root_index and not any(s in root_index for s in ("cloned/", "module/", "wrap/")), root_index)
    check("the indexer says what it skipped", "skipped 3 folder(s) with their own .git: cloned, module, wrap/inner" in p.stdout, p.stdout)
    p = run("check_budgets.py", r)
    check("the budget check skips nested repositories and says so",
          p.returncode == 0 and "skipped 3 folder(s) with their own .git: cloned, module, wrap/inner" in p.stdout, p.stdout)

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
