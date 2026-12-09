#!/usr/bin/env python3
"""Show the project cards of the sibling projects listed in .kickoff/siblings.json. Read only, stdlib only.

Usage: python siblings.py [project_root] [--json]
Config: .kickoff/siblings.json = {"paths": ["../project-b", "../project-c"]} (folders, relative to the project or absolute; at most 50).
Only those folders are read, and only their .kickoff/card.json, their .kickoff/plan.json (to check a step reference) and the time of
their last commit (git log -1). Nothing is written anywhere. Output shows repo names from the cards, not the listed folders' paths;
card text is shown unless it matches a card rule, and the patterns do not catch every path.
Exit 0 shown, 3 no usable config. Rules for reading a card: kit/CARD_SCHEMA.md section 7 (card_lib.reader), and kit/CARD_SCHEMA_2.md for a schema 2 card (card2_lib.reader reads both)."""
import json
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import card_lib  # noqa: E402
import card2_lib  # noqa: E402

MAX_SIBLINGS = 50


def last_commit(folder):
    """UTC time of the sibling's last commit in the card's time format, or None (not a git folder, git missing, no commits)."""
    try:
        # a listed folder is not trusted: no signature check (it can run the folder's own gpg.program)
        r = subprocess.run(["git", "-c", "log.showSignature=false", "-C", str(folder), "log", "-1", "--no-show-signature", "--format=%cI"],
                           capture_output=True, text=True, timeout=20)
        if r.returncode == 0 and r.stdout.strip():
            return datetime.fromisoformat(r.stdout.strip()).astimezone(timezone.utc).strftime(card_lib.ISO)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None


SENSITIVE = {"path", "secret", "control-char", "blocklist"}


def clean(s, cap=card_lib.TEXT_CAP):
    """Text from a sibling card as one safe line: control, format (zero width, bidi, tag), line and paragraph separator characters
    become a space, whitespace collapses, cut at `cap` (with ... when cut)."""
    s = re.sub(r"\s+", " ", "".join(" " if unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") else c for c in s)).strip()
    return s if len(s) <= cap else s[:cap - 3] + "..."


def read_config(root):
    """Return (list of folder Paths, None) or (None, reason)."""
    cfg = root / ".kickoff" / "siblings.json"
    if not cfg.is_file():
        return None, ('.kickoff/siblings.json not found. Create it with the project folders to read, for example '
                      '{"paths": ["../project-b"]} (paths relative to this project, or absolute).')
    try:
        with cfg.open("rb") as f:
            raw = f.read(65537)
        if len(raw) > 65536:
            return None, ".kickoff/siblings.json is larger than 64 KiB."
        data = json.loads(raw.decode("utf-8-sig"))
    except (OSError, ValueError, RecursionError):
        return None, ".kickoff/siblings.json is not valid JSON."
    paths = data.get("paths") if isinstance(data, dict) else None
    if not isinstance(paths, list) or not paths or not all(isinstance(p, str) and p.strip() for p in paths):
        return None, '.kickoff/siblings.json must be {"paths": ["folder", ...]} with at least one folder.'
    return [(root / p).resolve() if not Path(p).is_absolute() else Path(p).resolve() for p in paths[:MAX_SIBLINGS]], None


def collect(root):
    """Return (rows, warnings) or (None, reason). rows: one dict per listed folder that has a readable card."""
    folders, why = read_config(root)
    if folders is None:
        return None, why
    entries, warnings, idx = [], [], {}
    for n, folder in enumerate(folders, 1):
        card = folder / ".kickoff" / "card.json"
        if not folder.is_dir():
            warnings.append(f"entry {n}: not a folder")
        elif not card.is_file():
            warnings.append(f"entry {n}: no .kickoff/card.json")
        else:
            try:
                with card.open("rb") as f:
                    raw = f.read(card_lib.MAX_BYTES + 1)
            except OSError:
                warnings.append(f"entry {n}: card cannot be read")
                continue
            entries.append((f"entry {n}", folder, raw, last_commit(folder)))
            idx[f"entry {n}"] = n
    cards, resolve = card_lib.scan_folders(entries, read=card2_lib.reader)
    raw_of = {e[0]: e[2] for e in entries}
    rows = []
    for label, (res, _folder) in cards.items():
        row = {"entry": idx[label], "outcome": res["outcome"], "warnings": res["warnings"], "flags": res.get("flags", [])}
        if res["outcome"] == "parsed":
            kept, d = res["_kept"], card_lib.parse(raw_of[label])[0]
            rules = card2_lib.doctor(raw_of[label]) & SENSITIVE
            hide = "path-in-text" in res["warnings"] or bool(rules)  # the card is kept, but its text is not shown here
            if rules:
                row["warnings"] = row["warnings"] + [f"breaks card rule(s) {', '.join(sorted(rules))}, text hidden"]
            row.update(repo=clean(res["_repo"], 64), state=clean(d["state"], 12), stale=res["stale"], generated_at=d["generated_at"],
                       phase=clean(res["_phase"]) if res["_phase"] and not hide else None,
                       next=[("(hidden)" if hide else clean(n["text"])) for n in kept.get("next", [])],
                       blockers=len(kept.get("blockers", [])), questions=len(kept.get("questions", [])),
                       refs={clean(b["ref"], 80): resolve(b["ref"], b["kind"]) for b in kept.get("blockers", []) if b["kind"] in ("step", "question")})
        rows.append(row)
        label_name = row.get("repo", f"entry {row['entry']}")
        for w in row["warnings"] + row["flags"]:
            warnings.append(f"{label_name}: {w}")
        if res["outcome"] == "ignored" and not row["warnings"]:
            warnings.append(f"{label_name}: not a kickoff card, ignored")
    return rows, warnings


def line(r):
    if r["outcome"] != "parsed":
        return f"entry {r['entry']}: card ignored ({', '.join(r['warnings']) or 'not a kickoff card'})"
    stale = "stale" if r["stale"] else ("fresh" if r["stale"] is False else "stale unknown")
    bad = [f"{k} {v}" for k, v in r["refs"].items() if v != "resolved"]
    if len(bad) > 3:
        bad = bad[:3] + [f"+{len(bad) - 3} more"]
    nxt = r["next"][0] if r["next"] else "-"
    return clean(f"{r['repo']} | {r['state']} | phase: {r['phase'] or '-'} | next: {nxt} | blockers {r['blockers']}"
                 f"{' (' + '; '.join(bad) + ')' if bad else ''} | questions {r['questions']} | {stale}, card {r['generated_at'][:10]}", 600)


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # a piped stdout may be cp1252; card text can be any language
    pos = [a for a in argv if not a.startswith("--")]
    root = Path(pos[0] if pos else ".").resolve()
    rows, warnings = collect(root)
    if rows is None:
        print("NO SIBLINGS: " + warnings)
        return 3
    if "--json" in argv:
        print(json.dumps({"siblings": rows, "warnings": warnings}, indent=2))
        return 0
    for r in rows:
        print(line(r))
    if not rows:
        print("No sibling cards could be read.")
    shown = warnings[:8] + ([f"+{len(warnings) - 8} more"] if len(warnings) > 8 else [])
    print(clean("Warnings: " + ("; ".join(shown) if shown else "none"), 600))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
