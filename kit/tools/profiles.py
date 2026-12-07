#!/usr/bin/env python3
"""List every profile kickoff can use, from the project, the user's saved profiles and the plugin (stdlib only, read only).

Usage: python profiles.py list [--json] [--root DIR] [--kit DIR] [--home DIR]
Rows: source (project, user, built-in), name, the summary line of the profile, and a note when the same name is in two places
(project beats user beats built-in) or the profile is unreadable (with the reason). --home is for tests. Writes nothing and
never prints a folder path. Lookup and families: profile_lib.py; the family view of the built-ins: list_profiles.py."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import profile_lib  # noqa: E402


def opt(name, default):
    return Path(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv and sys.argv.index(name) + 1 < len(sys.argv) else default


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # a piped stdout may be cp1252; names and summaries can be any language
    if len(sys.argv) < 2 or sys.argv[1] != "list":
        print("usage: profiles.py list [--json] [--root DIR] [--kit DIR] [--home DIR]")
        return 2
    rows = profile_lib.discover(opt("--root", Path.cwd()), [opt("--kit", HERE.parent)], opt("--home", None))
    if "--json" in sys.argv:
        print(json.dumps({"profiles": rows}, indent=2, ensure_ascii=False))
        return 0
    n = {s: sum(1 for r in rows if r["source"] == s) for s in profile_lib.SOURCES}
    print(f"{n['project']} project, {n['user']} saved (user), {n['built-in']} built-in. Same name in two places: project beats user beats built-in.")
    for r in rows:
        tail = (f"  [{r['reason']}]" if r["status"] == "unreadable" else "") + (f"  ({r['note']})" if r["note"] else "")
        print(f"{r['source']:8} {r['name']}: {r['summary'] or ('UNREADABLE' if r['status'] == 'unreadable' else 'no summary')}{tail}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
