#!/usr/bin/env python3
"""Write the project card .kickoff/card.json (schema 1, kit/CARD_SCHEMA.md). Stdlib only.

Usage: python card.py [project_root] [--apply] [--blocklist FILE] [--schema 2]
Without --apply it only prints the card. Schema 1 is the default; schema 2 (opt-in, kit/CARD_SCHEMA_2.md, card2_gen.py) is chosen by --schema 2
or by a `.kickoff/card_schema` file holding 2. Exit 0 card built (written with --apply), 3 no card (no source, or no usable repo slug),
4 refused (a text breaks a privacy rule; the rule and the field are named, never the text), 5 a file could not be written.
Sources: .kickoff/plan.json when valid, else the front matter key project_status of PROJECT_STATUS.md (a state word, not UNKNOWN);
neither means no card. Next: the plan's next items, else the `next` key of NEXT.md. Blockers: the `blocked_by` key, `;` separated.
Questions: lines `Qn: text` of OPEN_QUESTIONS.md (open only), id `<repo>:Qn`. Reads nothing else; the card is git-ignored."""
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import card_lib  # noqa: E402
import plan_lib  # noqa: E402

STEP_REF = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}:[A-Za-z0-9][A-Za-z0-9._-]*$")
Q_REF = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}:([A-Z][A-Z0-9]{0,5}-)?Q[0-9]{1,6}$")
Q_LINE = re.compile(r"^\s*(?:[-*]\s*)?(Q[0-9]{1,6}):\s*(.+)$")


def slug(folder):
    s = re.sub(r"[^a-z0-9]+", "-", folder.lower()).strip("-")[:64].strip("-")
    return s


def squash(s, n=card_lib.TEXT_CAP):
    return re.sub(r"\s+", " ", s).strip()[:n].strip()


def front_matter(path):
    """Top-level `key: value` pairs of a leading --- block (empty dict when there is none)."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return {}
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    out = {}
    for line in (m.group(1).splitlines() if m else []):
        k = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", line)
        if k:
            out[k.group(1)] = k.group(2).strip().strip("\"'")
    return out


def plan_state(data):
    st = [plan_lib.status_of(n) for n, _ in plan_lib.nodes(data)]
    live = [s for s in st if s != "CUT"]
    if not live or all(s == "DONE" for s in live):
        return "DONE"
    if "BLOCKED" in live:
        return "BLOCKED"
    return "IN_PROGRESS" if "IN_PROGRESS" in live or "DONE" in live else "PLANNED"


def version():
    try:
        v = json.loads((HERE.parent.parent / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")).get("version", "")
    except (OSError, ValueError):
        v = ""
    return v if re.fullmatch(r"[0-9A-Za-z.+-]{1,20}", v or "") else "0"


def build(root, repo, now):
    """Return (card dict, None) or (None, reason)."""
    fm = front_matter(root / "PROJECT_STATUS.md")
    card = {"kind": "kickoff-card", "schema": 1, "generated_at": now.strftime(card_lib.ISO),
            "generator": {"name": "kickoff", "version": version()}, "repo": repo}
    plan_path, plan = root / ".kickoff" / "plan.json", None
    if plan_path.exists():
        try:
            plan = plan_lib.load_valid(plan_path)
        except Exception:  # an unreadable or invalid plan falls back to the front matter
            plan = None
    if plan:
        card["state"] = plan_state(plan)
        ph, _ = plan_lib.current(plan)
        if ph:
            card["phase"] = {"name": squash(ph["name"], card_lib.NAME_CAP), "id": ph["id"]}
        card["next"] = [{"text": squash(s["name"]), "ref": s["id"]} for s, _ in plan_lib.next_items(plan, 3)]
    else:
        word = None
        if fm.get("project_status", "").upper() not in ("", "UNKNOWN"):
            try:
                word = plan_lib.normalize_status(fm["project_status"])
            except plan_lib.Failure:
                pass
        if word is None:
            return None, "no source: no valid .kickoff/plan.json and no usable project_status in PROJECT_STATUS.md"
        card["state"] = word
        nxt = squash(front_matter(root / "NEXT.md").get("next", ""))
        if nxt:
            card["next"] = [{"text": nxt}]
    blockers = []
    for part in (p for p in fm.get("blocked_by", "").split(";") if p.strip()):
        t = squash(part)
        kind = "question" if Q_REF.match(t) else "step" if STEP_REF.match(t) else "external"
        blockers.append({"kind": kind, "text": t, **({"ref": t} if kind != "external" else {})})
    if blockers:
        card["blockers"] = blockers[:card_lib.CAPS["blockers"]]
    qs, seen = [], set()
    try:
        lines = (root / "OPEN_QUESTIONS.md").read_text(encoding="utf-8-sig").splitlines()
    except UnicodeDecodeError:
        lines = []
        print("NOTE: OPEN_QUESTIONS.md is not UTF-8; its questions were skipped")
    except OSError:
        lines = []
    for line in lines:
        m = Q_LINE.match(line)
        if m and m.group(1) not in seen:  # a repeated id keeps the first line
            seen.add(m.group(1))
            qs.append({"id": f"{repo}:{m.group(1)}", "state": "open", "text": squash(m.group(2))})
    if qs:
        card["questions"] = qs[:card_lib.CAPS["questions"]]
    return card, None


def offending(card):
    """Fields whose text breaks a privacy rule: [(rule, location)], never the text itself."""
    hits = []
    for key in ("next", "blockers", "questions"):
        for i, e in enumerate(card.get(key, [])):
            for f, v in e.items():
                for rule, hit in (("path", card_lib.has_path(v)), ("secret", bool(card_lib.SECRET.search(v))),
                                  ("control-char", bool(card_lib.CONTROL.search(v)))):
                    if hit:
                        hits.append((rule, f"{key}[{i}].{f}"))
    if card_lib.SECRET.search(card["repo"]):
        hits.append(("secret", "repo (the folder name has a run of 32 or more letters or digits)"))
    for rule, hit in (("path", card_lib.has_path(card.get("phase", {}).get("name", ""))),
                      ("secret", bool(card_lib.SECRET.search(card.get("phase", {}).get("name", ""))))):
        if hit:
            hits.append((rule, "phase.name"))
    return hits


def write_atomic(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".card-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(raw)
        os.replace(tmp, path)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def ensure_ignored(root):
    """Add the card path to .gitignore as bytes: the file's own line endings and encoding are kept, nothing is decoded."""
    gi, line = root / ".gitignore", b".kickoff/card.json"
    data = gi.read_bytes() if gi.exists() else b""
    if line not in (x.strip() for x in data.splitlines()):
        nl = b"\r\n" if b"\r\n" in data else b"\n"
        gi.write_bytes(data + (b"" if not data or data.endswith(b"\n") else nl) + line + nl)


