#!/usr/bin/env python3
"""Tests for card.py, the card generator (stdlib only, temp folders only). Usage: python test_card_gen.py. Exit 1 on any failure."""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import card_lib  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {str(detail)[:300]}"))
    if not ok:
        fails.append(name)


def run(root, *args):
    r = subprocess.run([sys.executable, str(HERE / "card.py"), str(root), *args], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def project(tmp, name, status=None, nxt=None, blocked=None, plan=None, questions=None):
    d = Path(tmp) / name
    (d / ".kickoff").mkdir(parents=True)
    if status is not None or blocked is not None:
        fm = "---\ntitle: S\n" + (f"project_status: {status}\n" if status is not None else "") + (f"blocked_by: {blocked}\n" if blocked is not None else "") + "---\n# S\n"
        (d / "PROJECT_STATUS.md").write_text(fm, encoding="utf-8")
    if nxt is not None:
        (d / "NEXT.md").write_text(f"---\ntitle: N\nnext: {nxt}\n---\n# N\n", encoding="utf-8")
    if plan is not None:
        (d / ".kickoff" / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    if questions is not None:
        (d / "OPEN_QUESTIONS.md").write_text("---\ntitle: Q\n---\n# Open questions\n\n" + questions, encoding="utf-8")
    return d


def card_of(d):
    return json.loads((d / ".kickoff" / "card.json").read_text(encoding="utf-8"))


PLAN = {"schema": 1, "phases": [
    {"id": "P1", "name": "Build", "status": "IN_PROGRESS", "steps": [
        {"id": "S1", "name": "Write the parser", "status": "DONE"},
        {"id": "S2", "name": "Write the tests", "status": "IN_PROGRESS"},
        {"id": "S3", "name": "Ship", "status": "PLANNED"},
        {"id": "S4", "name": "Announce", "status": "PLANNED"},
        {"id": "S5", "name": "Retro", "status": "PLANNED"}]},
    {"id": "P2", "name": "Later", "status": "PLANNED"}]}

with tempfile.TemporaryDirectory() as tmp:
    # 1. plan source
    d = project(tmp, "Demo Plan", plan=PLAN)
    code, out = run(d, "--apply")
    c = card_of(d) if code == 0 else {}
    check("plan project: card written, exit 0", code == 0 and c.get("kind") == "kickoff-card" and c.get("schema") == 1, out)
    check("repo slug from the folder name", c.get("repo") == "demo-plan", c)
    check("state IN_PROGRESS and current phase", c.get("state") == "IN_PROGRESS" and c.get("phase") == {"name": "Build", "id": "P1"}, c)
    check("next is at most 3, steps in progress first, with plan ids",
          [n.get("ref") for n in c.get("next", [])] == ["S2", "S3", "S4"], c.get("next"))
    check("written card passes the doctor rules", card_lib.doctor((d / ".kickoff" / "card.json").read_bytes()) == set())
    check("card file is 2-space JSON with a trailing newline", (d / ".kickoff" / "card.json").read_bytes().endswith(b"}\n") and b'\n  "kind"' in (d / ".kickoff" / "card.json").read_bytes())
    check("no temp file left behind", not list((d / ".kickoff").glob(".card-*")))
    gi = (d / ".gitignore").read_text(encoding="utf-8")
    check(".gitignore got the card line", gi.splitlines() == [".kickoff/card.json"], gi)
    run(d, "--apply")
    check("second run does not repeat the .gitignore line", (d / ".gitignore").read_text(encoding="utf-8").count(".kickoff/card.json") == 1)

    # 2. .gitignore with content and no trailing newline is kept
    d = project(tmp, "keep-ignore", status="IN_PROGRESS")
    (d / ".gitignore").write_text("node_modules", encoding="utf-8")
    run(d, "--apply")
    check(".gitignore keeps its lines and gains one", (d / ".gitignore").read_text(encoding="utf-8").splitlines() == ["node_modules", ".kickoff/card.json"])

    # 3. plan states
    done = {"schema": 1, "phases": [{"id": "P1", "name": "A", "status": "DONE"}, {"id": "P2", "name": "B", "status": "CUT"}]}
    d = project(tmp, "all-done", plan=done)
    run(d, "--apply")
    check("all DONE or CUT gives DONE, no phase, no next", card_of(d).get("state") == "DONE" and "phase" not in card_of(d) and card_of(d).get("next") == [], card_of(d))
    blocked = {"schema": 1, "phases": [{"id": "P1", "name": "A", "status": "IN_PROGRESS", "steps": [{"id": "S1", "name": "x", "status": "BLOCKED"}]}]}
    d = project(tmp, "plan-blocked", plan=blocked)
    run(d, "--apply")
    check("a BLOCKED step gives BLOCKED", card_of(d).get("state") == "BLOCKED", card_of(d))
    planned = {"schema": 1, "phases": [{"id": "P1", "name": "A", "status": "PLANNED"}]}
    d = project(tmp, "plan-planned", plan=planned)
    run(d, "--apply")
    check("nothing started gives PLANNED", card_of(d).get("state") == "PLANNED", card_of(d))

    # 4. front matter source
    d = project(tmp, "fields-only", status="WIP", nxt="Fix the login page", blocked="vendor reply; other-repo:S7; other-repo:Q12")
    code, out = run(d, "--apply")
    c = card_of(d) if code == 0 else {}
    check("fields project: state normalised from project_status", c.get("state") == "IN_PROGRESS", out)
    check("next comes from NEXT.md without a ref", c.get("next") == [{"text": "Fix the login page"}], c.get("next"))
    check("blockers: external, step and question kinds",
          [(b["kind"], b.get("ref")) for b in c.get("blockers", [])] == [("external", None), ("step", "other-repo:S7"), ("question", "other-repo:Q12")], c.get("blockers"))

    # 5. no source
    for name, kw in (("no-files", {}), ("unknown-status", {"status": "UNKNOWN"}), ("bad-status", {"status": "sparkly"}), ("blank-status", {"status": ""})):
        d = project(tmp, name, **kw)
        code, out = run(d, "--apply")
        check(f"{name}: no card, exit 3, nothing written", code == 3 and out.startswith("NO CARD") and not (d / ".kickoff" / "card.json").exists() and not (d / ".gitignore").exists(), out)
    d = project(tmp, "bad-plan", status="IN_PROGRESS", plan={"schema": 9})
    check("an invalid plan.json falls back to the front matter", run(d, "--apply")[0] == 0 and card_of(d)["state"] == "IN_PROGRESS")

    # 6. slug
    d = project(tmp, "My Project_2!", status="PLANNED")
    run(d, "--apply")
    check("slug: lower case, runs of other characters become one hyphen", card_of(d)["repo"] == "my-project-2", card_of(d))
    d = project(tmp, "___", status="PLANNED")
    code, out = run(d, "--apply")
    check("slug empty: no card, exit 3", code == 3 and not (d / ".kickoff" / "card.json").exists(), out)
    d = project(tmp, "abcdefghij-" * 7, status="PLANNED")
    run(d, "--apply")
    check("slug cut at 64 and stripped", card_of(d)["repo"] == ("abcdefghij-" * 7)[:64].strip("-"), card_of(d))
    d = project(tmp, "a" * 40, status="PLANNED")
    code, out = run(d, "--apply")
    check("an unbroken 32+ character folder name is refused as secret-like, naming the repo field",
          code == 4 and "secret in repo" in out and not (d / ".kickoff" / "card.json").exists(), out)

    # 7. questions
    qs = "Q39: Which Acme issue?   Name it later.\nQ41: Run via card.py?\nNot a question line\n- Q7: dash form\nQ8 no colon\n"
    d = project(tmp, "with-questions", status="PLANNED", questions=qs)
    run(d, "--apply")
    q = card_of(d).get("questions", [])
    check("questions: Qn lines only, id <repo>:Qn, state open, whitespace collapsed",
          [(x["id"], x["state"]) for x in q] == [("with-questions:Q39", "open"), ("with-questions:Q41", "open"), ("with-questions:Q7", "open")]
          and q[0]["text"] == "Which Acme issue? Name it later.", q)
    d = project(tmp, "many-questions", status="PLANNED", questions="".join(f"Q{i}: q number {i}\n" for i in range(1, 31)))
    run(d, "--apply")
    check("more than 20 questions are cut to 20", len(card_of(d)["questions"]) == 20)
    d = project(tmp, "long-text", status="PLANNED", questions="Q1: " + "word " * 100 + "\n")
    run(d, "--apply")
    check("long text is cut to 300 characters", len(card_of(d)["questions"][0]["text"]) <= 300)

    # 8. privacy refusals
    cases = (("path-in-blocker", dict(status="BLOCKED", blocked="waits for C:\\Users\\x\\notes"), "path", "blockers[0].text", "C:\\Users"),
             ("path-in-next", dict(status="PLANNED", nxt="/etc/hosts needs a fix"), "path", "next[0].text", "/etc/hosts"),
             ("secret-in-question", dict(status="PLANNED", questions="Q1: use token=abc123 here\n"), "secret", "questions[0].text", "abc123"),
             ("email-in-next", dict(status="PLANNED", nxt="mail bob@example.com"), "secret", "next[0].text", "bob@example.com"))
    for name, kw, rule, where, leak in cases:
        d = project(tmp, name, **kw)
        code, out = run(d, "--apply")
        check(f"{name}: refused with exit 4, names rule and field, never the text",
              code == 4 and out.startswith("REFUSED") and f"{rule} in {where}" in out and leak not in out and not (d / ".kickoff" / "card.json").exists() and not (d / ".gitignore").exists(), out)
    d = project(tmp, "block-listed", status="PLANNED", nxt="talk to Acme Corp")
    (Path(tmp) / "block.txt").write_text("acme corp\n", encoding="utf-8")
    code, out = run(d, "--apply", "--blocklist", str(Path(tmp) / "block.txt"))
    check("a block list term refuses the card", code == 4 and "blocklist" in out and "Acme" not in out and not (d / ".kickoff" / "card.json").exists(), out)
    d = project(tmp, "old-card", status="PLANNED", nxt="/etc/hosts needs a fix")
    (d / ".kickoff" / "card.json").write_text("{}\n", encoding="utf-8")
    run(d, "--apply")
    check("a refusal leaves an existing card file as it was", (d / ".kickoff" / "card.json").read_text(encoding="utf-8") == "{}\n")

    # 9. preview
    d = project(tmp, "preview", status="PLANNED")
    code, out = run(d)
    check("without --apply nothing is written and the card is shown",
          code == 0 and '"kind": "kickoff-card"' in out and not (d / ".kickoff" / "card.json").exists() and not (d / ".gitignore").exists(), out)

    # 10. a ledger table row that looks like a question is not read; only OPEN_QUESTIONS.md is
    d = project(tmp, "ledger", status="PLANNED")
    (d / "REQUIREMENTS.md").write_text("| Q1 | something | open |\nQ2: from the ledger\n", encoding="utf-8")
    run(d, "--apply")
    check("REQUIREMENTS.md is not a question source", "questions" not in card_of(d), card_of(d))

    # 11. file problems: a message and an exit code, never a traceback; the .gitignore keeps its own bytes
    d = project(tmp, "crlf-ignore", status="PLANNED")
    (d / ".gitignore").write_bytes(b"node_modules\r\n*.log\r\n")
    code, out = run(d, "--apply")
    check(".gitignore with CRLF keeps its line endings", code == 0 and (d / ".gitignore").read_bytes() == b"node_modules\r\n*.log\r\n.kickoff/card.json\r\n", (d / ".gitignore").read_bytes())
    d = project(tmp, "crlf-has-entry", status="PLANNED")
    (d / ".gitignore").write_bytes(b"node_modules\r\n.kickoff/card.json\r\n")
    run(d, "--apply")
    check(".gitignore that already has the line is left byte for byte", (d / ".gitignore").read_bytes() == b"node_modules\r\n.kickoff/card.json\r\n")
    d = project(tmp, "utf16-ignore", status="PLANNED")
    (d / ".gitignore").write_bytes(b"\xff\xfen\x00o\x00\n\x00")
    code, out = run(d, "--apply")
    check(".gitignore that is not UTF-8 gives no traceback", "Traceback" not in out and code in (0, 5), out)
    d = project(tmp, "ignore-is-dir", status="PLANNED")
    (d / ".gitignore").mkdir()
    code, out = run(d, "--apply")
    check(".gitignore that is a folder: message, exit 5, no card", code == 5 and out.startswith("ERROR") and "Traceback" not in out and not (d / ".kickoff" / "card.json").exists(), out)
    d = project(tmp, "card-is-dir", status="PLANNED")
    (d / ".kickoff" / "card.json").mkdir()
    code, out = run(d, "--apply")
    check("card.json that is a folder: message, exit 5, no temp file left", code == 5 and "Traceback" not in out and not list((d / ".kickoff").glob(".card-*")), out)
    d = Path(tmp) / "kickoff-is-file"
    d.mkdir()
    (d / "PROJECT_STATUS.md").write_text("---\nproject_status: PLANNED\n---\n", encoding="utf-8")
    (d / ".kickoff").write_text("x", encoding="utf-8")
    code, out = run(d, "--apply")
    check(".kickoff that is a file: message, exit 5", code == 5 and "Traceback" not in out, out)

    # 12. text handling
    d = project(tmp, "unicode-preview", status="PLANNED", nxt="caf\u00e9 \u2713 \u65e5\u672c\u8a9e")
    r = subprocess.run([sys.executable, str(HERE / "card.py"), str(d)], capture_output=True)
    check("preview with non-ASCII text does not crash on a piped stdout", r.returncode == 0 and "\u65e5\u672c\u8a9e".encode("utf-8") in r.stdout, r.stderr[-200:])
    d = project(tmp, "bom-files", status="PLANNED")
    (d / "OPEN_QUESTIONS.md").write_bytes(b"\xef\xbb\xbfQ1: first question\nQ2: second\n")
    (d / "PROJECT_STATUS.md").write_bytes(b"\xef\xbb\xbf---\nproject_status: PLANNED\n---\n")
    run(d, "--apply")
    check("a BOM in OPEN_QUESTIONS.md and PROJECT_STATUS.md does not drop the first line or the front matter",
          card_of(d).get("state") == "PLANNED" and [q["id"] for q in card_of(d)["questions"]] == ["bom-files:Q1", "bom-files:Q2"], card_of(d))
    d = project(tmp, "bad-encoding", status="PLANNED")
    (d / "OPEN_QUESTIONS.md").write_bytes(b"Q1: caf\xe9\n")
    code, out = run(d, "--apply")
    check("OPEN_QUESTIONS.md that is not UTF-8: a note, no questions, card still written", code == 0 and "NOTE: OPEN_QUESTIONS.md is not UTF-8" in out and "questions" not in card_of(d), out)
    d = project(tmp, "dup-ids", status="PLANNED", questions="Q1: first\nQ1: again\nQ2: other\n")
    run(d, "--apply")
    check("a repeated question id keeps the first line only", [(q["id"], q["text"]) for q in card_of(d)["questions"]] == [("dup-ids:Q1", "first"), ("dup-ids:Q2", "other")], card_of(d))

# 13. doctor checks (doctor_extra.card_checks)
import os  # noqa: E402
import shutil  # noqa: E402
import doctor_extra  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    d = project(tmp, "doc-ok", status="IN_PROGRESS", nxt="Ship it")
    check("doctor: no card, no lines", doctor_extra.card_checks(d) == [])
    run(d, "--apply")
    r = doctor_extra.card_checks(d)
    check("doctor: a generated card gives one OK and no WARN", [x[0] for x in r] == ["OK"], r)
    c = card_of(d)
    c["next"] = [{"text": "C:\\Users\\x\\secret-notes"}]
    (d / ".kickoff" / "card.json").write_text(json.dumps(c, indent=2) + "\n", encoding="utf-8")
    r = doctor_extra.card_checks(d)
    check("doctor: a card with a path is a WARN naming the rule, never the text",
          r[0][0] == "WARN" and "path" in r[0][1] and "secret-notes" not in r[0][1] and "Users" not in r[0][1], r)
    (d / ".kickoff" / "card.json").write_bytes(b"{not json")
    check("doctor: a broken card is a WARN with bad-json", doctor_extra.card_checks(d)[0][0] == "WARN" and "bad-json" in doctor_extra.card_checks(d)[0][1])
    d = project(tmp, "doc-noignore", status="IN_PROGRESS")
    run(d, "--apply")
    (d / ".gitignore").unlink()
    check("doctor: a card that is not in .gitignore is a WARN", any(x[0] == "WARN" and ".gitignore" in x[1] for x in doctor_extra.card_checks(d)), doctor_extra.card_checks(d))
    d = project(tmp, "doc-old", status="IN_PROGRESS", nxt="x")
    run(d, "--apply")
    old = card_of(d)
    old["generated_at"] = "2026-01-01T00:00:00Z"
    (d / ".kickoff" / "card.json").write_text(json.dumps(old, indent=2) + "\n", encoding="utf-8")
    r = doctor_extra.card_checks(d)
    check("doctor: a card far older than the status files is an INFO, not a WARN", [x[0] for x in r] == ["OK", "INFO"], r)
    orig = doctor_extra._card_lib
    doctor_extra._card_lib = lambda: None
    r = doctor_extra.card_checks(d)
    doctor_extra._card_lib = orig
    check("doctor: without card_lib.py the check is skipped with an INFO", [x[0] for x in r] == ["INFO"] and "card_lib.py" in r[0][1], r)
    if shutil.which("git"):
        d = project(tmp, "doc-tracked", status="IN_PROGRESS")
        run(d, "--apply")
        git = lambda *a: subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True)  # noqa: E731
        git("init", "-q")
        git("add", "-f", ".kickoff/card.json")
        r = doctor_extra.card_checks(d)
        check("doctor: a card tracked by git is a WARN", any(x[0] == "WARN" and "tracked" in x[1] for x in r), r)
    d = project(tmp, "doc-dir", status="IN_PROGRESS")
    (d / ".kickoff" / "card.json").mkdir()
    r = doctor_extra.card_checks(d)
    check("doctor: card.json that is a folder is a WARN, not silence", [x[0] for x in r] == ["WARN"] and "not a regular file" in r[0][1], r)
    d = project(tmp, "doc-stray", status="IN_PROGRESS", nxt="x")
    run(d, "--apply")
    stray = Path(tmp) / "stray-tools"
    stray.mkdir()
    for f in ("doctor_extra.py", "companions.py", "profile_lib.py", "card_lib.py"):
        shutil.copy2(HERE / f, stray / f)
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_ROOT"}
    r = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import doctor_extra; print(doctor_extra.card_checks(sys.argv[2]))", str(stray), str(d)],
                       capture_output=True, text=True, env=env)
    check("doctor: a stray card_lib.py without card.schema.json beside it gives no crash and no path",
          r.returncode == 0 and "Traceback" not in r.stderr and "card.schema.json" not in r.stdout + r.stderr and str(tmp) not in r.stdout + r.stderr, r.stdout[-300:] + r.stderr[-300:])
    d = project(tmp, "doc-e2e", status="IN_PROGRESS", nxt="Ship it")
    run(d, "--apply")
    r = subprocess.run([sys.executable, str(HERE / "doctor.py"), str(d)], capture_output=True, text=True, encoding="utf-8")
    check("doctor.py prints the card line", "card.json passes the card schema and privacy rules" in r.stdout, r.stdout[-500:])

KITROOT = HERE.parent
wp = (KITROOT / "WRAPUP_PROMPT.md").read_text(encoding="utf-8")
cp = (KITROOT.parent / "commands" / "checkpoint.md").read_text(encoding="utf-8")
check("wrap-up prompt has the card step before the summary", 'card.py" --apply' in wp and wp.index("card.py") < wp.index("Finish with one summary"))
check("checkpoint has the card step and never lets it stop the checkpoint", 'card.py" --apply' in cp and "never stops the checkpoint" in cp)
nums = [int(m) for m in re.findall(r"(?m)^(\d+)\. ", wp)]
check("wrap-up step numbers 1 to 17 are all present, in order", nums == list(range(1, 18)), nums)

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
