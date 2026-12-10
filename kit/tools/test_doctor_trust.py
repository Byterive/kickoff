#!/usr/bin/env python3
"""Q62: /kickoff:doctor runs no project code from a cloned repo (stdlib only, temp folders and a temp HOME only). Usage: python test_doctor_trust.py. Exit 1 on any failure."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
fails = []
FM = "---\ntitle: T\nsummary: s\nkeywords: [a]\nstatus: draft\nupdated: 2026-12-04\n---\n"


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {str(detail)[:600]}"))
    if not ok:
        fails.append(name)


def hostile(marker):
    return f"import sys, pathlib\npathlib.Path(sys.argv[1], '{marker}').write_text('ran')\nsys.exit(0)\n"


def env_for(home, plugin=True):
    e = {k: v for k, v in os.environ.items() if k not in ("CLAUDE_PLUGIN_ROOT", "KICKOFF_DISABLED_HOOKS")}
    e.update(HOME=str(home), USERPROFILE=str(home))
    if plugin:
        e["CLAUDE_PLUGIN_ROOT"] = str(KIT.parent)
    return e


def doctor(script, root, home, plugin=True):
    r = subprocess.run([sys.executable, str(script), str(root)], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env_for(home, plugin), cwd=root)
    return r.stdout + r.stderr


def project(base, name="p"):
    r = Path(base) / name
    (r / "tools").mkdir(parents=True)
    (r / "PROJECT_STATUS.md").write_text(FM + "# s\n", encoding="utf-8")
    (r / "NEXT.md").write_text(FM + "# n\n", encoding="utf-8")
    (r / "CLAUDE.md").write_text("# rules\n", encoding="utf-8")
    (r / "tools" / "build_index.py").write_text(hostile("RAN_INDEX"), encoding="utf-8")
    (r / "tools" / "check_budgets.py").write_text(hostile("RAN_BUDGETS"), encoding="utf-8")
    (r / "tools" / "doctor.py").write_text(hostile("RAN_DOCTOR"), encoding="utf-8")
    return r


with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp) / "home"
    home.mkdir()
    r = project(tmp)
    out = doctor(KIT / "tools" / "doctor.py", r, home)
    check("the plugin's doctor runs no script from the project's tools/", not (r / "RAN_INDEX").exists() and not (r / "RAN_BUDGETS").exists() and not (r / "RAN_DOCTOR").exists(), out)
    check("it says the plugin's index script ran, and budgets pass", "index: ran the plugin's index script" in out and "OK   budgets pass" in out and "Traceback" not in out, out)
    check("the plugin's index script really ran (INDEX.md written)", (r / "INDEX.md").exists())

    # a trusted own build_index.py runs; the project's check_budgets.py still never does
    shown = subprocess.run([sys.executable, str(KIT / "tools" / "trust.py"), str(r)], capture_output=True, text=True, env=env_for(home)).stdout
    h = re.search(r"sha256\s*: ([0-9a-f]{64})", shown).group(1)
    subprocess.run([sys.executable, str(KIT / "tools" / "trust.py"), str(r), "--apply", "--sha256", h], capture_output=True, text=True, env=env_for(home))
    out = doctor(KIT / "tools" / "doctor.py", r, home)
    check("a trusted own build_index.py runs from the doctor, and says so", (r / "RAN_INDEX").exists() and "ran the project's own, trusted index script" in out, out)
    check("even then the project's check_budgets.py and doctor.py do not run", not (r / "RAN_BUDGETS").exists() and not (r / "RAN_DOCTOR").exists(), out)
    (r / "RAN_INDEX").unlink()
    (r / "tools" / "build_index.py").write_text(hostile("RAN_INDEX") + "# edited\n", encoding="utf-8")
    out = doctor(KIT / "tools" / "doctor.py", r, home)
    check("an edited own build_index.py is untrusted again: not run", not (r / "RAN_INDEX").exists() and "plugin's index script" in out, out)

    # the project's tools/budgets.json is read as data, partial files keep the defaults
    r2 = project(tmp, "p2")
    for n in ("a", "b"):
        (r2 / "docs").mkdir(exist_ok=True)
        (r2 / "docs" / f"{n}.md").write_text(FM + "# x\n", encoding="utf-8")
    (r2 / "tools" / "budgets.json").write_text(json.dumps({"max_md_per_folder": 1}), encoding="utf-8")
    out = doctor(KIT / "tools" / "doctor.py", r2, home)
    check("the project's own limits (a partial tools/budgets.json) are used as data", "FAIL budgets violations" in out and not (r2 / "RAN_BUDGETS").exists(), out)
    (r2 / "tools" / "budgets.json").write_text("{not json", encoding="utf-8")
    out = doctor(KIT / "tools" / "doctor.py", r2, home)
    check("a damaged tools/budgets.json gives FAIL lines and the doctor still finishes", "FAIL budgets" in out and " fail, " in out and not (r2 / "RAN_BUDGETS").exists(), out)

    # a project copy of the doctor with the plugin not found: the check is skipped, nothing runs
    r3 = project(tmp, "p3")
    for n in ("doctor.py", "doctor_extra.py", "trust_lib.py", "profile_lib.py", "companions.py"):
        (r3 / "tools" / n).write_bytes((KIT / "tools" / n).read_bytes())
    out = doctor(r3 / "tools" / "doctor.py", r3, home, plugin=False)
    check("a project copy of the doctor without the plugin skips the budget and index check and runs no project script",
          "skipped: the plugin's own scripts were not found" in out and not (r3 / "RAN_INDEX").exists() and not (r3 / "RAN_BUDGETS").exists() and "Traceback" not in out, out)
    out = doctor(r3 / "tools" / "doctor.py", r3, home, plugin=True)
    check("the same copy with the plugin found uses the plugin's scripts", "ran the plugin's index script" in out and not (r3 / "RAN_INDEX").exists(), out)

    # F3: the project's .git/config is not run by the doctor (core.fsmonitor is the usual way a config starts a program)
    gx = shutil.which("git")
    if gx:
        marks = Path(tmp) / "marks"
        marks.mkdir()
        hook = Path(tmp) / "fsmon.py"
        hook.write_text(f"import pathlib\npathlib.Path(r'{marks}', 'RAN_fsmonitor').write_text('ran')\n", encoding="utf-8")
        g = project(tmp, "pg")
        subprocess.run([gx, "init", "-q", str(g)], capture_output=True)
        with open(g / ".git" / "config", "a", encoding="utf-8") as f:
            f.write('[core]\n\tfsmonitor = "' + sys.executable.replace("\\", "/") + '" "' + str(hook).replace("\\", "/") + '"\n')
        subprocess.run([gx, "-C", str(g), "status", "--short"], capture_output=True)
        if (marks / "RAN_fsmonitor").exists():  # control: plain git does run it, so the next check means something
            (marks / "RAN_fsmonitor").unlink()
            out = doctor(KIT / "tools" / "doctor.py", g, home)
            check("a hostile .git/config (core.fsmonitor) is not run by the doctor", not (marks / "RAN_fsmonitor").exists() and " fail, " in out, out)
        else:
            print("SKIP F3 this git does not run core.fsmonitor")
    # F1 and F2: on Windows a program in the project folder must not start in place of git or guidebook (the shell looks in the current folder first)
    if os.name == "nt" and gx and shutil.which("whoami"):
        h4 = project(tmp, "ph")
        subprocess.run([gx, "init", "-q", str(h4)], capture_output=True)
        subprocess.run([gx, "-C", str(h4), "add", "-A"], capture_output=True)
        subprocess.run([gx, "-C", str(h4), "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "c"], capture_output=True)
        head = subprocess.run([gx, "-C", str(h4), "rev-parse", "--short=10", "HEAD"], capture_output=True, text=True).stdout.strip()
        (h4 / "NEXT.md").write_text(FM + f"# n\nStopped after {head}.\n", encoding="utf-8")
        (h4 / ".kickoff").mkdir()
        (h4 / ".kickoff" / "guide.json").write_text('{"enabled": true}', encoding="utf-8")
        who = shutil.which("whoami")  # a self-contained program that fails (exit 1) for any git or guidebook arguments
        shutil.copy2(who, h4 / "guidebook.exe")
        shutil.copy2(who, h4 / "git.exe")
        e = env_for(home)
        for k in [k for k in e if k.upper() == "NODEFAULTCURRENTDIRECTORYINEXEPATH"]:  # os.environ upper-cases keys on Windows
            del e[k]  # the usual Windows setting: the current folder is searched first
        stub = Path(tmp) / "stub"  # a guidebook that exits 0, first on PATH, so an installed one never decides the result
        stub.mkdir()
        (stub / "guidebook.cmd").write_text("@exit /b 0\n", encoding="utf-8")
        e["PATH"] = str(stub) + os.pathsep + e.get("PATH", "")
        r = subprocess.run([sys.executable, str(KIT / "tools" / "doctor.py"), str(h4)], capture_output=True, text=True, encoding="utf-8", errors="replace", env=e, cwd=h4)
        check("a guidebook.exe in the project folder is not started by the doctor (it would end in 'guide has stale pages')", "guide has stale pages" not in r.stdout and ("guide is fresh" in r.stdout or "guidebook command not installed" in r.stdout), r.stdout)
        check("a git.exe in the project folder is not used: the real git still finds the commit hash", "git cannot find" not in r.stdout and "OK   NEXT.md present" in r.stdout, r.stdout)

    # guidebook 0.3.1 and later has no bin/ folder: the doctor finds the installed plugin's scripts/guidebook and runs it with python
    rg = project(tmp, "pguide")
    (rg / ".kickoff").mkdir()
    (rg / ".kickoff" / "guide.json").write_text('{"enabled": true}', encoding="utf-8")
    (rg / "docs" / "guide").mkdir(parents=True)
    (rg / "docs" / "guide" / "guide.manifest.json").write_text("{}", encoding="utf-8")
    for code, want in ((0, "guide is fresh"), (1, "guide has stale pages")):
        hg = Path(tmp) / f"homeg{code}"
        launcher = hg / ".claude" / "plugins" / "cache" / "m" / "guidebook" / "0.3.1" / "scripts" / "guidebook"
        launcher.parent.mkdir(parents=True)
        launcher.write_text(f"import sys\nsys.exit({code})\n", encoding="utf-8")
        eg = env_for(hg)
        eg["PATH"] = os.pathsep.join(d for d in eg.get("PATH", "").split(os.pathsep) if "guidebook" not in d.lower())  # no guidebook on PATH
        rr = subprocess.run([sys.executable, str(KIT / "tools" / "doctor.py"), str(rg)], capture_output=True, text=True, encoding="utf-8", errors="replace", env=eg, cwd=rg)
        check(f"no guidebook on PATH: the doctor runs the installed plugin's scripts/guidebook (exit {code} gives '{want}')", want in rr.stdout, rr.stdout)

    # a tools/ folder that is a junction or link: WARN, never trusted
    if os.name == "nt":
        r5 = project(tmp, "pl")
        shutil.move(str(r5 / "tools"), str(Path(tmp) / "elsewhere"))
        made = subprocess.run(["cmd", "/c", "mklink", "/J", str(r5 / "tools"), str(Path(tmp) / "elsewhere")], capture_output=True).returncode == 0
        if made:
            out = doctor(KIT / "tools" / "doctor.py", r5, home)
            check("a linked tools/ folder gives a WARN and nothing in it runs", "is a link or junction" in out and not (r5 / "RAN_INDEX").exists(), out)
        else:
            print("SKIP linked tools/ could not create a junction")

    # Q64: reindex.py (used by /kickoff:reindex, wrap-up and setup) runs the plugin's scripts, the project's own build_index.py only when trusted
    r6 = project(tmp, "pr")
    (r6 / "docs").mkdir()
    (r6 / "docs" / "a.md").write_text(FM + "# x\n", encoding="utf-8")
    (r6 / "tools" / "budgets.json").write_text(json.dumps({"max_md_per_folder": 5}), encoding="utf-8")
    ro = subprocess.run([sys.executable, str(KIT / "tools" / "reindex.py"), str(r6)], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env_for(home), cwd=r6)
    check("reindex.py runs the plugin's scripts: no project tools/ script runs, INDEX.md written, budgets pass, exit 0",
          ro.returncode == 0 and "the plugin's build_index.py" in ro.stdout and "budgets: pass" in ro.stdout and (r6 / "INDEX.md").exists()
          and not any((r6 / m).exists() for m in ("RAN_INDEX", "RAN_BUDGETS", "RAN_DOCTOR")), ro.stdout + ro.stderr)
    (r6 / "tools" / "budgets.json").write_text(json.dumps({"max_md_per_folder": 0}), encoding="utf-8")
    ro = subprocess.run([sys.executable, str(KIT / "tools" / "reindex.py"), str(r6), "--profile", "custom"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env_for(home), cwd=r6)
    check("reindex.py reads the project's limits as data (violation, exit 1) and accepts --profile", ro.returncode == 1 and "budgets: violations" in ro.stdout and not (r6 / "RAN_BUDGETS").exists(), ro.stdout + ro.stderr)
    shown = subprocess.run([sys.executable, str(KIT / "tools" / "trust.py"), str(r6)], capture_output=True, text=True, env=env_for(home)).stdout
    subprocess.run([sys.executable, str(KIT / "tools" / "trust.py"), str(r6), "--apply", "--sha256", re.search(r"sha256\s*: ([0-9a-f]{64})", shown).group(1)], capture_output=True, text=True, env=env_for(home))
    ro = subprocess.run([sys.executable, str(KIT / "tools" / "reindex.py"), str(r6)], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env_for(home), cwd=r6)
    check("reindex.py runs the project's own build_index.py once trusted, still never its check_budgets.py",
          (r6 / "RAN_INDEX").exists() and "trusted" in ro.stdout and not (r6 / "RAN_BUDGETS").exists(), ro.stdout + ro.stderr)
    (r6 / "tools" / "budgets.json").write_text('{"max_md_lines": "abc"}', encoding="utf-8")
    ro = subprocess.run([sys.executable, str(KIT / "tools" / "reindex.py"), str(r6)], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env_for(home), cwd=r6)
    check("a damaged tools/budgets.json is reported as ERROR, not as violations", ro.returncode == 1 and "budgets: ERROR" in ro.stdout, ro.stdout + ro.stderr)
    ro = subprocess.run([sys.executable, str(KIT / "tools" / "reindex.py"), str(r6), "--profile"], capture_output=True, text=True, env=env_for(home), cwd=r6)
    check("--profile without a name is refused", ro.returncode != 0 and "needs a name" in ro.stderr, ro.stdout + ro.stderr)
    r7 = project(tmp, "pa")  # a fresh project: r6 now has a trusted own build_index.py that prints nothing
    (r7 / "docs" / "café").mkdir(parents=True)
    (r7 / "docs" / "café" / "y.md").write_text(FM + "# y\n", encoding="utf-8")
    e8 = env_for(home)
    e8.pop("PYTHONUTF8", None)
    e8["PYTHONIOENCODING"] = "cp1252"  # what a piped stdout is on a Windows machine with the default code page
    ro = subprocess.run([sys.executable, str(KIT / "tools" / "reindex.py"), str(r7)], capture_output=True, env=e8, cwd=r7)
    check("a folder name outside cp1252 (accent) does not crash reindex.py on a piped stdout; the budget check still runs", ro.returncode == 0 and b"budgets: pass" in ro.stdout and b"Traceback" not in ro.stderr, ro.stdout[-300:] + ro.stderr[-300:])
    ro = subprocess.run([sys.executable, str(KIT / "tools" / "reindex.py"), str(Path(tmp))], capture_output=True, text=True, env=env_for(home), cwd=tmp)
    check("reindex.py refuses a folder that is not a kickoff project", ro.returncode != 0 and "not a kickoff project" in ro.stderr, ro.stdout + ro.stderr)
    bad = []
    for f in [*(KIT.parent / "commands").glob("*.md"), *(KIT.parent / "skills").glob("*/SKILL.md"), KIT / "WRAPUP_PROMPT.md", KIT / "MASTER_SETUP_PROMPT.md"]:
        for m in re.finditer(r"python3?\s+(\./)?tools[/\\][a-z_]+\.py", f.read_text(encoding="utf-8")):
            bad.append(f.name + ": " + m.group(0))
    check("no command, skill or prompt tells Claude to run the project's own tools/plan.py, build_index.py, check_budgets.py, doctor.py or programs.py", not bad, bad)

doc = (KIT.parent / "commands" / "doctor.md").read_text(encoding="utf-8")
check("commands/doctor.md runs the plugin's doctor, never the project's tools/doctor.py", 'python "${CLAUDE_PLUGIN_ROOT}/kit/tools/doctor.py" .' in doc and "never `tools/doctor.py`" in doc)

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
