#!/usr/bin/env python3
"""Tests for the card schema 2 generator (card.py --schema 2, card2_gen.py), temp folders only. Usage: python test_card2_gen.py. Exit 1 on any failure."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import card2_lib  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {str(detail)[:300]}"))
    if not ok:
        fails.append(name)


def run(root, *args):
    r = subprocess.run([sys.executable, str(HERE / "card.py"), str(root), *args], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def git(root, *a, day=None):
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    if day:
        env.update(GIT_AUTHOR_DATE=day + "T10:00:00", GIT_COMMITTER_DATE=day + "T10:00:00")
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "-C", str(root), *a],
                   check=True, capture_output=True, env=env)


NEXT = "---\ntitle: N\nnext: Wire it\n---\n# N\n\n**Waiting on you:**\n- decide: Pick the name (since 2026-12-05)\n- test: Try the export\n- approve: Edit src/app/main.py\n\nOther text\n"
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp) / "Demo Two"
    (d / ".kickoff").mkdir(parents=True)
    (d / "PROJECT_STATUS.md").write_text("---\ntitle: S\nproject_status: IN_PROGRESS\nblocked_by: Waiting on vendor-x\ndeadline: 2026-12-31\ntarget_date: 2026-13-40\n---\n# S\n", encoding="utf-8")
    (d / "OPEN_QUESTIONS.md").write_text("---\ntitle: Q\n---\n# Q\n\nQ1: Keep the old export?\nQ2: Open docs/PLAN.md first?\n", encoding="utf-8")
    (d / "NEXT.md").write_text(NEXT, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(d)], check=True, capture_output=True)
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "first", day="2026-11-28")

    code, out = run(d, "--apply")
    c = json.loads((d / ".kickoff" / "card.json").read_text(encoding="utf-8")) if code == 0 else {}
    check("default is schema 1 and has no schema 2 keys", code == 0 and c.get("schema") == 1 and "owner_actions" not in c and "deadlines" not in c, (code, out))

    code, out = run(d, "--schema", "2", "--apply")
    c = json.loads((d / ".kickoff" / "card.json").read_text(encoding="utf-8")) if code == 0 else {}
    check("--schema 2 writes a schema 2 card", code == 0 and c.get("schema") == 2, (code, out))
    check("owner actions come from NEXT.md; the flagged one is left out", [e["kind"] for e in c.get("owner_actions", [])] == ["decide", "test"], c.get("owner_actions"))
    check("owner action since is taken from the line, absent when the line has none", c.get("owner_actions", [{}, {}])[0].get("since") == "2026-12-05" and "since" not in c.get("owner_actions", [{}, {}])[1], c.get("owner_actions"))
    check("WARN names section, rule, file and line, never the text", "WARN: left out owner_actions[2] (path) from NEXT.md line 10" in out and "main.py" not in out, out)
    check("deadline from front matter; an impossible target_date is ignored", c.get("deadlines") == [{"date": "2026-12-31", "text": "Deadline"}], c.get("deadlines"))
    qs = c.get("questions", [])
    check("question since is the first-seen commit date", qs and qs[0].get("id") == "demo-two:Q1" and qs[0].get("since") == "2026-11-28", qs)
    check("the flagged question is left out with its line", len(qs) == 1 and "WARN: left out questions[1] (path) from OPEN_QUESTIONS.md line 7" in out, (qs, out))
    check("blocker since is the first-seen commit date", c.get("blockers", [{}])[0].get("since") == "2026-11-28", c.get("blockers"))
    raw = (d / ".kickoff" / "card.json").read_bytes()
    check("the written card passes the schema 2 doctor", card2_lib.doctor(raw) == set(), card2_lib.doctor(raw))

    # setting file, and a line not yet committed gets no since
    (d / "OPEN_QUESTIONS.md").write_text("---\ntitle: Q\n---\n# Q\n\nQ1: Keep the old export?\nQ3: A brand new question\n", encoding="utf-8")
    (d / ".kickoff" / "card_schema").write_text("2\n", encoding="utf-8")
    code, out = run(d)
    check("the .kickoff/card_schema file selects schema 2 (preview)", code == 0 and '"schema": 2' in out, out[:200])
    code, out = run(d, "--apply")
    c = json.loads((d / ".kickoff" / "card.json").read_text(encoding="utf-8"))
    q3 = [q for q in c["questions"] if q["id"].endswith(":Q3")]
    check("an uncommitted question has no since (never guessed)", q3 and "since" not in q3[0], q3)

    # flag wins over the file; bad value
    code, out = run(d, "--schema", "1")
    check("--schema 1 beats the file", code == 0 and '"schema": 1' in out, out[:200])
    code, out = run(d, "--schema", "3")
    check("an unknown schema value stops with exit 2", code == 2 and "unknown card schema" in out, (code, out))
    (d / ".kickoff" / "card_schema").write_text("banana\n", encoding="utf-8")
    code, out = run(d)
    check("an unknown value in the file stops with exit 2", code == 2, (code, out))

    # a secret in an owner action
    (d / ".kickoff" / "card_schema").unlink()
    (d / "NEXT.md").write_text("---\ntitle: N\n---\n# N\n\n**Waiting on you:**\n- decide: use password: hunter2 here\n", encoding="utf-8")
    code, out = run(d, "--schema", "2")
    check("a secret is left out with a WARN and no text", code == 0 and "(secret)" in out and "hunter2" not in out, out)

# doctor and siblings read a schema 2 card (gap fix, Q156 a)
import doctor_extra  # noqa: E402
S2 = {"kind": "kickoff-card", "schema": 2, "generated_at": "2026-12-09T09:30:00Z", "generator": {"name": "kickoff", "version": "1.6.0"},
      "repo": "project-a", "state": "IN_PROGRESS", "phase": {"name": "Build"}, "next": [{"text": "Wire it"}],
      "owner_actions": [{"kind": "decide", "text": "Pick the name", "since": "2026-12-05"}]}
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    d = base / "me"
    (d / ".kickoff").mkdir(parents=True)
    (d / ".gitignore").write_text(".kickoff/card.json\n", encoding="utf-8")
    (d / ".kickoff" / "card.json").write_text(json.dumps(S2), encoding="utf-8")
    r = doctor_extra.card_checks(d)
    check("doctor: a schema 2 card passes, no schema-newer warning", any(x[0] == "OK" for x in r) and not any("schema-newer" in x[1] for x in r), r)
    bad = dict(S2, owner_actions=[{"kind": "decide", "text": "see /home/x/y"}])
    (d / ".kickoff" / "card.json").write_text(json.dumps(bad), encoding="utf-8")
    r = doctor_extra.card_checks(d)
    check("doctor: a schema 2 card with a path is a WARN with rule path", any(x[0] == "WARN" and "path" in x[1] for x in r), r)
    (d / ".kickoff" / "card.json").write_text(json.dumps(dict(S2, schema=3)), encoding="utf-8")
    check("doctor: a schema 3 card is still schema-newer", any("schema-newer" in x[1] for x in doctor_extra.card_checks(d)))
    sib = base / "sib"
    (sib / ".kickoff").mkdir(parents=True)
    (sib / ".kickoff" / "card.json").write_text(json.dumps(dict(S2, repo="sib")), encoding="utf-8")
    (d / ".kickoff" / "siblings.json").write_text(json.dumps({"paths": ["../sib"]}), encoding="utf-8")
    r = subprocess.run([sys.executable, str(HERE / "siblings.py"), str(d)], capture_output=True, text=True, encoding="utf-8")
    check("siblings shows a schema 2 card", r.returncode == 0 and "sib | IN_PROGRESS" in r.stdout and "ignored" not in r.stdout, r.stdout + r.stderr)

# the NEXT template and the wording files
KIT = HERE.parent
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp) / "tmpl"
    (d / ".kickoff").mkdir(parents=True)
    (d / "PROJECT_STATUS.md").write_text("---\nproject_status: IN_PROGRESS\n---\n", encoding="utf-8")
    (d / "NEXT.md").write_bytes((KIT / "templates" / "NEXT.template.md").read_bytes())
    code, out = run(d, "--schema", "2")
    (d / "NEXT.md").write_text("# N\n\n<!--\n**Waiting on you:**\n- decide: hidden (since 2026-12-01)\n-->\n", encoding="utf-8")
    code2, out2 = run(d, "--schema", "2")
    check("a Waiting on you block inside an HTML comment is ignored", code2 == 0 and "owner_actions" not in out2, out2[:200])
    (d / "NEXT.md").write_bytes((KIT / "templates" / "NEXT.template.md").read_bytes())
    check("the NEXT template's hint block produces no owner action", code == 0 and "owner_actions" not in out, out[:300])
wrap = (KIT / "WRAPUP_PROMPT.md").read_text(encoding="utf-8")
check("wrap-up prompt describes the Waiting on you section and schema 2", "**Waiting on you:**" in wrap and "decide|test|approve" in wrap and "card_schema" in wrap)
check("checkpoint keeps the Waiting on you section", "Waiting on you" in (KIT.parent / "commands" / "checkpoint.md").read_text(encoding="utf-8"))
check("card command mentions schema 2", "--schema 2" in (KIT.parent / "commands" / "card.md").read_text(encoding="utf-8"))

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
