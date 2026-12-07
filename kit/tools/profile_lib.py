"""Profile families for kickoff (stdlib only): a secondary profile says `extends: <main>` in its frontmatter.

Lookup per name (first hit wins): <root>/.kickoff/profile.md (top level only), <root>/.kickoff/profiles/<name>.md,
~/.claude/kickoff/profiles/<name>/profile.md, then <kit>/profiles/<name>.md for each kit folder given.
Old names stay valid through ALIASES. Sections: a secondary's section replaces the main's, except MERGED
sections, which are joined main first. Used by plan.py, proj_toggle.py, check_budgets.py, upgrade.py, vscode_ext.py.
"""
import hashlib
import os
import re
import unicodedata
from pathlib import Path

ALIASES = {"go-backend": "backend-go"}
MERGED = ("never do", "known pitfalls", "vs code", "companion plugins")
MAX_DEPTH = 3
CRLF, LF, SEP = bytes([13, 10]), bytes([10]), bytes([0])
EXTENDS = re.compile(r"\A---[ \t]*\r?\n(.*?)\r?\n---", re.S)


def canonical(name):
    return ALIASES.get(name, name)


def find(name, root, kits, top=True):
    """Path of the profile file for one name, or None."""
    name = canonical(name)
    root = Path(root)
    cands = [root / ".kickoff" / "profile.md"] if top else []
    cands += [root / ".kickoff" / "profiles" / f"{name}.md",
              Path.home() / ".claude" / "kickoff" / "profiles" / name / "profile.md"]
    cands += [Path(k) / "profiles" / f"{name}.md" for k in kits]
    for c in cands:
        if c.exists():
            return c
    return None


def parent_of(path):
    m = EXTENDS.match(Path(path).read_text(encoding="utf-8"))
    if m:
        e = re.search(r"^extends[ \t]*:[ \t]*(\S+)", m.group(1), re.M)
        if e:
            return canonical(e.group(1).strip("\"'"))
    return None


def lineage(name, root, kits):
    """[(name, path)] from the main profile down to the named one. A missing parent is skipped."""
    out, seen, cur, top = [], set(), canonical(name), True
    while cur and cur not in seen and len(out) < MAX_DEPTH:
        seen.add(cur)
        p = find(cur, root, kits, top)
        if not p:
            break
        out.insert(0, (cur, p))
        cur, top = parent_of(p), False
    return out


def section(paths, heading):
    """Text of '## heading' for a lineage's paths (main first): merged for MERGED headings, else the most specific one."""
    pat = re.compile(rf"^##[ \t]+{re.escape(heading)}\b[^\n]*\n(.*?)(?=^##[ \t]|\Z)", re.S | re.M | re.I)
    found = [m.group(1).strip("\n") for p in paths
             for m in [pat.search(Path(p).read_text(encoding="utf-8"))] if m and m.group(1).strip()]
    if not found:
        return ""
    return "\n".join(found) if heading.lower() in MERGED else found[-1]


def bullets(text):
    return [l.strip()[2:].strip() for l in text.splitlines() if l.strip().startswith(("- ", "* "))]


def subsection(text, name):
    """Bodies of every '### name' block in text (a merged section repeats its blocks), joined."""
    pat = re.compile(rf"^###[ \t]+{re.escape(name)}\b[^\n]*\n(.*?)(?=^###[ \t]|\Z)", re.S | re.M | re.I)
    return "\n".join(m.group(1) for m in pat.finditer(text))


def fingerprint(name, root, kits):
    """Hash of the profile files of a lineage (line endings ignored); empty when the profile is not found."""
    parts = [Path(p).read_bytes().replace(CRLF, LF) for _, p in lineage(name, root, kits)]
    return hashlib.sha256(SEP.join(parts)).hexdigest() if parts else ""


SUMMARY = re.compile(r"^summary[ \t]*:[ \t]*(.*?)[ \t]*$", re.M)
SOURCES = ("project", "user", "built-in")  # the lookup order of find(): the first one wins


