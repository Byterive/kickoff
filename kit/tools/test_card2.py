#!/usr/bin/env python3
"""Step 2 checks for the card schema 2 draft fixtures (stdlib only). Usage: python test_card2.py

Checks kit/tests/card2/<case>: the card parses, matches the cases listed in expected.json, and the JSON Schema part of the doctor result
(`invalid`, `over-cap`, or none) agrees with kit/card.schema2.json plus the real-date rule. The reader and the path and secret rules
are added in step 3. Exit 1 on any failure."""
import json
import re
import sys
from datetime import date
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
FIX = KIT / "tests" / "card2"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from card_lib import validate  # noqa: E402
import card2_lib  # noqa: E402

SCHEMA2 = json.loads((KIT / "card.schema2.json").read_text(encoding="utf-8"))
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {str(detail)[:300]}"))
    if not ok:
        fails.append(name)


def real_date(s):
    try:
        date.fromisoformat(s)
        return bool(re.fullmatch(r"\d{4}-\d\d-\d\d", s))
    except (ValueError, TypeError):
        return False


def schema_rules(d):
    """Doctor rules that come from the schema 2 JSON Schema and the real-date rule."""
    rules = {"over-cap" if k in ("maxItems", "maxLength") else "invalid" for k, _ in validate(d, SCHEMA2, root=SCHEMA2)}
    dates = [e.get("since") for sec in ("blockers", "questions", "owner_actions") for e in d.get(sec, []) if isinstance(e, dict) and "since" in e]
    dates += [e.get("date") for e in d.get("deadlines", []) if isinstance(e, dict)]
    if any(not real_date(x) for x in dates):
        rules.add("invalid")
    return rules


check("card.schema2.json is a draft 2020-12 schema", SCHEMA2.get("$schema") == "https://json-schema.org/draft/2020-12/schema")
cases = sorted(p for p in FIX.iterdir() if p.is_dir())
check("fixture set has 11 cases", len(cases) == 11, len(cases))
for case in cases:
    exp = json.loads((case / "expected.json").read_text(encoding="utf-8"))
    (rel, want), = exp["cards"].items()
    card = json.loads((case / rel).read_text(encoding="utf-8"))
    check(f"{case.name}: schema is 2", card.get("schema") == 2)
    got = schema_rules(card)
    wanted = set(want["doctor"]["rules"]) & {"invalid", "over-cap"}
    check(f"{case.name}: schema rules", got == wanted, (sorted(got), sorted(wanted)))
    raw = (case / rel).read_bytes()
    rules = sorted(card2_lib.doctor(raw))
    check(f"{case.name}: doctor", rules == want["doctor"]["rules"], (rules, want["doctor"]))
    res = {k: v for k, v in card2_lib.reader(raw).items() if not k.startswith("_")}
    check(f"{case.name}: reader", res == want["reader"], (res, want["reader"]))
    check(f"{case.name}: doctor ok flag matches rules", want["doctor"]["ok"] == (not want["doctor"]["rules"]))
    txt = (case / rel).read_text(encoding="utf-8")
    check(f"{case.name}: synthetic (no e-mail or drive letter)", not re.search(r"[^\s@/\"]+@[^\s@/\"]+\.[A-Za-z]{2,}|[A-Za-z]:\\\\", txt))

# ---- patterns (PATTERN_BRIEF_card-schema-2.md): flagged and not flagged ----
FLAG = {
    "P1": ["fix ~/notes today"], "P2": ["see /home/user/proj", "dir /var/log/x"],
    "P3": ["Edit src/app/main.py", "open docs/PLAN.md", "Edit src\\app\\main.py", "open ./kit/tools/x.py"],
    "P4": ["check .env file", "store id_rsa safely"],
}
OK_PATH = ["use the and/or form", "50/50 split", "read/write access", "v1.5.1/1.6.0", "TCP/IP", "CI/CD pipeline", "see section 6.1/6.2",
           "Run /kickoff:resume, then wait.. profile: ok ~5 days", "about ~5 days", "environment"]
for pid, texts in FLAG.items():
    for s in texts:
        check(f"pattern {pid} flags: {s}", card2_lib.has_path2(s))
for s in OK_PATH:
    check(f"path patterns leave alone: {s}", not card2_lib.has_path2(s), s)
SFLAG = ["password: hunter2", "pwd: abc123", "api_key: abc123", "apikey=abc1", "secret: x9k2m3", "AKIAIOSFODNN7EXAMPLE",
         "sk-ant-api03-abcdefghij", "Authorization: Bearer abcdefgh12", "eyJhbGciOiJIUzI1NiJ9.e30.abc", "-----BEGIN PRIVATE KEY-----"]
SOK = ["password: reset needed", "token: expired", "secret: rotate it", "the token rotates", "key points: three", "Bearer of news", "sk-1"]
for s in SFLAG:
    check(f"secret patterns flag: {s}", card2_lib.has_secret2(s))
for s in SOK:
    check(f"secret patterns leave alone: {s}", not card2_lib.has_secret2(s))
check("a schema 1 card still goes to the schema 1 doctor", card2_lib.doctor(json.dumps({"kind": "kickoff-card", "schema": 1, "generated_at": "2026-12-09T09:30:00Z", "generator": {"name": "kickoff", "version": "1.5.0"}, "repo": "project-a", "state": "DONE", "next": [{"text": "fix ~/notes today"}]}).encode(), now=None) == set())
check("schema 3 is schema-newer", card2_lib.doctor(b'{"kind": "kickoff-card", "schema": 3}') == {"schema-newer"})

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
