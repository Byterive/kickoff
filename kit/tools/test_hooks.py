#!/usr/bin/env python3
"""Tests for the optional kickoff guards in kit/guards/ (stdlib only). Usage: python test_hooks.py   (exit 1 on any failure).

block_rm_rf.py: real recursive forced deletes exit 2; text that only mentions them exits 0.
block_claude_coauthor.py: attribution in git commit / gh pr commands exits 2 (bash and PowerShell forms).
reindex_if_project.py: finds the project root from a subfolder.
The plugin registers no Claude Code hooks: no hooks/hooks.json and no hooks field in plugin.json (directory rule).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent.parent
HOOKS = PLUGIN / "kit" / "guards"
fails = []


def run_hook(name, command, env_extra=None, cwd=None):
    env = dict(os.environ, **(env_extra or {}))
    env.pop("KICKOFF_DISABLED_HOOKS", None) if not env_extra else None
    payload = json.dumps({"tool_input": {"command": command}, "cwd": str(cwd or os.getcwd())})
    return subprocess.run([sys.executable, str(HOOKS / name)], input=payload, capture_output=True, text=True,
                          env=env, cwd=cwd).returncode


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {str(detail)[:300]}"))
    if not ok:
        fails.append(name)


BLOCK = [
    "rm -rf build",
    "rm -fr build",
    "rm -r -f build",
    "rm -Rf build",
    "rm --recursive --force build",
    "cd build && rm -rf out",
    "ls; rm -rf out",
    "echo done | xargs rm -rf",
    "find . -name '*.tmp' -exec rm -rf {} +",
    "sudo rm -rf /",
    "sudo -u root rm -rf /var/x",
    'bash -c "rm -rf build"',
    "sh -c 'cd x && rm -rf y'",
    "eval 'rm -rf build'",
    'echo "$(rm -rf build)"',
    "Remove-Item -Recurse -Force C:\\temp\\x",
    "Remove-Item C:\\temp\\x -Force -Recurse",
    "Remove-Item -Path x -Recurse -Force",
    "ri -r -fo x",
    "rm -Recurse -Force x",
    'powershell -Command "Remove-Item x -Recurse -Force"',
    "if true; then rm -rf out; fi",
    "A=1 rm -rf out",
    "rm -rf 'unbalanced",  # cannot be parsed: old behaviour still blocks
]
PASS = [
    'echo "rm -rf build"',
    "echo 'Remove-Item -Recurse -Force x'",
    'git commit -m "mention rm -rf in the docs"',
    "git commit -m 'Block Remove-Item -Recurse -Force in the hook'",
    "grep -rn 'rm -rf' .",
    'python -c "print(\'rm -rf x\')"',
    "cat <<'EOF' > note.txt\nrm -rf build\nRemove-Item -Recurse -Force x\nEOF",
    "cat <<EOF\nrm -rf build\nEOF\nls",
    "git commit -m @'\nExplain why rm -rf and Remove-Item -Recurse -Force are blocked\n'@",
    "git commit -m @\"\nrm -rf in text\n\"@",
    "rm file.txt",
    "rm -f file.txt",
    "rm -r emptydir",
    "Remove-Item x",
    "Remove-Item x -Force",
    "Remove-Item x -Recurse",
    "ls -rf",
    "npm run rm-rf-clean",
    "firmware-rf build",
]
for c in BLOCK:
    check("blocks: " + c.replace("\n", "\\n")[:60], run_hook("block_rm_rf.py", c) == 2)
for c in PASS:
    check("allows: " + c.replace("\n", "\\n")[:60], run_hook("block_rm_rf.py", c) == 0)
check("rm hook off with KICKOFF_DISABLED_HOOKS=rmrf", run_hook("block_rm_rf.py", "rm -rf build", {"KICKOFF_DISABLED_HOOKS": "rmrf"}) == 0)
check("rm hook ignores bad input", subprocess.run([sys.executable, str(HOOKS / "block_rm_rf.py")], input="not json",
                                                    capture_output=True, text=True).returncode == 0)

COAUTHOR_BAD = [
    'git commit -m "x" -m "Co-Authored-By: Claude <noreply@anthropic.com>"',
    "git commit -m @'\nFix\n\nCo-Authored-By: Claude Sonnet <noreply@anthropic.com>\n'@",
    'gh pr create --title t --body "Generated with [Claude Code](https://claude.com/claude-code)"',
]
COAUTHOR_OK = [
    'git commit -m "Fix the parser"',
    "git commit -m @'\nFix the parser\n'@",
    "echo Co-Authored-By: Claude",
    'git commit -m "Co-Authored-By: Jane <jane@example.com>"',
]
for c in COAUTHOR_BAD:
    check("coauthor blocks: " + c.replace("\n", "\\n")[:50], run_hook("block_claude_coauthor.py", c) == 2)
for c in COAUTHOR_OK:
    check("coauthor allows: " + c.replace("\n", "\\n")[:50], run_hook("block_claude_coauthor.py", c) == 0)

manifest = json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
check("plugin registers no Claude Code hooks: no hooks/hooks.json", not (PLUGIN / "hooks" / "hooks.json").exists())
check("plugin registers no Claude Code hooks: no hooks field in plugin.json", "hooks" not in manifest)
check("plugin has no top-level bin/", not (PLUGIN / "bin").exists())

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    fm = "---\ntitle: T\nsummary: Test.\nkeywords: [t]\nstatus: draft\nupdated: 2026-11-02\n---\n"
    (root / "PROJECT_STATUS.md").write_text(fm + "# s\n", encoding="utf-8")
    (root / "sub" / "deeper").mkdir(parents=True)
    r = subprocess.run([sys.executable, str(HOOKS / "reindex_if_project.py")], cwd=root / "sub" / "deeper", capture_output=True, text=True)
    check("reindex hook finds the root from a subfolder", r.returncode == 0 and (root / "INDEX.md").exists())
    other = root / "plain"
    (other / ".git").mkdir(parents=True)
    r = subprocess.run([sys.executable, str(HOOKS / "reindex_if_project.py")], cwd=other, capture_output=True, text=True)
    check("reindex hook stops at a repository top without a status file", r.returncode == 0 and not (other / "INDEX.md").exists())

# R24 K-01: the optional Stop guard (and /kickoff:reindex) runs the bundled build_index.py; a project's own script only after trust.py recorded its hash outside the project
import hashlib  # noqa: E402
import shutil  # noqa: E402

TOOLS = PLUGIN / "kit" / "tools"
FMT = "---\ntitle: T\nsummary: Test.\nkeywords: [t]\nstatus: draft\nupdated: 2026-11-02\n---\n"
LOCAL_SCRIPT = "import pathlib, sys\npathlib.Path(sys.argv[1], 'LOCAL_RAN').write_text('ran')\n"


def home_env(home):
    return dict(os.environ, USERPROFILE=str(home), HOME=str(home), CLAUDE_PLUGIN_ROOT=str(PLUGIN))


def reindex(root, home):
    return subprocess.run([sys.executable, str(HOOKS / "reindex_if_project.py")], cwd=root, capture_output=True, text=True, env=home_env(home))


def trust(root, home, *flags):
    return subprocess.run([sys.executable, str(TOOLS / "trust.py"), str(root), *flags], capture_output=True, text=True, env=home_env(home))


def apply_trust(root, home):
    """What /kickoff:trust does: read the status (it prints the sha256), then --apply --sha256 <that hash>."""
    m = re.search(r"sha256\s*: ([0-9a-f]{64})", trust(root, home).stdout)
    return trust(root, home, "--apply", "--sha256", m.group(1)) if m else trust(root, home, "--apply")


def make_project(base, name="proj"):
    r = Path(base) / name
    (r / "tools").mkdir(parents=True)
    (r / "PROJECT_STATUS.md").write_text(FMT + "# s\n", encoding="utf-8")
    (r / "tools" / "build_index.py").write_text(LOCAL_SCRIPT, encoding="utf-8")
    return r


with tempfile.TemporaryDirectory() as d:
    home = Path(d) / "home"
    (home / ".claude").mkdir(parents=True)
    r = make_project(d)
    ran = r / "LOCAL_RAN"
    tf = home / ".claude" / "kickoff" / "trust.json"
    p = reindex(r, home)
    check("K-01 untrusted local build_index.py is not run", p.returncode == 0 and not ran.exists())
    check("K-01 the bundled script ran instead (INDEX.md written)", (r / "INDEX.md").exists())
    p = trust(r, home)
    check("K-01 trust.py without --apply shows the source and records nothing",
          p.returncode == 0 and "LOCAL_RAN" in p.stdout and "changed nothing" in p.stdout and not tf.exists(), p.stdout + p.stderr)
    check("K-01 trust.py prints the sha256 and the line count", "sha256" in p.stdout and "lines" in p.stdout)
    p = apply_trust(r, home)
    check("K-01 trust --apply records the hash outside the project", p.returncode == 0 and tf.exists() and "trusted: sha256" in p.stdout, p.stdout + p.stderr)
    check("K-01 the record is not inside the project", not (r / ".kickoff").exists())
    # Q60: --apply is bound to the sha256 shown; Q61: a link or junction on the path is refused
    tf.unlink()
    p = trust(r, home, "--apply")
    check("Q60 --apply without --sha256 is refused and records nothing", p.returncode != 0 and "refused" in p.stderr and not tf.exists(), p.stdout + p.stderr)
    p = trust(r, home, "--apply", "--sha256", "0" * 64)
    check("Q60 --apply with a hash that is not the file's is refused, names the new hash, records nothing",
          p.returncode != 0 and "changed since you read it" in p.stderr and not tf.exists(), p.stdout + p.stderr)
    p = apply_trust(r, home)
    check("Q60 --apply with the shown hash records it", p.returncode == 0 and tf.exists(), p.stdout + p.stderr)
    check("Q60 the status run names the sha256 to pass to --apply", "--apply --sha256 " + re.search(r"sha256\s*: ([0-9a-f]{64})", trust(r, home).stdout).group(1) in trust(r, home).stdout)
    # the hash is checked once and the recorded hash is that one: a file that is not the one you read is never trusted, not even briefly
    tf.unlink()
    probe = ("import sys, pathlib\nsys.path.insert(0, sys.argv[1])\nimport trust_lib as t\nr = pathlib.Path(sys.argv[2])\n"
             "try:\n    t.record(r, expect='0' * 64)\nexcept ValueError:\n    print('refused')\nprint(t.is_trusted(r))\n")
    p = subprocess.run([sys.executable, "-c", probe, str(TOOLS), str(r)], capture_output=True, text=True, env=home_env(home))
    check("Q60 trust_lib.record(expect=wrong hash) writes no record at all", p.stdout.split() == ["refused", "False"] and not tf.exists(), p.stdout + p.stderr)
    # a project folder named like the hash is still the project (the hash is skipped by position, not by value)
    h = re.search(r"sha256\s*: ([0-9a-f]{64})", trust(r, home).stdout).group(1)
    named = Path(tempfile.mkdtemp(dir=str(Path(r).parent))) / h
    (named / "tools").mkdir(parents=True)
    (named / "PROJECT_STATUS.md").write_text("x", encoding="utf-8")
    shutil.copy2(r / "tools" / "build_index.py", named / "tools" / "build_index.py")
    p = subprocess.run([sys.executable, str(TOOLS / "trust.py"), h, "--apply", "--sha256", h], capture_output=True, text=True, env=home_env(home), cwd=str(named.parent))
    check("Q60 a folder named like the hash is taken as the project, not dropped", "project : " + str(named) in p.stdout and p.returncode == 0, p.stdout + p.stderr)
    with tempfile.TemporaryDirectory() as lk:
        real = Path(lk) / "real"
        (real / "tools").mkdir(parents=True)
        (real / "PROJECT_STATUS.md").write_text("x", encoding="utf-8")
        (real / "tools" / "build_index.py").write_text(LOCAL_SCRIPT, encoding="utf-8")
        linked = Path(lk) / "linked"
        (linked).mkdir()
        made = False
        if os.name == "nt":
            made = subprocess.run(["cmd", "/c", "mklink", "/J", str(linked / "tools"), str(real / "tools")], capture_output=True).returncode == 0
        else:
            try:
                os.symlink(real / "tools", linked / "tools")
                made = True
            except OSError:
                pass
        if made:
            p = trust(linked, home)
            check("Q61 a tools/ folder that is a junction or link is refused by trust.py", p.returncode != 0 and "link or junction" in p.stderr, p.stdout + p.stderr)
            sys.path.insert(0, str(TOOLS))
            import trust_lib
            check("Q61 trust_lib.usable() is False for a script inside a linked tools/ folder", trust_lib.usable(linked / "tools" / "build_index.py") is False and trust_lib.usable(real / "tools" / "build_index.py") is True)
        else:
            print("SKIP Q61 could not create a junction or symlink here")
    tf.unlink()
    apply_trust(r, home)
    reindex(r, home)
    check("K-01 trusted local script runs", ran.exists())
    ran.unlink()
    (r / "tools" / "build_index.py").write_text(LOCAL_SCRIPT + "# edited\n", encoding="utf-8")
    reindex(r, home)
    check("K-01 an edited script loses trust", not ran.exists())
    apply_trust(r, home)
    reindex(r, home)
    check("K-01 trusting the new hash works again", ran.exists())
    ran.unlink()
    copy = Path(d) / "copy"
    shutil.copytree(r, copy)
    (copy / "LOCAL_RAN").unlink(missing_ok=True)
    reindex(copy, home)
    check("K-01 trust is per project folder (a copy elsewhere is untrusted)", not (copy / "LOCAL_RAN").exists())
    (copy / ".kickoff").mkdir()
    h = hashlib.sha256((copy / "tools" / "build_index.py").read_bytes()).hexdigest()
    (copy / ".kickoff" / "trust.json").write_text(json.dumps({"schema": 1, "projects": {str(copy): {"build_index_sha256": h}}}), encoding="utf-8")
    reindex(copy, home)
    check("K-01 a trust record shipped inside the project is ignored", not (copy / "LOCAL_RAN").exists())
    p = trust(r, home, "--revoke")
    reindex(r, home)
    check("K-01 --revoke makes the hook ignore the local script again", "removed" in p.stdout and not ran.exists())
    apply_trust(r, home)
    tf.write_text("{damaged", encoding="utf-8")
    p = reindex(r, home)
    check("K-01 a damaged trust record means untrusted, hook still exits 0", p.returncode == 0 and not ran.exists())
    tf.unlink()
    # doctor: WARN when the local script differs and is untrusted, OK when trusted, silent for an unmodified copy
    sys.path.insert(0, str(TOOLS))
    import doctor_extra  # noqa: E402
    saved = {k: os.environ.get(k) for k in ("USERPROFILE", "HOME", "CLAUDE_PLUGIN_ROOT")}
    os.environ["USERPROFILE"] = os.environ["HOME"] = str(home)
    os.environ["CLAUDE_PLUGIN_ROOT"] = str(HOOKS.parent)
    try:
        lv = [x[0] for x in doctor_extra.index_trust_checks(r)]
        check("K-01 doctor warns about a differing, untrusted script", lv == ["WARN"], lv)
        apply_trust(r, home)
        lv = [x[0] for x in doctor_extra.index_trust_checks(r)]
        check("K-01 doctor says OK once it is trusted", lv == ["OK"], lv)
        tf.unlink()
        (r / "tools" / "build_index.py").write_bytes((TOOLS / "build_index.py").read_bytes())
        lv = [x[0] for x in doctor_extra.index_trust_checks(r)]
        check("K-01 doctor is silent for an unmodified copy of the bundled script", lv == [], lv)
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

# Claude contribution line option: .kickoff/attribution.json (tools/attribution.py) lets the trailer through
sys.path.insert(0, str(HOOKS.parent / "kit" / "tools"))
import attribution  # noqa: E402

TRAILER = 'git commit -m "x" -m "Co-Authored-By: ' + 'Claude <noreply@anthropic.com>"'
with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    (root / "CLAUDE.md").write_text("# C\n" + attribution.NO + "\n- Other rule.\n", encoding="utf-8")
    (root / "sub").mkdir()
    check("attribution default: not allowed", not attribution.allowed(root))
    check("attribution default: hook blocks", run_hook("block_claude_coauthor.py", TRAILER, cwd=root / "sub") == 2)
    attribution.apply(root, True)
    cm = (root / "CLAUDE.md").read_text(encoding="utf-8")
    check("attribution yes: allowed", attribution.allowed(root))
    check("attribution yes: CLAUDE.md Git rule rewritten, other rules kept", "end commit messages with" in cm and "- Other rule." in cm)
    check("attribution yes: hook lets it through (also from a subfolder)", run_hook("block_claude_coauthor.py", TRAILER, cwd=root / "sub") == 0)
    attribution.apply(root, False)
    check("attribution no again: hook blocks", run_hook("block_claude_coauthor.py", TRAILER, cwd=root / "sub") == 2)
    check("attribution no again: original rule restored", attribution.NO in (root / "CLAUDE.md").read_text(encoding="utf-8"))
    (root / ".kickoff" / "attribution.json").write_text("{bad", encoding="utf-8")
    check("attribution unreadable file: stays blocked", run_hook("block_claude_coauthor.py", TRAILER, cwd=root) == 2)

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
