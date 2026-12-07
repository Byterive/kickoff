"""Program hub reading (hub program.json, messages) for programs.py (stdlib only). Contract: kit/PROGRAMS_CONTRACT.md.

The rules mirror DevHarbor's reader (src/devharbor/parsers/hub.py and messages.py) and writer (hubwrite.py) so both
tools give the same verdicts on kit/tests/programs/. Members only ever ADD message files; nothing here edits a hub's
program.json, DECISIONS.md or REQUIREMENTS.md.
"""
import json
import re
from datetime import date
from pathlib import Path

KIND = "devharbor-hub"
HUB_FILE = "program.json"
MEMBER_FILE = Path(".kickoff") / "programs.json"
MAX_BYTES = 2_000_000
MSG_MAX_BYTES = 1_000_000
MAX_FILES = 2000
MAX_BODY = 20_000
TYPES = ("request", "decision", "answer", "fyi", "close")
KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
PREFIX_RE = re.compile(r"^[A-Z][A-Z0-9]*$")
LINK_RE = re.compile(r"^([a-z0-9][a-z0-9-]*):([A-Za-z0-9][A-Za-z0-9._-]*)$")
_FM = re.compile(r"\A﻿?---[ \t]*\r?\n(.*?)\r?\n(?:---|\.\.\.)[ \t]*(?:\r?\n|\Z)", re.S)


# ---------- hub program.json ----------
def _is_date(v):
    if not isinstance(v, str) or not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
        return False
    try:
        date.fromisoformat(v)
        return True
    except ValueError:
        return False


def _text(v):
    return isinstance(v, str) and v.strip() != ""


def validate_hub(d):
    """Problems with a hub file; empty means valid. Unknown keys are allowed (and kept by writers)."""
    if not isinstance(d, dict):
        return ["top level must be an object"]
    errs, keys, prefixes = [], set(), set()
    if d.get("schema") != 1:
        errs.append("schema must be 1")

    def unit(u, where):
        if not isinstance(u, dict):
            errs.append(f"{where} must be an object")
            return None
        k = u.get("key")
        if not (isinstance(k, str) and KEY_RE.match(k)):
            errs.append(f"{where}.key must be lowercase letters, digits or -")
        elif k in keys:
            errs.append(f"{where}.key '{k}' is used twice")
        else:
            keys.add(k)
        if not _text(u.get("name")):
            errs.append(f"{where}.name is missing")
        p = u.get("prefix")
        if not (isinstance(p, str) and PREFIX_RE.match(p)):
            errs.append(f"{where}.prefix must be capital letters and digits")
        elif p in prefixes:
            errs.append(f"{where}.prefix '{p}' is used twice")
        else:
            prefixes.add(p)
        return k

    prog_key = unit(d.get("program"), "program")
    members = d.get("members", {})
    if not isinstance(members, dict):
        errs.append("members must be an object of member key -> {path, role}")
        members = {}
    for mk, m in members.items():
        if not KEY_RE.match(mk):
            errs.append(f"member key '{mk}' must be lowercase letters, digits or -")
        if not isinstance(m, dict) or not _text(m.get("path")):
            errs.append(f"members.{mk}.path is missing")
        elif "role" in m and not isinstance(m["role"], str):
            errs.append(f"members.{mk}.role must be text")
    subs, sub_keys = d.get("subprograms", []), set()
    if not isinstance(subs, list):
        errs.append("subprograms must be a list")
        subs = []
    for i, s in enumerate(subs):
        k = unit(s, f"subprograms[{i}]")
        if k:
            sub_keys.add(k)
        if isinstance(s, dict):
            if "subprograms" in s:
                errs.append(f"subprograms[{i}] has its own subprograms; only two levels are allowed")
            ms = s.get("members", [])
            if not isinstance(ms, list) or not all(isinstance(x, str) for x in ms):
                errs.append(f"subprograms[{i}].members must be a list of member keys")
            else:
                errs += [f"subprograms[{i}].members: '{x}' is not in members" for x in ms if x not in members]
    goals = d.get("goals", [])
    if not isinstance(goals, list):
        errs.append("goals must be a list")
        goals = []
    ids, owner_of = set(), {}
    for i, g in enumerate(goals):
        w = f"goals[{i}]"
        if not isinstance(g, dict):
            errs.append(f"{w} must be an object")
            continue
        gid = g.get("id")
        if not (isinstance(gid, str) and ID_RE.match(gid)):
            errs.append(f"{w}.id is missing or has characters other than letters, digits . _ -")
        elif gid in ids:
            errs.append(f"{w}.id '{gid}' is used twice")
        else:
            ids.add(gid)
            owner_of[gid] = g.get("owner")
        if not _text(g.get("name")):
            errs.append(f"{w}.name is missing")
        if g.get("owner") not in ({prog_key} | sub_keys) - {None}:
            errs.append(f"{w}.owner must be the program key or a subprogram key")
        if g.get("target") not in (None, "") and not _is_date(g.get("target")):
            errs.append(f"{w}.target must be a date YYYY-MM-DD or empty")
        links = g.get("links", [])
        if not isinstance(links, list):
            errs.append(f"{w}.links must be a list")
        else:
            for ln in links:
                m = LINK_RE.match(ln) if isinstance(ln, str) else None
                if not m:
                    errs.append(f"{w}.links: '{ln}' must look like member:step-id")
                elif m.group(1) not in members:
                    errs.append(f"{w}.links: member '{m.group(1)}' is not in members")
        ms = g.get("milestones", [])
        if not isinstance(ms, list):
            errs.append(f"{w}.milestones must be a list")
            ms = []
        for j, x in enumerate(ms):
            if not isinstance(x, dict) or not (isinstance(x.get("id"), str) and ID_RE.match(x["id"])):
                errs.append(f"{w}.milestones[{j}].id is missing")
                continue
            if x["id"] in ids:
                errs.append(f"{w}.milestones[{j}].id '{x['id']}' is used twice")
            ids.add(x["id"])
            if not _text(x.get("name")):
                errs.append(f"{w}.milestones[{j}].name is missing")
            if x.get("date") not in (None, "") and not _is_date(x.get("date")):
                errs.append(f"{w}.milestones[{j}].date must be a date or empty")
            if not isinstance(x.get("done", False), bool):
                errs.append(f"{w}.milestones[{j}].done must be true or false")
    for i, g in enumerate(goals):  # children: a program goal may group sub-program goals (two levels)
        if not isinstance(g, dict):
            continue
        ch = g.get("children", [])
        if not isinstance(ch, list):
            errs.append(f"goals[{i}].children must be a list")
            continue
        if ch and g.get("owner") != prog_key:
            errs.append(f"goals[{i}].children: only program goals can have children")
        for c in ch:
            if c not in owner_of:
                errs.append(f"goals[{i}].children: '{c}' is not a goal id")
            elif owner_of[c] == prog_key:
                errs.append(f"goals[{i}].children: '{c}' must be a subprogram goal")
    return errs


