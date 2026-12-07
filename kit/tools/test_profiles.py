#!/usr/bin/env python3
"""Tests for profile discovery (profile_lib.discover, profiles.py, the saved section of list_profiles.py). Stdlib only, temp folders and a fake home
only: the real ~/.claude is never read. Usage: python test_profiles.py. Exit 1 on any failure."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profile_lib  # noqa: E402

KIT = HERE.parent
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {str(detail)[:400]}"))
    if not ok:
        fails.append(name)


def md(summary, extra=""):
    return f"---\ntitle: T\nsummary: {summary}\nkeywords: [x]\n---\n\n# Profile\n{extra}\n"


def snapshot(base):
    return sorted((str(p.relative_to(base)), p.stat().st_mtime_ns, p.stat().st_size) for p in Path(base).rglob("*") if p.is_file())


def row(rows, source, name):
    return next((r for r in rows if r["source"] == source and r["name"] == name), None)


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    home, root, kit = tmp / "home", tmp / "proj", tmp / "kit"
    prof = home / ".claude" / "kickoff" / "profiles"
    (kit / "profiles").mkdir(parents=True)
    for n, text in (("unity", md("Built-in unity")), ("custom", md("How custom works")), ("backend", "# no front matter\n"), ("INDEX", md("index file"))):
        (kit / "profiles" / f"{n}.md").write_text(text, encoding="utf-8")
    for n, text in (("alpha", md('"Quoted summary"')), ("unity", md("Saved unity")), ("zeta", md("Zeta saved"))):
        (prof / n).mkdir(parents=True)
        (prof / n / "profile.md").write_text(text, encoding="utf-8")
        (prof / n / "preset.json").write_text("{}", encoding="utf-8")
    (prof / "beta").mkdir()                                  # empty folder
    (prof / "gamma").mkdir()                                 # no profile.md
    (prof / "gamma" / "preset.json").write_text("{}", encoding="utf-8")
    (prof / "delta").mkdir()                                 # profile.md is empty
    (prof / "delta" / "profile.md").write_text("   \n", encoding="utf-8")
    (prof / "eps").mkdir()                                   # not UTF-8
    (prof / "eps" / "profile.md").write_bytes(b"\xff\xfe\x00bad")
    (prof / "stray.txt").write_text("a file, not a profile", encoding="utf-8")
    (prof / "uni").mkdir()                                   # summary outside cp1252
    (prof / "uni" / "profile.md").write_text(md("Arrow \u2192 and caf\u00e9"), encoding="utf-8")
    (prof / "\u65e5\u672c\u8a9e").mkdir()                       # folder name outside cp1252
    (prof / "\u65e5\u672c\u8a9e" / "profile.md").write_text(md("CJK name"), encoding="utf-8")
    (prof / "bom").mkdir()                                   # UTF-8 BOM, as Windows PowerShell writes it
    (prof / "bom" / "profile.md").write_bytes(b"\xef\xbb\xbf" + md("Has a BOM").encode("utf-8").replace(b"\n", b"\r\n"))
    (prof / "ctl").mkdir()                                   # escape, zero width and bidi characters in the summary
    (prof / "ctl" / "profile.md").write_text(md("red \x1b[31mtext\x1b]0;title\x07 a\u200bb\u202ec"), encoding="utf-8")
    (prof / "long").mkdir()
    (prof / "long" / "profile.md").write_text(md("word " * 600), encoding="utf-8")
    (prof / "dirprof").mkdir()                               # profile.md is a folder
    (prof / "dirprof" / "profile.md").mkdir()
    (kit / "profiles" / "utility.md").write_text(md("Built-in utility"), encoding="utf-8")      # empty user file beats a readable built-in in find()
    (prof / "utility").mkdir()
    (prof / "utility" / "profile.md").write_text("", encoding="utf-8")
    (kit / "profiles" / "mobile.md").write_text(md("Built-in mobile"), encoding="utf-8")       # empty project file beats a readable user file
    (prof / "mobile").mkdir()
    (prof / "mobile" / "profile.md").write_text(md("Saved mobile"), encoding="utf-8")
    (kit / "profiles" / "frontend.md").write_text(md("Built-in frontend"), encoding="utf-8")
    (prof / "Frontend").mkdir()
    (prof / "Frontend" / "profile.md").write_text(md("Saved Frontend (capital F)"), encoding="utf-8")
    (prof / "go-backend").mkdir()                                                               # an old name (ALIASES)
    (prof / "go-backend" / "profile.md").write_text(md("Old name saved"), encoding="utf-8")
    (root / ".kickoff" / "profiles").mkdir(parents=True)
    (root / ".kickoff" / "profiles" / "unity.md").write_text(md("Project unity"), encoding="utf-8")
    (root / ".kickoff" / "profiles" / "only-here.md").write_text(md("Project only"), encoding="utf-8")
    (root / ".kickoff" / "profiles" / "mobile.md").write_text("", encoding="utf-8")
    (root / ".kickoff" / "profiles" / "projdir.md").mkdir()
    (root / ".kickoff" / "profile.md").write_text(md("This project's own profile"), encoding="utf-8")

    before = snapshot(tmp)
    rows = profile_lib.discover(root, [kit], home)
    check("read only: discover changes nothing", snapshot(tmp) == before)
    check("rows are ordered project, user, built-in", [r["source"] for r in rows] == sorted((r["source"] for r in rows), key=profile_lib.SOURCES.index))
    check("INDEX.md is not a profile and a stray file in the saved folder is ignored", row(rows, "built-in", "INDEX") is None and row(rows, "user", "stray") is None and row(rows, "user", "stray.txt") is None)
    own = row(rows, "project", "(this project)") or {}
    check("the project's own profile has its own row, a summary and a note that it answers every name",
          own.get("summary") == "This project's own profile" and "any profile name" in own.get("note", "") and own.get("wins") is True, own)
    check("the project's own profile is not shown as a profile called custom", row(rows, "project", "custom") is None)
    check("a quoted summary loses its quotes; a profile with no front matter has an empty summary",
          row(rows, "user", "alpha")["summary"] == "Quoted summary" and row(rows, "built-in", "backend")["summary"] == "" and row(rows, "built-in", "backend")["status"] == "ok")

    # three-way lookup order and duplicates
    u3 = [row(rows, s, "unity") for s in profile_lib.SOURCES]
    check("the same name in three places is listed three times", all(u3), u3)
    check("project beats user beats built-in: only the project one wins", [r["wins"] for r in u3] == [True, False, False], u3)
    check("notes say which one shadows which", u3[0]["note"] == "shadows user, built-in" and u3[1]["note"] == "shadowed by project" and u3[2]["note"] == "shadowed by project", [r["note"] for r in u3])
    check("a name in one place wins with no note", row(rows, "user", "zeta")["wins"] and row(rows, "user", "zeta")["note"] == "")
    saved_only = [r for r in rows if r["name"] == "alpha"]
    check("a saved name that is not built-in wins alone", len(saved_only) == 1 and saved_only[0]["wins"])

    # unreadable ones
    for name, reason in (("beta", "empty folder"), ("gamma", "no profile.md")):
        r = row(rows, "user", name)
        check(f"{name}: listed as unreadable ('{reason}'), no file for find() to pick, never wins, no note", r and r["status"] == "unreadable" and r["reason"] == reason and not r["wins"] and r["note"] == "", r)
    for name, reason in (("delta", "empty file"), ("eps", "not UTF-8 text"), ("dirprof", "not a file")):
        r = row(rows, "user", name)
        check(f"{name}: unreadable ('{reason}') but it is the file find() uses, so it wins and says to fix or remove it", r and r["status"] == "unreadable" and r["reason"] == reason and r["wins"] and "unreadable: fix or remove it" in r["note"], r)
    # wins follows find(): the first place that holds a file, readable or not
    u, b = row(rows, "user", "utility"), row(rows, "built-in", "utility")
    check("empty user file beats a readable built-in, as find() does", u["wins"] and not b["wins"] and "unreadable" in u["note"] and b["note"] == "shadowed by user", (u, b))
    pm, um, bm = row(rows, "project", "mobile"), row(rows, "user", "mobile"), row(rows, "built-in", "mobile")
    check("empty project file beats a readable user file and a built-in", pm["wins"] and not um["wins"] and not bm["wins"] and "unreadable" in pm["note"] and um["note"] == "shadowed by project", (pm, um, bm))
    pd = row(rows, "project", "projdir")
    check("a folder named projdir.md in .kickoff/profiles is listed (find() returns it) as unreadable, not a file", pd and pd["reason"] == "not a file" and pd["wins"], pd)
    al = row(rows, "user", "go-backend")
    check("a saved profile with an old name is listed, never wins, and says why", al and not al["wins"] and "old name" in al["note"] and "backend-go" in al["note"], al)
    if os.name == "nt":
        fu, fb = row(rows, "user", "Frontend"), row(rows, "built-in", "frontend")
        check("names that differ only by case are one name on Windows: the user one shadows the built-in", fu["wins"] and not fb["wins"] and fb["note"] == "shadowed by user", (fu, fb))
    with tempfile.TemporaryDirectory() as t2:
        (Path(t2) / ".kickoff").mkdir()
        (Path(t2) / ".kickoff" / "profile.md").write_text("", encoding="utf-8")
        o = row(profile_lib.discover(Path(t2), [kit], home), "project", "(this project)")
        check("an empty .kickoff/profile.md wins (find(top=True) returns it) and the note says it is unreadable", o["wins"] and o["status"] == "unreadable" and "unreadable: fix or remove it" in o["note"], o)

    # text handling
    check("a UTF-8 BOM (with CRLF) does not hide the summary", row(rows, "user", "bom")["summary"] == "Has a BOM" and row(rows, "user", "bom")["status"] == "ok", row(rows, "user", "bom"))
    ctl = row(rows, "user", "ctl")["summary"]
    check("escape, zero width and bidi characters are removed from a summary", ctl == "red [31mtext]0;title a b c".replace("[31m", "[31m") or ("\x1b" not in ctl and "\u200b" not in ctl and "\u202e" not in ctl and "\x07" not in ctl), repr(ctl))
    check("a 3000 character summary is cut at 300 characters", len(row(rows, "user", "long")["summary"]) == 300 and row(rows, "user", "long")["summary"].endswith("..."))
    # find() agrees with who wins (the lookup that /kickoff really uses)
    old = {k: os.environ.get(k) for k in ("HOME", "USERPROFILE")}
    os.environ["HOME"] = os.environ["USERPROFILE"] = str(home)
    try:
        for name in ("unity", "zeta", "alpha", "utility", "mobile", "projdir"):
            win = next(r for r in rows if r["name"] == name and r["wins"])
            found = profile_lib.find(name, root, [kit], top=False)
            where = "project" if found and ".kickoff" in found.parts and "proj" in found.parts else ("user" if found and "home" in found.parts else "built-in")
            check(f"find('{name}') uses the same place discover says wins ({win['source']})", found is not None and where == win["source"], (found, win["source"]))
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    # missing places
    check("no kit folder, no saved folder, no project folder: empty list, no crash", profile_lib.discover(tmp / "nope", [tmp / "nokit"], tmp / "nohome") == [])

    # the command line
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    r = subprocess.run([sys.executable, str(HERE / "profiles.py"), "list", "--root", str(root), "--kit", str(kit), "--home", str(home)], capture_output=True, text=True, encoding="utf-8", env=env)
    check("profiles.py list prints a header and one row per profile", r.returncode == 0 and r.stdout.splitlines()[0].startswith(f"{sum(x['source'] == 'project' for x in rows)} project, {sum(x['source'] == 'user' for x in rows)} saved (user), {sum(x['source'] == 'built-in' for x in rows)} built-in") and len(r.stdout.splitlines()) == 1 + len(rows), r.stdout[:300])
    check("rows show source, name, summary, reason and note", "user     alpha: Quoted summary" in r.stdout and "[empty folder]" in r.stdout and "(shadowed by project)" in r.stdout, r.stdout)
    check("no folder path and no temp folder name in the output", str(tmp) not in r.stdout and "\\Users\\" not in r.stdout, r.stdout)
    rb = subprocess.run([sys.executable, str(HERE / "profiles.py"), "list", "--root", str(root), "--kit", str(kit), "--home", str(home)], capture_output=True, env=env)
    check("non-cp1252 summaries and folder names print on a piped stdout (UTF-8), exit 0, no traceback",
          rb.returncode == 0 and "\u2192".encode("utf-8") in rb.stdout and "\u65e5\u672c\u8a9e".encode("utf-8") in rb.stdout and b"Traceback" not in rb.stderr, rb.stderr[-300:])
    rj = subprocess.run([sys.executable, str(HERE / "profiles.py"), "list", "--json", "--root", str(root), "--kit", str(kit), "--home", str(home)], capture_output=True, env=env)
    check("--json with non-cp1252 text exits 0 and parses", rj.returncode == 0 and json.loads(rj.stdout.decode("utf-8")), rj.stderr[-300:])
    check("every list line is one line: no line holds a control character", all(("\x1b" not in ln and "\x07" not in ln) for ln in rb.stdout.decode("utf-8").splitlines()))
    r = subprocess.run([sys.executable, str(HERE / "profiles.py"), "list", "--json", "--root", str(root), "--kit", str(kit), "--home", str(home)], capture_output=True, text=True, encoding="utf-8")
    try:
        data = json.loads(r.stdout)
    except ValueError:
        data = None
    check("--json is valid JSON with every row and no paths", data and len(data["profiles"]) == len(rows) and str(tmp) not in r.stdout, r.stdout[:200])
    check("profiles.py with no or a wrong command prints usage, exit 2", subprocess.run([sys.executable, str(HERE / "profiles.py")], capture_output=True).returncode == 2)

    # the family view gets a saved section
    r = subprocess.run([sys.executable, str(HERE / "list_profiles.py"), "--kit", str(KIT), "--root", str(root), "--home", str(home)], capture_output=True, text=True, encoding="utf-8")
    check("list_profiles.py keeps its family view and adds the saved profiles", r.returncode == 0 and "Saved profiles" in r.stdout and "user alpha: Quoted summary" in r.stdout and "backend:" in r.stdout, r.stdout[-400:])
    r = subprocess.run([sys.executable, str(HERE / "list_profiles.py"), "--kit", str(KIT), "--root", str(root), "--home", str(home), "--json"], capture_output=True, text=True, encoding="utf-8")
    d = json.loads(r.stdout)
    check("list_profiles.py --json keeps profiles and aliases and adds saved", "profiles" in d and "aliases" in d and any(x["name"] == "alpha" for x in d["saved"]), list(d))

# acceptance: four saved profiles plus the real kit
with tempfile.TemporaryDirectory() as tmp:
    home = Path(tmp) / "h"
    for n in ("claude-plugin", "helper-repo", "research", "data-pipeline"):
        (home / ".claude" / "kickoff" / "profiles" / n).mkdir(parents=True)
        (home / ".claude" / "kickoff" / "profiles" / n / "profile.md").write_text(md(f"Saved {n}"), encoding="utf-8")
    rows = profile_lib.discover(Path(tmp) / "none", [KIT], home)
    builtin = len([p for p in (KIT / "profiles").glob("*.md") if p.stem != "INDEX"])
    check("four saved profiles and the real kit: 4 user rows and every built-in row, each with a summary",
          sum(r["source"] == "user" for r in rows) == 4 and sum(r["source"] == "built-in" for r in rows) == builtin
          and all(r["summary"] for r in rows), (builtin, len(rows)))
    cp = [r for r in rows if r["name"] == "claude-plugin"]
    check("a saved name that is also built-in is shown twice and flagged", len(cp) == 2 and cp[0]["note"] == "shadows built-in" and cp[1]["note"] == "shadowed by user", cp)

# the skills and the command tell Claude to use the list
for rel in ("skills/project-bootstrap/SKILL.md", "skills/project-audit/SKILL.md"):
    txt = (KIT.parent / rel).read_text(encoding="utf-8")
    check(f"{rel} shows a plain numbered list of saved profiles first when PROFILE is empty",
          "profiles.py list" in txt and "numbered list" in txt and "saved user profiles first" in txt and "custom (new)" in txt and "not AskUserQuestion" in txt)
check("commands/kickoff.md points to the list", "profiles.py" in (KIT.parent / "commands" / "kickoff.md").read_text(encoding="utf-8"))
audit = (KIT.parent / "skills" / "project-audit" / "SKILL.md").read_text(encoding="utf-8")
check("project-audit names all four lookup places in order, including .kickoff/profiles/<PROFILE>.md",
      audit.index(".kickoff/profile.md") < audit.index(".kickoff/profiles/<PROFILE>.md") < audit.index("~/.claude/kickoff/profiles/<PROFILE>/profile.md") < audit.index("kit/profiles/<PROFILE>.md"))
boot = (KIT.parent / "skills" / "project-bootstrap" / "SKILL.md").read_text(encoding="utf-8")
check("project-bootstrap defines KIT before it uses it in the list command", boot.index("KIT = ") < boot.index("KIT/tools/profiles.py"))

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
