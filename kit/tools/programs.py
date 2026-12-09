#!/usr/bin/env python3
"""Program hubs for a kickoff member project (stdlib only). Contract: kit/PROGRAMS_CONTRACT.md.

Usage (run from the member project, or pass --root):
  programs.py inbox [--json]                  per hub in .kickoff/programs.json: open messages addressed to this
                                              member, its sub-programs or all, and hub goals linking this project
  programs.py write --to KEYS --type TYPE (--text TEXT | --text-file FILE) [--refs IDS] [--reply-to ID] [--hub PATH]
                                              create ONE new message file in the hub (from = this member's key)
  programs.py check                           doctor lines (WARN/OK/INFO); prints nothing without programs.json
  programs.py hub-init [--apply]              in a HUB folder (--root): add the missing hub files from
                                              templates/program-hub; never overwrites, never touches program.json
  programs.py validate-hub HUB                check a hub's program.json (exit 0 valid, 2 invalid, 1 not a hub)
  programs.py messages HUB [--json]           every message with its derived status, and the ignored files

Read only except `write`, which only ever creates a new file in <hub>/messages/, and `hub-init --apply` (hub side). It never edits program.json,
DECISIONS.md or REQUIREMENTS.md of a hub, nor any member's files. A missing hub or bad file is one warning line.
Exit codes: 0 ok, 1 error or refused, 2 invalid hub (validate-hub only).
"""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import programs_lib as pl  # noqa: E402


def _q(s):
    """A YAML scalar as PyYAML safe_dump writes it for these values: plain when safe, else single-quoted."""
    if re.match(r"^[A-Za-z][A-Za-z0-9._-]*$", s) and s not in _RESERVED:
        return s
    return "'" + s.replace("'", "''") + "'"


_RESERVED = {"true", "True", "TRUE", "false", "False", "FALSE", "yes", "Yes", "YES", "no", "No", "NO",
             "on", "On", "ON", "off", "Off", "OFF", "null", "Null", "NULL"}


def _yaml_list(key, items):
    return f"{key}: []\n" if not items else f"{key}:\n" + "".join(f"- {_q(x)}\n" for x in items)


def write_message(hub, sender, to, mtype, body, refs=None, reply_to="", now=None):
    """Create one NEW message file in <hub>/messages (exclusive create, never overwrites or edits).
    On a file name or id collision the time stamp moves on by one second. Returns {id, file}; raises ValueError."""
    if not pl.KEY_RE.match(sender or "") and sender != "you":
        raise ValueError("from must be a member key (lowercase letters, digits, -) or you")
    if mtype not in pl.TYPES:
        raise ValueError("type must be one of " + ", ".join(pl.TYPES))
    to = [t for t in (to or []) if isinstance(t, str)]
    if not to or not all(pl.KEY_RE.match(t) for t in to):
        raise ValueError("to must list member keys, sub-program keys or all")
    refs = list(refs or [])
    if not all(isinstance(r, str) and pl.ID_RE.match(r) for r in refs):
        raise ValueError("refs must be ids (letters, digits . _ -)")
    if mtype in ("answer", "close") and not reply_to:
        raise ValueError(f"an {mtype} needs reply_to")
    if reply_to and not pl.ID_RE.match(reply_to):
        raise ValueError("reply_to must be a message id")
    if not body or not body.strip() or len(body) > pl.MAX_BODY:
        raise ValueError(f"the message text must be 1 to {pl.MAX_BODY} characters")
    folder = Path(hub) / "messages"
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise ValueError("messages is a link or not a folder")
    folder.mkdir(exist_ok=True)
    used = {m["id"] for m in pl.read_messages(hub)["messages"]}
    t = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).replace(microsecond=0)
    for _ in range(120):
        stamp = t.strftime("%Y%m%dT%H%M%SZ")
        mid = f"MSG-{sender}-{stamp}"
        name = f"{t.strftime('%Y-%m-%dT%H%M%SZ')}-{sender}-to-{'-'.join(to)[:60]}.md"
        if mid not in used:
            text = ("---\n" f"id: {_q(mid)}\n" f"from: {_q(sender)}\n" + _yaml_list("to", to) + f"type: {mtype}\n"
                    + _yaml_list("refs", refs) + f"reply_to: {_q(reply_to) if reply_to else chr(39) * 2}\n"
                    "---\n" + body.strip() + "\n")
            try:
                with open(folder / name, "x", encoding="utf-8", newline="\n") as f:
                    f.write(text)
                return {"id": mid, "file": name}
            except FileExistsError:
                pass
        t += timedelta(seconds=1)
    raise ValueError("no free time stamp in the next two minutes")