def read_hub(hub):
    """(state, data, errors): state 'missing' (no folder), 'not-hub' (no readable devharbor-hub program.json),
    'invalid' (a hub with errors) or 'ok'. data is the parsed dict for 'invalid' and 'ok'. Never raises."""
    hub = Path(hub)
    if not hub.is_dir():
        return "missing", None, [f"hub folder not found: {hub}"]
    path = hub / HUB_FILE
    try:
        if not path.is_file() or path.is_symlink():
            return "not-hub", None, ["no program.json"]
        if path.stat().st_size > MAX_BYTES:
            return "not-hub", None, ["program.json is too large"]
        data = json.loads(path.read_bytes().decode("utf-8-sig"))
    except (OSError, ValueError, UnicodeDecodeError):
        return "not-hub", None, ["program.json is not readable JSON"]
    if not isinstance(data, dict) or data.get("kind") != KIND:
        return "not-hub", None, [f'program.json is not a hub (kind is not "{KIND}")']
    errs = validate_hub(data)
    return ("invalid" if errs else "ok"), data, errs


# ---------- messages ----------
def _scalar(s):
    s = s.strip()
    if s[:1] in ("'", '"'):
        q = s[0]
        if len(s) < 2 or s[-1] != q:
            raise ValueError("unclosed quote")
        inner = s[1:-1]
        return inner.replace("''", "'") if q == "'" else json.loads(s)
    s = re.sub(r"\s+#.*$", "", s)
    if s in ("", "~", "null", "Null", "NULL"):
        return None
    if s in ("true", "True", "TRUE", "yes", "Yes", "YES", "on", "On", "ON"):
        return True
    if s in ("false", "False", "FALSE", "no", "No", "NO", "off", "Off", "OFF"):
        return False
    if re.match(r"^[-+]?\d+$", s):
        return int(s)
    if s[:1] in "{&*!|>%@`":
        raise ValueError("unsupported YAML")
    return s


def _flow(s):
    inner = s.strip()[1:-1].strip()
    return [] if not inner else [_scalar(p) for p in inner.split(",")]


