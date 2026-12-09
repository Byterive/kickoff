#!/usr/bin/env python3
"""Undo what /kickoff created (stdlib only). Dry run unless --apply. Never uses recursive delete.

Usage: python undo.py [project_root] --snapshot   before bootstrap: save the list of existing files (.kickoff/before.json)
       python undo.py [project_root] --record     after bootstrap: save new files and their hashes (.kickoff/manifest.json)
       python undo.py [project_root] [--apply]    remove recorded files that are still unchanged; keep edited ones
Files that existed before and were only changed (CLAUDE.md, .gitignore, settings) are reported, not reverted: use git for those.
Secret files (.env, .env.*, *.pem, *.key, anything under secrets/) are never read, hashed, recorded or removed.
The git pre-commit hook is removed only when it equals the plugin's pre-commit.sample (the hook setup installs); any other or edited
hook is kept and reported. Nothing else under .git is touched.
Empty folders left behind are removed one by one with rmdir; the .kickoff folder is removed last, only if it is empty.
Path safety (R24 K-02): before it deletes or even hashes anything, undo checks every path in the manifest. A path that is absolute (any
drive or leading slash), has a `..` or empty segment, leaves the project, or passes through a symlink, junction or other reparse point
makes it REFUSE the whole run (dry run included) and change nothing, because one bad path means the manifest is damaged.
Every mode also refuses when .kickoff/before.json or .kickoff/manifest.json is itself a symlink, junction or hard link."""
import hashlib
import json
import os
import re
import stat
import sys
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")  # a piped output is cp1252 on Windows
from datetime import date
from pathlib import Path

a = sys.argv[1:]
pos = [x for x in a if not x.startswith("--")]
root = Path(pos[0]).resolve() if pos else Path.cwd()
K = root / ".kickoff"
SKIP = {".git", "node_modules", "__pycache__", ".venv"}
HOOK = ".git/hooks/pre-commit"


def sha(p):
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def is_secret(rel):
    """Decided by name alone, so a secret file is never opened (the list in kit/gitignore/common.gitignore)."""
    parts = rel.replace("\\", "/").lower().split("/")
    return "secrets" in parts[:-1] or parts[-1] == ".env" or parts[-1].startswith(".env.") or parts[-1].endswith((".pem", ".key"))


def secret_here(rel):
    """is_secret for the name given and for the file it really is (junction, symlink, Windows short name, trailing dot or space)."""
    real = os.path.realpath(root / rel)
    try:
        real = os.path.relpath(real, os.path.realpath(root))
    except ValueError:  # on another drive
        pass
    return is_secret(rel) or is_secret(real)


def files():
    out = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP]
        for f in fns:
            p = Path(dp) / f
            rel = p.relative_to(root).as_posix()
            if rel not in (".kickoff/before.json", ".kickoff/manifest.json") and not secret_here(rel):
                out[rel] = sha(p)
    return out