def _clean(text, cap):
    """One safe line for the list: control and format characters (escape, zero width, bidi) become a space, whitespace collapses, cut at cap."""
    t = re.sub(r"\s+", " ", "".join(" " if unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") else c for c in text)).strip()
    return t if len(t) <= cap else t[:cap - 3] + "..."


def _read_summary(path):
    """(summary or "", None) for a readable profile file, or (None, reason) when it is empty or cannot be read. Read only. A UTF-8 BOM is allowed."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return None, "not UTF-8 text"
    except OSError:
        return None, "cannot be read"
    if not text.strip():
        return None, "empty file"
    m = EXTENDS.match(text)
    sm = SUMMARY.search(m.group(1)) if m else None
    return (_clean(sm.group(1).strip().strip("\"'"), 300) if sm else ""), None


def discover(root, kits, home=None):
    """Every profile the three places hold, read only: [{source, name, summary, status, reason, wins, note}], project first, then user, then built-in.
    project = <root>/.kickoff/profiles/<name>.md, plus <root>/.kickoff/profile.md as the row "(this project)"; user = <home>/.claude/kickoff/profiles/<name>/profile.md;
    built-in = <kit>/profiles/<name>.md. status is ok or unreadable (reason: empty folder, no profile.md, not a file, empty file, not UTF-8 text,
    cannot be read). The same name in two places is listed twice. `wins` is True for the row that find(name, top=False) returns: the first place
    that holds a file of that name (project, user, built-in), readable or not, because find() only tests that the file exists. `note` says
    "shadows <source>" or "shadowed by <source>", and "unreadable: fix or remove it" on a winner that is unreadable. An old name from ALIASES
    is never used (find() maps it to the new name); on Windows names differ by case only are one name. The project's own .kickoff/profile.md
    answers every name when find() is called with top=True and has its own row. Never writes, never raises, never holds a path."""
    root = Path(root)
    home = Path(home) if home is not None else Path.home()
    rows = []

    def add(source, name, path, reason=None):
        exists = False
        if reason:
            summary = None
        elif path is None or not Path(path).exists():
            summary, reason = None, "no profile.md"
        elif not Path(path).is_file():
            summary, reason, exists = None, "not a file", True
        else:
            summary, reason = _read_summary(path)
            exists = True
        rows.append({"source": source, "name": _clean(name, 80), "summary": summary or "", "status": "unreadable" if reason else "ok",
                     "reason": reason or "", "wins": False, "note": "", "_exists": exists})

    def listing(folder):
        try:
            return sorted(folder.iterdir(), key=lambda x: x.name.lower())
        except OSError:
            return []

    own = root / ".kickoff" / "profile.md"
    if own.exists():
        add("project", "(this project)", own)
    for f in listing(root / ".kickoff" / "profiles"):
        if f.suffix == ".md":
            add("project", f.stem, f)
    for d in listing(home / ".claude" / "kickoff" / "profiles"):
        try:
            if not d.is_dir():
                continue
            empty = not any(d.iterdir())
        except OSError:
            add("user", d.name, None, reason="cannot be read")
            continue
        add("user", d.name, d / "profile.md", reason="empty folder" if empty else None)
    for k in kits:
        for f in listing(Path(k) / "profiles"):
            if f.suffix == ".md" and f.stem != "INDEX":
                add("built-in", f.stem, f)
    fix = (lambda n: n.casefold()) if os.name == "nt" else (lambda n: n)
    by_name = {}
    for r in rows:
        if r["name"] == "(this project)":
            r["wins"] = r["_exists"]
            r["note"] = "the project's own profile: used for any profile name here" + ("" if r["status"] == "ok" else "; it is unreadable: fix or remove it")
        elif r["name"] in ALIASES:
            r["note"] = f"old name: kickoff uses {ALIASES[r['name']]} instead, so this one is never used"
        else:
            by_name.setdefault(fix(r["name"]), []).append(r)
    for same in by_name.values():
        same.sort(key=lambda r: profile_order(r["source"]))
        here = [r for r in same if r["_exists"]]
        if not here:
            continue
        pick = here[0]
        pick["wins"] = True
        if len(here) > 1:
            pick["note"] = "shadows " + ", ".join(r["source"] for r in here[1:])
            for r in here[1:]:
                r["note"] = "shadowed by " + pick["source"]
        if pick["status"] == "unreadable":
            pick["note"] = (pick["note"] + "; " if pick["note"] else "") + "unreadable: fix or remove it"
    for r in rows:
        r.pop("_exists")
    return sorted(rows, key=lambda r: (profile_order(r["source"]), r["name"] != "(this project)", r["name"].lower()))


def profile_order(source):
    return SOURCES.index(source)