def parse_front_matter(block):
    """The YAML subset messages use: `key: scalar`, `key: [a, b]`, `key:` + `- item` lines, quotes, comments.
    Returns a dict, or None when the block is outside the subset (treated as no front matter)."""
    out, key = {}, None
    try:
        for raw in block.splitlines():
            line = raw.rstrip()
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            item = re.match(r"^\s*-\s+(.*)$", line) or re.match(r"^\s*-$", line)
            if item:
                if key is None or not (out[key] is None or isinstance(out[key], list)):
                    return None
                out[key] = (out[key] or []) + [_scalar(item.group(1)) if item.groups() else None]
                continue
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):(?:\s+(.*)|)$", line)
            if not m or line[:1].isspace():
                return None
            key, val = m.group(1), (m.group(2) or "").strip()
            out[key] = _flow(val) if val.startswith("[") and val.endswith("]") else _scalar(val)
    except ValueError:
        return None
    return out


def _list(v):
    if v in (None, ""):
        return []
    if isinstance(v, str):
        return [v]
    if isinstance(v, list) and all(isinstance(x, (str, int)) and not isinstance(x, bool) for x in v):
        return [str(x) for x in v]
    raise ValueError("must be a name or a list of names")


def _one(path):
    try:
        if path.stat().st_size > MSG_MAX_BYTES:
            raise OSError
        text = path.read_bytes().decode("utf-8-sig", errors="replace")
    except OSError:
        return {"file": path.name, "errors": ["cannot read (missing, too large or unreadable)"]}
    m = _FM.match(text)
    fm = parse_front_matter(m.group(1)) if m else None
    if fm is None:
        return {"file": path.name, "errors": ["no front matter block (--- ... ---) at the top"]}
    body = text[m.end():].strip()
    msg = {"file": path.name, "id": str(fm.get("id") or ""), "from": str(fm.get("from") or ""),
           "type": str(fm.get("type") or ""), "reply_to": str(fm.get("reply_to") or ""),
           "body": body[:MAX_BODY], "truncated": len(body) > MAX_BODY}
    errs = []
    if not ID_RE.match(msg["id"]):
        errs.append("id is missing or has characters other than letters, digits . _ -")
    if not msg["from"]:
        errs.append("from is missing")
    if msg["type"] not in TYPES:
        errs.append("type must be one of " + ", ".join(TYPES))
    for key in ("to", "refs"):
        try:
            msg[key] = _list(fm.get(key))
        except ValueError as exc:
            msg[key] = []
            errs.append(f"{key} {exc}")
    if not msg["to"]:
        errs.append("to is missing")
    if msg["type"] in ("answer", "close") and not msg["reply_to"]:
        errs.append(f"an {msg['type']} needs reply_to")
    msg["errors"] = errs
    return msg


def read_messages(hub):
    """{messages: [valid, newest first, each with status], problems: [{file, errors}], capped: bool}.
    Status: request/decision open, answered once an answer names them, closed once a close does (closed wins);
    fyi/answer/close are info. Ignored files (problems) never change any status."""
    folder = Path(hub) / "messages"
    if not folder.is_dir() or folder.is_symlink():
        return {"messages": [], "problems": [], "capped": False}
    files = sorted((p for p in folder.glob("*.md") if p.is_file() and not p.is_symlink()), key=lambda p: p.name)
    capped = len(files) > MAX_FILES
    parsed = [_one(p) for p in files[-MAX_FILES:]]
    problems = [{"file": m["file"], "errors": m["errors"]} for m in parsed if m["errors"]]
    seen = {}
    for m in (m for m in parsed if not m["errors"]):
        if m["id"] in seen:
            problems.append({"file": m["file"], "errors": [f"id {m['id']} is also used by {seen[m['id']]['file']}"]})
        else:
            seen[m["id"]] = m
    msgs = list(seen.values())
    answered = {m["reply_to"] for m in msgs if m["type"] == "answer"}
    closed = {m["reply_to"] for m in msgs if m["type"] == "close"}
    for m in msgs:
        m["status"] = ("closed" if m["id"] in closed else "answered" if m["id"] in answered else
                       "open" if m["type"] in ("request", "decision") else "info")
    msgs.sort(key=lambda m: m["file"], reverse=True)
    return {"messages": msgs, "problems": problems, "capped": capped}


def subprograms_of(data, member):
    return [s["key"] for s in (data or {}).get("subprograms", []) if isinstance(s, dict) and member in (s.get("members") or [])]


def addressed_to(msg, member, subprograms):
    return bool({"all", member, *subprograms} & set(msg["to"]))
