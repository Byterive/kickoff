#!/usr/bin/env python3
"""Conformance and behaviour tests for programs.py / programs_lib.py (stdlib only). Usage: python test_programs.py

Reads kit/tests/programs/expected.json: {"hubs": {file: {"valid": bool}}, "messages": {file: status or "ignored"}}.
DevHarbor pins the same fixtures, so both tools must give these verdicts. Exit 1 on any failure.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

T = Path(__file__).resolve().parent
FIX = T.parent / "tests" / "programs"
sys.path.insert(0, str(T))
import programs  # noqa: E402
import programs_lib as pl  # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {str(detail)[:300]}"))
    if not ok:
        fails.append(name)


def cli(*args, root="."):
    r = subprocess.run([sys.executable, str(T / "programs.py"), "--root", str(root), *args], capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def tree_hash(folder):
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(Path(folder).rglob("*")) if p.is_file()}


expected = json.loads((FIX / "expected.json").read_text(encoding="utf-8"))

# 1. hub verdicts (library and validate-hub exit codes)
for rel, exp in expected["hubs"].items():
    d = json.loads((FIX / rel).read_text(encoding="utf-8"))
    valid = d.get("kind") == pl.KIND and not pl.validate_hub(d)
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copy(FIX / rel, Path(tmp) / "program.json")
        code, out, err = cli("validate-hub", tmp)
    check(f"hub {rel} valid={exp['valid']}", valid == exp["valid"] and code == (0 if exp["valid"] else 2), (pl.validate_hub(d), code, out))

# 2. not a hub: other kind, not JSON, no program.json, no folder -> not an error, exit 1 from validate-hub
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    (tmp / "other").mkdir()
    (tmp / "other" / "program.json").write_text('{"schema": 1, "kind": "something-else"}', encoding="utf-8")
    (tmp / "broken").mkdir()
    (tmp / "broken" / "program.json").write_text("{not json", encoding="utf-8")
    (tmp / "empty").mkdir()
    for name, state in (("other", "not-hub"), ("broken", "not-hub"), ("empty", "not-hub"), ("nowhere", "missing")):
        got = pl.read_hub(tmp / name)[0]
        code = cli("validate-hub", str(tmp / name))[0]
        check(f"read_hub {name} -> {state}", got == state and code == 1, (got, code))

# 3. message statuses
got = pl.read_messages(FIX / "hub")
status = {"hub/messages/" + m["file"]: m["status"] for m in got["messages"]}
status.update({"hub/messages/" + p["file"]: "ignored" for p in got["problems"]})
for rel, exp in expected["messages"].items():
    check(f"message {Path(rel).name} -> {exp}", status.get(rel) == exp, status.get(rel))
check("every message file is in expected.json", sorted(status) == sorted(expected["messages"]), set(status) ^ set(expected["messages"]))

# 4. front matter subset: BOM, CRLF, flow lists, quotes, comments; outside the subset -> None
fm = pl.parse_front_matter("id: 'A-1'\r\nto: [web, api]\r\nrefs:\r\n  - X-1\r\nreply_to: ''  \r\ntype: fyi # note")
check("front matter subset parses", fm == {"id": "A-1", "to": ["web", "api"], "refs": ["X-1"], "reply_to": "", "type": "fyi"}, fm)
check("nested mapping is outside the subset", pl.parse_front_matter("to:\n  web: 1") is None)
with tempfile.TemporaryDirectory() as tmp:
    (Path(tmp) / "messages").mkdir()
    (Path(tmp) / "messages" / "a.md").write_bytes("﻿---\r\nid: M-1\r\nfrom: web\r\nto: all\r\ntype: request\r\n---\r\nhi\r\n".encode("utf-8"))
    r = pl.read_messages(tmp)["messages"]
    check("BOM + CRLF message is read", len(r) == 1 and r[0]["status"] == "open" and r[0]["to"] == ["all"], r)


def member(tmp, hub_path, key="web", plan=True):
    root = Path(tmp) / "member"
    (root / ".kickoff").mkdir(parents=True)
    (root / ".kickoff" / "programs.json").write_text(json.dumps({"hubs": [{"path": str(hub_path), "member": key}]}), encoding="utf-8")
    if plan:
        (root / ".kickoff" / "plan.json").write_text(json.dumps({"schema": 1, "phases": [{"id": "p2", "name": "Build", "steps": [{"id": "p2-s1", "name": "x"}]}]}), encoding="utf-8")
    return root


# 5. inbox: open messages addressed to the member, its sub-programs or all; goals linking it
with tempfile.TemporaryDirectory() as tmp:
    hub = Path(tmp) / "hub"
    shutil.copytree(FIX / "hub", hub)
    before = tree_hash(hub)
    root = member(tmp, "../hub")
    code, out, err = cli("inbox", "--json", root=root)
    rows = json.loads(out) if code == 0 else []
    ids = sorted(m["id"] for m in rows[0]["messages"]) if rows else []
    check("inbox lists open messages to web, site or all", ids == ["MSG-brand-kit-20261111T080000Z", "MSG-brand-kit-20261112T110000Z", "MSG-you-20261112T100000Z"], (code, ids, err))
    goals = rows[0]["goals"] if rows else []
    check("inbox lists goals linking this member's items", [(g["id"], [(i["id"], i["in_plan"]) for i in g["items"]]) for g in goals] == [("G3", [("p2", True), ("p2-s3", False)])], goals)
    code, out, err = cli("inbox", root=root)
    check("inbox text has the heading and marks unknown plan ids", code == 0 and out.startswith("Program inbox") and "p2-s3 (not in plan.json)" in out, out + err)
    check("inbox never changes the hub", tree_hash(hub) == before)
    check("no programs.json -> inbox and check print nothing", cli("inbox", root=tmp)[1] == "" and cli("check", root=tmp)[1] == "")

    # 6. one warning line, never a failure
    cases = {"missing hub": member(Path(tmp) / "a", "../nowhere"), "not a hub": member(Path(tmp) / "b", str(FIX / "hubs")),
             "unknown member": member(Path(tmp) / "c", str(hub), key="mobile")}
    bad = Path(tmp) / "d" / "member" / ".kickoff"
    bad.mkdir(parents=True)
    (bad / "programs.json").write_text("{oops", encoding="utf-8")
    cases["bad programs.json"] = bad.parent
    inv = Path(tmp) / "inv"
    inv.mkdir()
    shutil.copy(FIX / "hubs" / "invalid" / "bad_owner.json", inv / "program.json")
    cases["invalid hub"] = member(Path(tmp) / "e", str(inv))
    for name, r in cases.items():
        code, out, err = cli("inbox", root=r)
        warns = [ln for ln in out.splitlines() if "WARN" in ln]
        check(f"inbox {name}: exit 0, one warning line", code == 0 and len(warns) == 1, out + err)
    for name, r in cases.items():
        code, out, _ = cli("check", root=r)
        lvl = "INFO" if name == "invalid hub" else "WARN"
        check(f"check {name}: {lvl} only", code == 0 and out.startswith(lvl) and "FAIL" not in out, out)
    check("check good hub: OK", cli("check", root=root)[1].startswith("OK   program hub ../hub: member 'web'"))
    import doctor_extra  # the doctor path: same lines, nothing without programs.json
    check("doctor_extra.program_checks", doctor_extra.program_checks(cases["missing hub"])[0][0] == "WARN"
          and doctor_extra.program_checks(tmp) == [], doctor_extra.program_checks(cases["missing hub"]))

    # 7. write: exact DevHarbor format, exclusive create, +1 s on collision, never edits anything else
    now = datetime(2026, 11, 14, 9, 30, 5, tzinfo=timezone.utc)
    r1 = programs.write_message(hub, "web", ["api", "site"], "request", "  Need the price field.\n", ["SITE-R3"], now=now)
    text = (hub / "messages" / r1["file"]).read_text(encoding="utf-8")
    want = ("---\nid: MSG-web-20261114T093005Z\nfrom: web\nto:\n- api\n- site\ntype: request\nrefs:\n- SITE-R3\n"
            "reply_to: ''\n---\nNeed the price field.\n")
    check("write: file name", r1["file"] == "2026-11-14T093005Z-web-to-api-site.md", r1)
    check("write: exact text (key order, lists, empty reply_to)", text == want, text)
    r2 = programs.write_message(hub, "web", ["api", "site"], "fyi", "second", now=now)
    check("write: same second -> +1 s", r2["id"] == "MSG-web-20261114T093006Z" and r2["file"].startswith("2026-11-14T093006Z"), r2)
    (hub / "messages" / "2026-11-14T093007Z-web-to-all.md").write_text("taken", encoding="utf-8")
    r3 = programs.write_message(hub, "web", ["all"], "fyi", "third", now=now.replace(second=7))
    check("write: existing file is never overwritten", r3["file"].startswith("2026-11-14T093008Z") and
          (hub / "messages" / "2026-11-14T093007Z-web-to-all.md").read_text(encoding="utf-8") == "taken", r3)
    r4 = programs.write_message(hub, "web", ["you"], "answer", "done", reply_to="MSG-you-20261112T100000Z", now=now)
    after = pl.read_messages(hub)
    st = {m["id"]: m["status"] for m in after["messages"]}
    check("written messages are valid and the answer answers", r4["id"] in st and st["MSG-you-20261112T100000Z"] == "answered"
          and st["MSG-web-20261114T093005Z"] == "open", st)
    for bad_args, why in ((("web", [], "fyi", "x"), "empty to"), (("web", ["api"], "close", "x"), "close without reply_to"),
                          (("web", ["Api"], "fyi", "x"), "bad to key"), (("web", ["api"], "ask", "x"), "bad type"),
                          (("web", ["api"], "fyi", "  "), "empty text"), (("Web", ["api"], "fyi", "x"), "bad from")):
        try:
            programs.write_message(hub, *bad_args, now=now)
            check(f"write refuses {why}", False)
        except ValueError:
            check(f"write refuses {why}", True)
    changed = {k for k in set(before) | set(tree_hash(hub)) if before.get(k) != tree_hash(hub).get(k)}
    check("write only adds files in messages/", all(k.startswith("messages/") and k not in before for k in changed), changed)
    code, out, err = cli("write", "--to", "api", "--type", "fyi", "--text", "from the CLI", root=root)
    check("CLI write uses the member key as from", code == 0 and "MSG-web-" in out, out + err)
    code, out, err = cli("write", "--to", "api", "--type", "fyi", "--text", "x", root=cases["unknown member"])
    check("CLI write refuses a member not in the hub", code == 1 and "not in the hub" in err, out + err)

# 8. hub-init: adds only what is missing, never overwrites program.json or existing files
with tempfile.TemporaryDirectory() as tmp:
    hub = Path(tmp) / "hub"
    hub.mkdir()
    shutil.copy(FIX / "hub" / "program.json", hub / "program.json")
    (hub / "DECISIONS.md").write_text("mine\n", encoding="utf-8")
    (hub / "CLAUDE.md").write_text("# rules\n", encoding="utf-8")
    (hub / "tools").mkdir()
    (hub / "tools" / "budgets.json").write_text('{"max_md_lines": 300, "skip_dirs": []}', encoding="utf-8")
    pj = (hub / "program.json").read_bytes()
    code, out, err = cli("hub-init", root=hub)
    check("hub-init dry run writes nothing", code == 0 and "would create REQUIREMENTS.md" in out and not (hub / "REQUIREMENTS.md").exists(), out + err)
    code, out, err = cli("hub-init", "--apply", root=hub)
    made = sorted(p.relative_to(hub).as_posix() for p in hub.rglob("*") if p.is_file())
    check("hub-init creates the missing files", code == 0 and made == ["CLAUDE.md", "DECISIONS.md", "REQUIREMENTS.md", "messages/.gitkeep",
          "program.json", "programs/brand/README.md", "programs/site/README.md", "prompts/README.md", "tools/budgets.json"], (made, out, err))
    check("hub-init keeps program.json and DECISIONS.md byte for byte", (hub / "program.json").read_bytes() == pj
          and (hub / "DECISIONS.md").read_text(encoding="utf-8") == "mine\n")
    check("hub-init fills the sub-program README", "# Website (site, prefix SITE)" in (hub / "programs/site/README.md").read_text(encoding="utf-8"))
    check("hub-init adds the CLAUDE.md rule once", (hub / "CLAUDE.md").read_text(encoding="utf-8").count("Program hub:") == 1)
    check("hub-init skips messages/ in budgets", json.loads((hub / "tools/budgets.json").read_text(encoding="utf-8"))["skip_dirs"] == ["messages"])
    code, out, err = cli("hub-init", "--apply", root=hub)
    check("hub-init twice changes nothing", code == 0 and "create" not in out and "append" not in out
          and (hub / "CLAUDE.md").read_text(encoding="utf-8").count("Program hub:") == 1, out)
    check("hub messages/ has no .md besides messages", pl.read_messages(hub) == {"messages": [], "problems": [], "capped": False})
    other = Path(tmp) / "other"
    other.mkdir()
    (other / "program.json").write_text('{"kind": "npm-workspace"}', encoding="utf-8")
    code, out, err = cli("hub-init", "--apply", root=other)
    check("hub-init refuses a folder whose program.json is not a hub", code == 1 and not (other / "DECISIONS.md").exists(), out + err)
    code, out, err = cli("hub-init", "--apply", root=Path(tmp) / "new")
    check("hub-init without program.json says DevHarbor writes it", code == 0 and "no program.json yet" in out and (Path(tmp) / "new" / "DECISIONS.md").exists(), out + err)

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
