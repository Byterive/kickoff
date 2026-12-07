#!/usr/bin/env python3
"""Conformance tests for the project card schema 1 (stdlib only). Usage: python test_card.py

Reads kit/tests/card/<case>/expected.json and checks every fixture against kit/card.schema.json (a small JSON Schema subset
check written here) plus the rules JSON Schema cannot express (see kit/CARD_SCHEMA.md): size, depth, duplicate keys, the question
id's repo part, privacy patterns, the 24-hour clock rule, the block list. It also holds a reference reader and doctor: another tool
pins the same fixtures and must give the same verdicts. Exit 1 on any failure.
"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
FIX = KIT / "tests" / "card"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from card_lib import SCHEMA, MAX_BYTES, TEXT_CAP, validate, doctor, reader, scan_folders  # noqa: E402
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {str(detail)[:300]}"))
    if not ok:
        fails.append(name)






def scan(case_dir, last_commit):
    """Read every .kickoff/card.json under case_dir; return {rel path: (result, folder)} and a ref resolver."""
    entries = [(p.relative_to(case_dir).as_posix(), p.parent.parent, p.read_bytes(), last_commit)
               for p in sorted(case_dir.rglob("card.json")) if p.parent.name == ".kickoff"]
    return scan_folders(entries)


def public(res):
    return {k: v for k, v in res.items() if not k.startswith("_")}


# ---- 1. schema file and example ----
check("card.schema.json is a draft 2020-12 schema", SCHEMA.get("$schema") == "https://json-schema.org/draft/2020-12/schema")
example = (KIT / "examples" / "card.example.json").read_bytes()
check("card.example.json passes the doctor", doctor(example) == set(), doctor(example))
check("card.example.json passes JSON Schema", not validate(json.loads(example), SCHEMA))

# ---- 2. fixtures ----
cases = sorted(p for p in FIX.iterdir() if p.is_dir())
check("fixture set has 19 cases", len(cases) == 19, len(cases))
for case in cases:
    exp = json.loads((case / "expected.json").read_text(encoding="utf-8"))
    cards, resolve = scan(case, exp.get("last_commit"))
    check(f"{case.name}: same cards as expected.json", sorted(cards) == sorted(exp["cards"]), (sorted(cards), sorted(exp["cards"])))
    for rel, want in exp["cards"].items():
        if rel not in cards:
            continue
        got = public(cards[rel][0])
        check(f"{case.name}: reader {rel}", got == want["reader"], (got, want["reader"]))
        rules = sorted(doctor((case / rel).read_bytes()))
        check(f"{case.name}: doctor {rel}", rules == want["doctor"]["rules"] and want["doctor"]["ok"] == (not rules), (rules, want["doctor"]))
    for rel, refs in exp.get("refs", {}).items():
        res = cards[rel][0]
        got = {b["ref"]: resolve(b["ref"], b["kind"]) for b in res["_kept"].get("blockers", []) if b["kind"] in ("step", "question")}
        check(f"{case.name}: references {rel}", got == refs, (got, refs))

# ---- 3. synthetic fixtures only (no real paths, e-mail addresses or ids) ----
allowed_path_case = "invalid-absolute-path"
bad_hits = []
for f in sorted(FIX.rglob("*")):
    if f.is_file() and f.suffix == ".json":
        txt = f.read_text(encoding="utf-8")
        if "padding" in txt and len(txt) > MAX_BYTES:
            continue
        rel = f.relative_to(FIX).parts[0]
        if re.search(r"[^\s@/\"]+@[^\s@/\"]+\.[A-Za-z]{2,}|/Users/|/home/|rollup", txt, re.I) or (rel != allowed_path_case and re.search(r"[A-Za-z]:\\\\", txt)):
            bad_hits.append(str(f.relative_to(FIX)))
check("fixtures hold no e-mail, home path, drive letter or the word rollup", not bad_hits, bad_hits)

# ---- 4. rules JSON Schema cannot express, with inline cards ----
def card(**kw):
    d = {"kind": "kickoff-card", "schema": 1, "generated_at": "2026-12-02T09:30:00Z", "generator": {"name": "kickoff", "version": "1.5.0"}, "repo": "project-a", "state": "DONE"}
    d.update(kw)
    return d


def raw(d):
    return json.dumps(d).encode("utf-8")


NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)
PAD = MAX_BYTES - len(raw(card(extra="")))  # spaces that bring the card to exactly 64 KiB
inline = {
    "duplicate key": (b'{"kind": "kickoff-card", "kind": "kickoff-card"}', {"bad-json"}),
    "BOM": (b"\xef\xbb\xbf" + raw(card()), {"bad-json"}),
    "invalid UTF-8": (b'{"kind": "\xff"}', {"bad-json"}),
    "not an object": (b"[1, 2]", {"bad-json"}),
    "depth 5": (raw(card(extra={"a": {"b": {"c": {"d": 1}}}})), {"too-deep"}),
    "depth 4 is allowed": (raw(card(extra={"a": {"b": {"c": 1}}})), set()),
    "exactly 64 KiB is allowed": (raw(card(extra=" " * PAD)), set()),
    "64 KiB plus one byte": (raw(card(extra=" " * (PAD + 1))), {"too-large"}),
    "schema is a boolean": (raw(card(schema=True)), {"schema-missing"}),
    "question repo part is another repo": (raw(card(questions=[{"id": "project-b:Q1", "state": "open", "text": "t"}])), {"repo-mismatch"}),
    "text over 300": (raw(card(next=[{"text": "x " * 151}])), {"over-cap"}),
    "phase.name over 80": (raw(card(phase={"name": "n " * 41})), {"over-cap"}),
    "blockers over 10": (raw(card(blockers=[{"kind": "external", "text": "t"}] * 11)), {"over-cap"}),
    "external blocker with ref": (raw(card(blockers=[{"kind": "external", "text": "t", "ref": "project-b:p1"}])), {"invalid"}),
    "step blocker without ref": (raw(card(blockers=[{"kind": "step", "text": "t"}])), {"invalid"}),
    "absolute path, slash": (raw(card(next=[{"text": "/etc/hosts"}])), {"path"}),
    "absolute path, tilde": (raw(card(next=[{"text": "~/notes"}])), {"path"}),
    "UNC path": (raw(card(next=[{"text": "see \\\\server\\share\\x"}])), {"path"}),
    "file URL": (raw(card(next=[{"text": "open file:///tmp/x"}])), {"path"}),
    ".. segment": (raw(card(next=[{"text": "see ../other"}])), {"path"}),
    "plain text with a colon, a dot pair and a command is fine": (raw(card(next=[{"text": "Run /kickoff:resume, then wait.. profile: ok ~5 days"}])), set()),
    "e-mail address": (raw(card(next=[{"text": "ask x@example.com"}])), {"secret"}),
    "URL with credentials": (raw(card(next=[{"text": "https://user:pw@host.example/x"}])), {"secret"}),
    "token=": (raw(card(next=[{"text": "token=abc"}])), {"secret"}),
    "32 hex digits": (raw(card(next=[{"text": "a" * 32}])), {"secret"}),
    "control character": (raw(card(next=[{"text": "a\u0001b"}])), {"control-char"}),
    "tab and newline are fine": (raw(card(next=[{"text": "a\tb\nc"}])), set()),
    "generated_at 25 h in the future": (raw(card(generated_at="2026-12-03T13:00:00Z")), {"future"}),
    "generated_at 23 h in the future": (raw(card(generated_at="2026-12-03T11:00:00Z")), set()),
    "repo with a trailing newline": (raw(card(repo="project-a\n")), {"invalid"}),
    "step ref with a trailing newline": (raw(card(blockers=[{"kind": "step", "text": "t", "ref": "project-b:p1\n"}])), {"invalid"}),
    "impossible date": (raw(card(generated_at="2026-02-30T09:30:00Z")), {"invalid"}),
}
for name, (data, want) in inline.items():
    got = doctor(data, now=NOW)
    check(f"inline: {name}", got == want, got)
check("inline: block-list term", doctor(raw(card(next=[{"text": "about Client-X"}])), now=NOW, blocklist=["client-x"]) == {"blocklist"})
r = reader(raw(card(questions=[{"id": "project-b:Q1", "state": "open", "text": "t"}])))
check("inline: reader drops a foreign question", r["questions"] == 0 and r["warnings"] == ["foreign-question"], r)
r = reader(raw(card(next=[{"text": "  a \n  b  " + "x" * 400}])))
check("inline: reader collapses and cuts text without a warning", r["warnings"] == [] and len(r["_kept"]["next"][0]["text"]) == TEXT_CAP, r)

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
