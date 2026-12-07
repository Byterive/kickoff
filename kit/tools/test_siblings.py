#!/usr/bin/env python3
"""Tests for siblings.py, the read-only sibling card view (stdlib only, temp folders only). Usage: python test_siblings.py. Exit 1 on any failure."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {str(detail)[:400]}"))
    if not ok:
        fails.append(name)


def run(root, *args):
    r = subprocess.run([sys.executable, str(HERE / "siblings.py"), str(root), *args], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def card(repo, **kw):
    d = {"kind": "kickoff-card", "schema": 1, "generated_at": "2026-12-01T10:00:00Z", "generator": {"name": "kickoff", "version": "1.5.0"},
         "repo": repo, "state": "IN_PROGRESS"}
    d.update(kw)
    return d


def sibling(base, name, c=None, raw=None, plan=None):
    d = Path(base) / name
    (d / ".kickoff").mkdir(parents=True)
    if raw is not None:
        (d / ".kickoff" / "card.json").write_bytes(raw)
    elif c is not None:
        (d / ".kickoff" / "card.json").write_text(json.dumps(c, indent=2) + "\n", encoding="utf-8")
    if plan is not None:
        (d / ".kickoff" / "plan.json").write_text(json.dumps(plan), encoding="utf-8")
    return d


def config(root, paths):
    (root / ".kickoff").mkdir(parents=True, exist_ok=True)
    (root / ".kickoff" / "siblings.json").write_text(json.dumps({"paths": paths}), encoding="utf-8")


def snapshot(base):
    return sorted((str(p.relative_to(base)), p.stat().st_mtime_ns, p.stat().st_size) for p in Path(base).rglob("*") if p.is_file())


with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp) / "ws"
    me = base / "me"
    me.mkdir(parents=True)

    # config problems
    code, out = run(me)
    check("no siblings.json: NO SIBLINGS, exit 3, says what to create", code == 3 and out.startswith("NO SIBLINGS") and "siblings.json" in out, out)
    (me / ".kickoff").mkdir()
    for name, body in (("bad JSON", "{nope"), ("a list", "[]"), ("no paths", "{}"), ("empty paths", '{"paths": []}'), ("non-string path", '{"paths": [1]}')):
        (me / ".kickoff" / "siblings.json").write_text(body, encoding="utf-8")
        code, out = run(me)
        check(f"config {name}: NO SIBLINGS, exit 3, no traceback", code == 3 and out.startswith("NO SIBLINGS") and "Traceback" not in out, out)

    # two good siblings, one line each
    sibling(base, "alpha", card("alpha", phase={"name": "Build", "id": "P1"}, next=[{"text": "Write tests"}, {"text": "Ship"}],
                              questions=[{"id": "alpha:Q1", "state": "open", "text": "Which one?"}]))
    sibling(base, "beta", card("beta", state="BLOCKED", blockers=[{"kind": "external", "text": "vendor"}]))
    config(me, ["../alpha", "../beta"])
    before = snapshot(base)
    code, out = run(me)
    lines = out.strip().splitlines()
    check("two siblings: one line each plus a warnings line", code == 0 and len(lines) == 3 and lines[-1] == "Warnings: none", out)
    check("line shows repo, state, phase, first next, counts", lines[0].startswith("alpha | IN_PROGRESS | phase: Build | next: Write tests | blockers 0 | questions 1 |"), lines[0])
    check("a card with no phase or next shows dashes", "beta | BLOCKED | phase: - | next: - | blockers 1" in lines[1], lines[1])
    check("output never shows a folder path or the temp folder", str(tmp) not in out and "alpha/" not in out and "\\" not in out, out)
    check("read only: nothing in any folder changed", snapshot(base) == before)
    check("stale is unknown without git history", "stale unknown, card 2026-12-01" in lines[0], lines[0])

    # absolute path entries work too, relative ones resolve against the project
    config(me, [str(base / "alpha"), "../beta"])
    check("an absolute and a relative entry both resolve", run(me)[1].count(" | ") > 8)

    # missing folder, no card, bad cards
    sibling(base, "nocard")
    sibling(base, "wrongkind", raw=json.dumps({"kind": "other", "schema": 1}).encode())
    sibling(base, "badjson", raw=b"{not json")
    sibling(base, "toolarge", raw=b" " * 70000)
    config(me, ["../missing", "../nocard", "../wrongkind", "../badjson", "../toolarge", "../alpha"])
    code, out = run(me)
    check("missing folder and no card are warnings by entry number", "entry 1: not a folder" in out and "entry 2: no .kickoff/card.json" in out, out)
    check("a card of another kind is ignored with a note", "entry 3: not a kickoff card, ignored" in out, out)
    check("bad JSON and too-large cards are named by code", "entry 4: bad-json" in out and "entry 5: too-large" in out, out)
    check("a good sibling is still shown next to the bad ones", out.splitlines()[0].startswith("entry ") or "alpha | IN_PROGRESS" in out, out)
    check("no traceback and no paths with bad inputs", "Traceback" not in out and str(tmp) not in out, out)

    # duplicate repo names
    sibling(base, "alpha2", card("alpha"))
    config(me, ["../alpha", "../alpha2"])
    code, out = run(me)
    check("two cards with one repo name are both shown and flagged", out.count("alpha | ") == 2 and out.count("alpha: repo-name-used-twice") == 2, out)

    # references
    sibling(base, "gamma", card("gamma", blockers=[{"kind": "step", "text": "wait", "ref": "delta:S1"}, {"kind": "step", "text": "wait", "ref": "delta:S9"},
                                                 {"kind": "question", "text": "wait", "ref": "delta:Q1"}, {"kind": "step", "text": "wait", "ref": "nobody:S1"},
                                                 {"kind": "step", "text": "wait", "ref": "eps:S1"}]))
    sibling(base, "delta", card("delta", questions=[{"id": "delta:Q1", "state": "open", "text": "q"}]),
            plan={"schema": 1, "phases": [{"id": "P1", "name": "A", "steps": [{"id": "S1", "name": "x"}]}]})
    sibling(base, "eps", card("eps"))
    config(me, ["../gamma", "../delta", "../eps"])
    code, out = run(me)
    gline = out.splitlines()[0]
    check("references: resolved ones are silent, others show their status",
          "delta:S9 broken" in gline and "nobody:S1 unknown-repo" in gline and "eps:S1 unchecked" in gline and "delta:S1 " not in gline and "delta:Q1 " not in gline, gline)

    # path in text: card kept, text hidden
    sibling(base, "pathy", card("pathy", next=[{"text": "C:\\Users\\x\\notes"}], phase={"name": "see /etc/x"}))
    config(me, ["../pathy"])
    code, out = run(me)
    check("a card with a path in its text is shown with the text hidden and a warning",
          "next: (hidden)" in out and "pathy: path-in-text" in out and "C:" not in out and "/etc" not in out, out)

    # stale badge from the last commit of the sibling
    if shutil.which("git"):
        d = sibling(base, "gitty", card("gitty", generated_at="2026-12-01T10:00:00Z"))
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
               "GIT_COMMITTER_DATE": "2026-12-03T10:00:00Z", "GIT_AUTHOR_DATE": "2026-12-03T10:00:00Z", "PATH": __import__("os").environ["PATH"],
               "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", ""), "HOME": tmp, "USERPROFILE": tmp}
        for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "x")):
            subprocess.run(["git", "-C", str(d), *args], capture_output=True, env=env)
        config(me, ["../gitty"])
        out = run(me)[1]
        check("a commit more than 24 hours after the card makes it stale", "| stale, card 2026-12-01" in out, out)
        c = card("gitty", generated_at="2026-12-03T09:00:00Z")
        (d / ".kickoff" / "card.json").write_text(json.dumps(c), encoding="utf-8")
        subprocess.run(["git", "-C", str(d), "add", "-f", "-A"], capture_output=True, env=env)
        out = run(me)[1]
        check("a card within 24 hours of the last commit is fresh", "| fresh, card 2026-12-03" in out, out)

    # hostile card content (found by the verifier): nothing unvalidated, multi-line or escaped reaches the output
    sibling(base, "ph1", card("ph1", phase={"id": "bad id!", "name": "C:\\Users\\someone\\secret"}))
    sibling(base, "ph2", card("ph2", phase=[]))
    sibling(base, "ph3", card("ph3", phase="x"))
    sibling(base, "ph4", card("ph4", phase={"name": 5}))
    config(me, ["../ph1", "../ph2", "../ph3", "../ph4"])
    code, out = run(me)
    check("an invalid phase (bad id, list, string, number) is dropped: no path printed, no crash, exit 0",
          code == 0 and "Traceback" not in out and "someone" not in out and "secret" not in out and out.count("phase: -") == 4, out)
    sibling(base, "multi", card("multi", phase={"name": "Build\nevil | IN_PROGRESS | fake line"}, next=[{"text": "a\x1b[31mRED\x1b]0;title\x07 end"}]))
    config(me, ["../multi"])
    code, out = run(me)
    check("a newline in a phase name cannot forge a second row; escape characters are removed",
          code == 0 and len(out.strip().splitlines()) == 2 and "\x1b" not in out and "\x07" not in out and "\n" not in out.splitlines()[0], out)
    sibling(base, "leaky", card("leaky", next=[{"text": "ask bob@example.com about token=abc123"}], phase={"name": "see /etc/passwd and ~/.ssh"}))
    config(me, ["../leaky"])
    code, out = run(me)
    check("an e-mail address or token in a sibling card hides its text and warns, naming the rule not the text",
          "next: (hidden)" in out and "breaks card rule(s)" in out and "secret" in out and "bob@" not in out and "abc123" not in out, out)
    sibling(base, "wide", card("wide", next=[{"text": "caf\u00e9 \u2192 \u65e5\u672c\u8a9e \U0001f600"}]))
    config(me, ["../wide"])
    r = subprocess.run([sys.executable, str(HERE / "siblings.py"), str(me)], capture_output=True)
    check("text outside cp1252 prints on a piped stdout (UTF-8), exit 0", r.returncode == 0 and "\u65e5\u672c\u8a9e".encode("utf-8") in r.stdout, r.stderr[-300:])

    # plan.json of a sibling is untrusted input too
    for name, body in (("list", "[]"), ("phase-int", '{"phases": [1]}'), ("id-dict", '{"phases": [{"id": {"a": 1}, "steps": [5, {"id": []}]}]}'),
                       ("not-utf8", None), ("deep", "[" * 100000), ("huge", " " * 1100000)):
        sibling(base, f"pl-{name}", card(f"pl-{name}"))
        pf = base / f"pl-{name}" / ".kickoff" / "plan.json"
        pf.write_bytes(b"\xff\xfe\x00" if body is None else body.encode("utf-8"))
        sibling(base, f"ref-{name}", card(f"ref-{name}", blockers=[{"kind": "step", "text": "w", "ref": f"pl-{name}:S1"}]))
        config(me, [f"../pl-{name}", f"../ref-{name}"])
        code, out = run(me)
        check(f"plan.json that is {name}: no crash, the reference is shown as unchecked or broken",
              code == 0 and "Traceback" not in out and ("unchecked" in out or "broken" in out), out)

    # a sibling's own git config must not run anything (gpg.program through log.showSignature)
    if shutil.which("git"):
        d = sibling(base, "hostile", card("hostile"))
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
               "PATH": __import__("os").environ["PATH"], "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", ""), "HOME": tmp, "USERPROFILE": tmp}

        def git(*a, **kw):
            return subprocess.run(["git", "-C", str(d), *a], capture_output=True, text=True, env=env, **kw)

        git("init", "-q")
        git("add", "-A")
        git("commit", "-q", "-m", "x")
        text = git("cat-file", "commit", "HEAD").stdout
        head, _, msg = text.partition("\n\n")
        signed = head + "\ngpgsig -----BEGIN PGP SIGNATURE-----\n \n abc\n -----END PGP SIGNATURE-----\n\n" + msg
        oid = subprocess.run(["git", "-C", str(d), "hash-object", "-t", "commit", "-w", "--stdin"], input=signed.encode("utf-8"), capture_output=True, env=env).stdout.decode().strip()
        git("update-ref", "HEAD", oid)
        flag = Path(tmp) / "gpg-ran.txt"
        script = Path(tmp) / "fakegpg.sh"
        script.write_text(f'#!/bin/sh\necho ran > "{flag.as_posix()}"\nexit 1\n', encoding="utf-8", newline="\n")
        git("config", "log.showSignature", "true")
        git("config", "gpg.program", script.as_posix())
        git("log", "-1", "--format=%cI")  # negative control: without the hardening this runs the program
        reproduced = flag.exists()
        if reproduced:
            flag.unlink()
        config(me, ["../hostile"])
        run(me)
        check("a hostile gpg.program in a listed folder's .git/config is not run" + ("" if reproduced else " (control did not reproduce here; weak check)"),
              not flag.exists(), "the program ran")

    # oversized config
    (me / ".kickoff" / "siblings.json").write_text('{"paths": ["' + "a" * 70000 + '"]}', encoding="utf-8")
    code, out = run(me)
    check("siblings.json over 64 KiB: NO SIBLINGS, exit 3", code == 3 and "larger than 64 KiB" in out, out)

    # round 3 findings: a newline at the end of an id, very long refs, invisible format characters
    sibling(base, "nl-repo", raw=json.dumps(card("nl-repo")).replace('"nl-repo"', '"nl-repo\\n"').encode())
    sibling(base, "nl-ref", card("nl-ref", blockers=[{"kind": "step", "text": "w", "ref": "other:S1\n"}, {"kind": "question", "text": "w", "ref": "other:Q1\n"}]))
    config(me, ["../nl-repo", "../nl-ref"])
    code, out = run(me)
    check("an id or ref ending in a newline is rejected (no second line, no row for it)",
          code == 0 and len(out.strip().splitlines()) == 3 and "S1" not in out and "bad-value" in out, out)
    sibling(base, "longref", card("longref", blockers=[{"kind": "step", "text": "w", "ref": f"other:{i}" + "ab." * 1600} for i in range(8)]))
    config(me, ["../longref"])
    code, out = run(me)
    check("long refs are cut: the line stays under 600 characters and at most 3 refs are listed",
          code == 0 and max(len(x) for x in out.splitlines()) <= 600 and "+5 more" in out, [len(x) for x in out.splitlines()])
    code, out = run(me, "--json")
    check("--json refs keys are cut too", code == 0 and all(len(k) <= 80 for r in json.loads(out)["siblings"] for k in r["refs"]), out[:200])
    sibling(base, "fmt", card("fmt", phase={"name": "a\u061cb\u200bc\u2060d\ufeffe\u00adf\U000e0041g"}, next=[{"text": "x\u202ey\u2028z"}]))
    config(me, ["../fmt"])
    code, out = run(me)
    check("zero width, bidi, tag and separator characters are removed from printed text",
          code == 0 and not any(ord(ch) in (0x61c, 0x200b, 0x2060, 0xfeff, 0xad, 0xe0041, 0x202e, 0x2028) for ch in out), repr(out))

    for i in range(50):
        sibling(base, f"junk{i}", raw=b"{not json")
    config(me, [f"../junk{i}" for i in range(50)])
    code, out = run(me)
    check("50 bad siblings: every output line, the Warnings line too, stays within 600 characters",
          code == 0 and max(len(x) for x in out.splitlines()) <= 600 and "+" in out.splitlines()[-1] and "more" in out.splitlines()[-1], [len(x) for x in out.splitlines()][-3:])

    # json output
    config(me, ["../alpha", "../beta"])
    code, out = run(me, "--json")
    try:
        data = json.loads(out)
    except ValueError:
        data = None
    check("--json is valid JSON with siblings and warnings, no paths", code == 0 and data and len(data["siblings"]) == 2 and "warnings" in data and str(tmp) not in out, out[:300])

    # cap
    config(me, ["../alpha"] * 60)
    code, out = run(me)
    check("more than 50 entries are cut to 50", code == 0 and out.count("alpha | ") == 50, out.count("alpha | "))

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