def load(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def is_link(p):
    """True for a symlink, a Windows junction or any other reparse point (checked without following it)."""
    try:
        st = os.lstat(p)
    except OSError:
        return False
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def hard_linked(p):
    """True for a file with a second name elsewhere: writing it would change that file too."""
    try:
        st = os.lstat(p)
    except OSError:
        return False
    return stat.S_ISREG(st.st_mode) and st.st_nlink > 1


def inside(path):
    real = os.path.normcase(os.path.realpath(path))
    base = os.path.normcase(str(root))
    return real == base or real.startswith(base.rstrip("\\/") + os.sep)


def path_problem(rel):
    """Why a manifest path must not be used, or None. Checks the text, the position inside the project and every folder on the way."""
    if not isinstance(rel, str) or not rel or re.search(r"[\x00-\x1f\x7f]", rel):
        return "not a plain text path"
    norm = rel.replace("\\", "/")
    if norm.startswith("/") or re.match(r"[A-Za-z]:", norm):
        return "absolute path"
    parts = norm.split("/")
    if any(x in ("", ".", "..") or not x.strip(". ") for x in parts):
        return "empty, '.' or '..' segment"
    if os.name == "nt" and any(":" in x for x in parts):
        return "':' in a name"
    cur = root
    for x in parts[:-1]:
        cur = cur / x
        if not os.path.lexists(cur):
            break
        if is_link(cur):
            return "passes through a symlink or junction: " + "/".join(parts[: parts.index(x) + 1])
    full = root.joinpath(*parts)
    if os.path.lexists(full) and is_link(full):
        return "is a symlink or junction"
    if not inside(full):
        return "resolves outside the project"
    return None


def manifest_problems(m):
    """Every reason the manifest cannot be trusted (empty list = safe to use)."""
    if not isinstance(m, dict) or not isinstance(m.get("created"), dict):
        return ["manifest.json is not a record with a 'created' table"]
    out = []
    for rel, h in m["created"].items():
        if not isinstance(h, str):
            out.append(f"{rel!r}: hash is not text")
        why = path_problem(rel)
        if why:
            out.append(f"{rel!r}: {why}")
        elif any(x.lower().rstrip(". ") == ".git" for x in rel.replace(chr(92), "/").split("/")):
            out.append(f"{rel!r}: inside .git")
        elif any(x.lower() == ".git" for x in Path(os.path.relpath(os.path.realpath(root / rel), os.path.realpath(root))).parts):
            out.append(f"{rel!r}: inside .git")  # another name for it, such as the Windows short name GIT~1
    changed = m.get("changed", [])
    if not isinstance(changed, list):
        out.append("'changed' is not a list")
    else:
        out += [f"{rel!r} in 'changed': not a plain text path" for rel in changed if not isinstance(rel, str) or re.search(r"[\x00-\x1f\x7f]", rel)]
    return out


def undo_hook(apply):
    """Remove the pre-commit hook only if it is the one setup installs; report it otherwise."""
    hook = root / HOOK
    if not os.path.lexists(hook):
        return
    sample = Path(__file__).resolve().parent / "pre-commit.sample"  # the plugin's copy, never the project's tools/
    if path_problem(HOOK) or not hook.is_file() or not sample.is_file() or sha(hook) != sha(sample):
        print(f"kept (not the hook setup installs, or edited): {HOOK}  -> if it runs tools/ scripts that are gone, commits fail")
        return
    if apply:
        hook.unlink()
    print(("removed " if apply else "would remove ") + HOOK)


if K.exists() and is_link(K):
    sys.exit(".kickoff is a symlink or junction: refused, nothing changed")
for name in ("before.json", "manifest.json"):  # checked before any read or write: a link would redirect it, even a dangling one
    if is_link(K / name) or hard_linked(K / name):
        sys.exit(f"refused: .kickoff/{name} is a link (symlink, junction or hard link); nothing was read or changed. Remove the link and run again.")
if "--snapshot" in a:
    K.mkdir(exist_ok=True)
    (K / "before.json").write_text(json.dumps(files(), indent=1) + "\n", encoding="utf-8")
    print(f"snapshot saved: {len(files())} existing file(s)")
elif "--record" in a:
    before = load(K / "before.json")
    if before is None:
        sys.exit("no .kickoff/before.json: run --snapshot before bootstrap (nothing recorded)")
    now = files()
    created = {p: h for p, h in now.items() if p not in before}
    changed = sorted(p for p, h in now.items() if p in before and before[p] != h)
    (K / "manifest.json").write_text(json.dumps({"date": date.today().isoformat(), "created": created, "changed": changed}, indent=1) + "\n", encoding="utf-8")
    print(f"recorded {len(created)} created file(s); {len(changed)} existing file(s) were changed (restore those with git)")
else:
    m = load(K / "manifest.json")
    if m is None:
        sys.exit("no .kickoff/manifest.json: nothing recorded to undo")
    problems = manifest_problems(m)
    if problems:
        for x in problems:
            print("refused: " + x)
        sys.exit(f"manifest.json is damaged or unsafe ({len(problems)} problem(s)): nothing was hashed, removed or changed. Fix or delete .kickoff/manifest.json by hand.")
    apply = "--apply" in a
    removed, kept = [], []
    for rel, h in sorted(m["created"].items()):
        p = root / rel
        if not p.exists():
            continue
        if secret_here(rel):  # a manifest written by an older kickoff can list one
            print(f"kept (secret file, not read): {rel}")
            continue
        if sha(p) == h:
            removed.append(rel)
            if apply:
                if path_problem(rel):  # checked again right before the delete
                    sys.exit(f"refused: {rel!r} changed while undo was running; stopped")
                p.unlink()
        else:
            kept.append(rel)
    for rel in removed:
        print(("removed " if apply else "would remove ") + rel)
    for rel in kept:
        print(f"kept (edited since): {rel}")
    for rel in m.get("changed", []):
        print(f"not reverted (existed before, was changed): {rel}  -> git diff / git checkout")
    undo_hook(apply)
    if apply:
        for d in sorted({str(Path(r).parent) for r in removed}, key=len, reverse=True):
            q = root / d
            while q != root and q.exists() and not is_link(q) and not any(q.iterdir()):
                q.rmdir()
                q = q.parent
        for f in ("before.json", "manifest.json"):
            if not kept and (K / f).exists():
                (K / f).unlink()
        if K.exists() and not any(K.iterdir()):
            K.rmdir()
    else:
        print(f"\ndry run: {len(removed)} file(s) would be removed, {len(kept)} kept. Re-run with --apply.")