def read_member_config(root):
    """(hubs, warning): hubs is [{path (resolved Path), raw, member}]; warning is one line or ''. Never raises."""
    f = Path(root) / pl.MEMBER_FILE
    if not f.is_file():
        return [], ""
    try:
        data = json.loads(f.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        return [], f".kickoff/programs.json is not readable JSON ({exc.__class__.__name__})"
    hubs = data.get("hubs") if isinstance(data, dict) else None
    if not isinstance(hubs, list):
        return [], '.kickoff/programs.json must be {"hubs": [{"path": ..., "member": ...}]}'
    out, bad = [], 0
    for h in hubs:
        if not (isinstance(h, dict) and pl._text(h.get("path")) and isinstance(h.get("member"), str) and pl.KEY_RE.match(h["member"])):
            bad += 1
            continue
        p = Path(h["path"])
        out.append({"path": p if p.is_absolute() else (Path(root) / p).resolve(), "raw": h["path"], "member": h["member"]})
    return out, (f".kickoff/programs.json: {bad} hub entr{'y' if bad == 1 else 'ies'} without a path or a valid member key" if bad else "")


def plan_ids(root):
    try:
        plan = json.loads((Path(root) / ".kickoff" / "plan.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    ids = set()
    for ph in plan.get("phases", []) if isinstance(plan, dict) else []:
        if isinstance(ph, dict):
            ids.add(ph.get("id"))
            ids |= {s.get("id") for s in ph.get("steps", []) if isinstance(s, dict)}
    return ids - {None}


def doctor_checks(root):
    """[(level, message)] for doctor: WARN per broken hub entry, OK per good one; [] without programs.json."""
    hubs, warn = read_member_config(root)
    out = [("WARN", warn)] if warn else []
    for h in hubs:
        state, data, errs = pl.read_hub(h["path"])
        if state == "missing":
            out.append(("WARN", f"program hub {h['raw']}: folder not found (.kickoff/programs.json)"))
        elif state == "not-hub":
            out.append(("WARN", f"program hub {h['raw']}: {errs[0]}"))
        elif h["member"] not in (data.get("members") if isinstance(data.get("members"), dict) else {}):
            out.append(("WARN", f"program hub {h['raw']}: member '{h['member']}' is not in its members"))
        elif state == "invalid":
            out.append(("INFO", f"program hub {h['raw']}: program.json has {len(errs)} problem(s) (programs.py validate-hub); first: {errs[0]}"))
        else:
            out.append(("OK", f"program hub {h['raw']}: member '{h['member']}'"))
    return out


HUB_TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "program-hub"


def hub_init(hub, apply, today=None):
    """Add what a hub folder is missing from templates/program-hub; never overwrites or edits an existing file
    except appending the hub rule to CLAUDE.md and 'messages' to tools/budgets.json skip_dirs. Returns [(action, path)]."""
    hub, today = Path(hub), today or datetime.now().strftime("%Y-%m-%d")
    if not HUB_TEMPLATE.is_dir():
        raise ValueError(f"template folder not found: {HUB_TEMPLATE} (run the plugin's copy of programs.py)")
    state, data, errs = pl.read_hub(hub)
    if state == "not-hub" and (hub / pl.HUB_FILE).exists():
        raise ValueError(f"{hub / pl.HUB_FILE} exists but {errs[0]}; not touching it")
    tpl = lambda n: (HUB_TEMPLATE / n).read_text(encoding="utf-8")  # noqa: E731
    todo = [("DECISIONS.md", lambda: tpl("DECISIONS.md").replace("updated: YYYY-MM-DD", f"updated: {today}")),
            ("REQUIREMENTS.md", lambda: tpl("REQUIREMENTS.md").replace("updated: YYYY-MM-DD", f"updated: {today}")),
            ("messages/.gitkeep", lambda: ""),
            ("prompts/README.md", lambda: tpl("prompts-README.md").replace("<DATE>", today))]
    for s in (data or {}).get("subprograms", []) if state in ("ok", "invalid") else []:
        if isinstance(s, dict) and isinstance(s.get("key"), str) and pl.KEY_RE.match(s["key"]):
            fill = {"<NAME>": str(s.get("name", s["key"])), "<KEY>": s["key"], "<PREFIX>": str(s.get("prefix", "")), "<DATE>": today}
            todo.append((f"programs/{s['key']}/README.md", lambda f=fill: _fill(tpl("subprogram-README.md"), f)))
    done = [] if state != "missing" else [("create folder", str(hub))]
    for rel, make in todo:
        if not (hub / rel).exists():
            done.append(("create", rel))
            if apply:
                (hub / rel).parent.mkdir(parents=True, exist_ok=True)
                with open(hub / rel, "x", encoding="utf-8", newline="\n") as f:
                    f.write(make())
    rule = tpl("CLAUDE.hub.md").strip()
    cm = hub / "CLAUDE.md"
    if cm.exists() and "Program hub:" not in cm.read_text(encoding="utf-8"):
        done.append(("append the hub rule to", "CLAUDE.md"))
        if apply:
            with open(cm, "a", encoding="utf-8", newline="\n") as f:
                f.write(("" if cm.read_text(encoding="utf-8").endswith("\n") else "\n") + rule + "\n")
    bj = hub / "tools" / "budgets.json"
    if bj.exists():
        cfg = json.loads(bj.read_text(encoding="utf-8"))
        if "messages" not in cfg.get("skip_dirs", []):
            done.append(("add 'messages' to skip_dirs in", "tools/budgets.json"))
            if apply:
                cfg["skip_dirs"] = cfg.get("skip_dirs", []) + ["messages"]
                bj.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    if state == "missing" or not (hub / pl.HUB_FILE).exists():
        done.append(("INFO", "no program.json yet: the DevHarbor setup prompt writes it; run hub-init again for programs/<sub>/"))
    return done


def _fill(text, values):
    for k, v in values.items():
        text = text.replace(k, v)
    return text


def _split(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def inbox(root):
    """[{hub, member, warning, subprograms, messages: [open, addressed], goals: [{id, name, owner, target, items}]}]."""
    hubs, warn = read_member_config(root)
    out = [{"hub": None, "warning": warn}] if warn else []
    ids = plan_ids(root)
    for h in hubs:
        entry = {"hub": h["raw"], "member": h["member"], "warning": "", "subprograms": [], "messages": [], "goals": []}
        out.append(entry)
        state, data, errs = pl.read_hub(h["path"])
        if state != "ok":
            entry["warning"] = f"hub {h['raw']}: " + (errs[0] if state != "invalid" else
                                                      f"program.json has {len(errs)} problem(s), first: {errs[0]}")
            continue
        if h["member"] not in data.get("members", {}):
            entry["warning"] = f"hub {h['raw']}: member '{h['member']}' is not in its members"
            continue
        subs = pl.subprograms_of(data, h["member"])
        entry["subprograms"] = subs
        got = pl.read_messages(h["path"])
        entry["messages"] = [{k: m[k] for k in ("id", "from", "to", "type", "refs", "file", "body")}
                             for m in got["messages"] if m["status"] == "open" and pl.addressed_to(m, h["member"], subs)]
        entry["ignored_files"] = len(got["problems"])
        for g in data.get("goals", []):
            items = [ln.split(":", 1)[1] for ln in g.get("links", []) if ln.split(":", 1)[0] == h["member"]]
            if items:
                entry["goals"].append({"id": g["id"], "name": g["name"], "owner": g["owner"], "target": g.get("target") or "",
                                       "items": [{"id": i, "in_plan": None if ids is None else i in ids} for i in items]})
    return out


def print_inbox(rows):
    if not rows:
        return
    print("Program inbox")
    for r in rows:
        if r.get("hub") is None or r["warning"]:
            print(f"  WARN {r['warning']}")
            continue
        scope = ", ".join([r["member"], *r["subprograms"], "all"])
        print(f"  {r['hub']} (as {r['member']}; to {scope}): {len(r['messages'])} open")
        for m in r["messages"]:
            first = (m["body"].splitlines() or [""])[0][:90]
            print(f"    {m['type']:<8} {m['id']} from {m['from']}" + (f" refs {', '.join(m['refs'])}" if m["refs"] else "") + f": {first}")
        for g in r["goals"]:
            items = ", ".join(i["id"] + ("" if i["in_plan"] in (True, None) else " (not in plan.json)") for i in g["items"])
            print(f"    goal {g['id']} {g['name']} ({g['owner']}" + (f", target {g['target']}" if g["target"] else "") + f"): {items}")
        if r.get("ignored_files"):
            print(f"    INFO {r['ignored_files']} message file(s) ignored (run programs.py messages HUB)")


def pick_hub(root, want):
    hubs, warn = read_member_config(root)
    if not hubs:
        raise ValueError(warn or "no .kickoff/programs.json in this project (the DevHarbor join prompt creates it)")
    if want:
        hit = [h for h in hubs if h["raw"] == want or h["path"] == Path(want).resolve()]
        if not hit:
            raise ValueError(f"{want} is not a hub in .kickoff/programs.json")
        return hit[0]
    if len(hubs) > 1:
        raise ValueError("this project is in several hubs; pass --hub PATH")
    return hubs[0]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="programs.py", description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".", help="member project root (default: current folder)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("inbox")
    s.add_argument("--json", action="store_true")
    s = sub.add_parser("write")
    s.add_argument("--hub")
    s.add_argument("--to", required=True, help="comma separated member keys, sub-program keys or all")
    s.add_argument("--type", required=True, choices=pl.TYPES)
    s.add_argument("--refs", default="")
    s.add_argument("--reply-to", default="")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--text")
    g.add_argument("--text-file")
    sub.add_parser("check")
    s = sub.add_parser("hub-init")
    s.add_argument("--apply", action="store_true")
    s = sub.add_parser("validate-hub")
    s.add_argument("hub")
    s = sub.add_parser("messages")
    s.add_argument("hub")
    s.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    try:
        if a.cmd == "inbox":
            rows = inbox(root)
            print(json.dumps(rows, indent=2)) if a.json else print_inbox(rows)
        elif a.cmd == "check":
            for lvl, msg in doctor_checks(root):
                print(f"{lvl:<4} {msg}")
        elif a.cmd == "hub-init":
            for act, what in hub_init(root, a.apply):
                print(f"{act} {what}" if act == "INFO" or a.apply else f"would {act} {what}")
            if not a.apply:
                print("(dry run; add --apply to write)")
        elif a.cmd == "write":
            h = pick_hub(root, a.hub)
            state, data, errs = pl.read_hub(h["path"])
            if state == "missing" or state == "not-hub":
                raise ValueError(f"hub {h['raw']}: {errs[0]}")
            if h["member"] not in (data.get("members") if isinstance(data.get("members"), dict) else {}):
                raise ValueError(f"member '{h['member']}' is not in the hub's members")
            body = a.text if a.text is not None else Path(a.text_file).read_text(encoding="utf-8-sig")
            r = write_message(h["path"], h["member"], _split(a.to), a.type, body, _split(a.refs), a.reply_to)
            print(f"wrote {r['id']} -> {Path(h['raw']) / 'messages' / r['file']}")
        elif a.cmd == "validate-hub":
            state, _data, errs = pl.read_hub(Path(a.hub))
            if state == "ok":
                print("OK hub is valid")
            else:
                print(("INVALID " if state == "invalid" else "NOT A HUB ") + "; ".join(errs))
                return 2 if state == "invalid" else 1
        elif a.cmd == "messages":
            got = pl.read_messages(Path(a.hub))
            if a.json:
                print(json.dumps(got, indent=2))
            else:
                for m in got["messages"]:
                    print(f"{m['status']:<8} {m['type']:<8} {m['id']} {m['file']}")
                for p in got["problems"]:
                    print(f"ignored  {p['file']}: {'; '.join(p['errors'])}")
    except (ValueError, OSError) as e:
        print(f"programs.py: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")  # a piped output is cp1252 on Windows
    sys.exit(main())