def main(argv):
    apply = "--apply" in argv
    blocklist = ()
    if "--blocklist" in argv:
        blocklist = tuple(x.strip() for x in Path(argv[argv.index("--blocklist") + 1]).read_text(encoding="utf-8").splitlines() if x.strip())
    pos = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] not in ("--blocklist", "--schema"))]
    root = Path(pos[0] if pos else ".").resolve()
    want = argv[argv.index("--schema") + 1] if "--schema" in argv and argv.index("--schema") + 1 < len(argv) else None
    if want is None:
        try:
            want = (root / ".kickoff" / "card_schema").read_text(encoding="utf-8").strip() if (root / ".kickoff" / "card_schema").stat().st_size < 16 else None
        except (OSError, UnicodeDecodeError):
            want = None
    if want not in (None, "1", "2"):
        print(f"ERROR: unknown card schema {want[:20]!r} (use 1 or 2)")
        return 2
    schema2 = want == "2"
    repo = slug(root.name)
    if not repo:
        print("NO CARD: the folder name leaves no usable repo slug")
        return 3
    card, why = build(root, repo, datetime.now(timezone.utc).replace(microsecond=0))
    if card is None:
        print("NO CARD: " + why)
        return 3
    if schema2:
        import card2_gen
        import card2_lib
        card, warns = card2_gen.build2(root, card, repo)
        for w in warns:
            print(w)
        hits = [("secret", "repo (the folder name has a run of 32 or more letters or digits)")] if card2_lib.has_secret2(repo) else []
        doctor = card2_lib.doctor
    else:
        hits, doctor = offending(card), card_lib.doctor
    raw = (json.dumps(card, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    rules = doctor(raw, blocklist=blocklist)
    if hits or rules:
        print("REFUSED: the card breaks the privacy or schema rules; nothing written")
        for rule, where in hits:
            print(f"  {rule} in {where}")
        for rule in sorted(rules - {r for r, _ in hits}):
            print(f"  {rule}")
        return 4
    if not apply:
        sys.stdout.flush()
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()
        print("(preview only; --apply writes .kickoff/card.json and adds it to .gitignore)")
        return 0
    try:
        ensure_ignored(root)  # first: a card is never written to a folder where it could be committed
        write_atomic(root / ".kickoff" / "card.json", raw)
    except OSError as e:
        print(f"ERROR: could not write the card or update .gitignore ({e.strerror or type(e).__name__}); no card was written")
        return 5
    print(f"OK: wrote .kickoff/card.json (repo {repo}, state {card['state']}, next {len(card.get('next', []))}, "
          f"blockers {len(card.get('blockers', []))}, questions {len(card.get('questions', []))}"
          + (f", owner actions {len(card.get('owner_actions', []))}, deadlines {len(card.get('deadlines', []))}, schema 2" if schema2 else "") + ")")
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")  # a piped output is cp1252 on Windows
    sys.exit(main(sys.argv[1:]))
