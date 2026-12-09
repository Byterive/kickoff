"""Project card schema 2: doctor and reference reader (stdlib only). Rules: kit/CARD_SCHEMA_2.md; patterns below.
Schema 1 cards go to card_lib unchanged; only a schema 2 card is judged here."""
import json
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import card_lib as c1
from card_lib import MAX_BYTES, MAX_DEPTH, TEXT_CAP, NAME_CAP, parse, depth, strings, when, squash, validate, has_path, SECRET, CONTROL

KIT = Path(__file__).resolve().parent.parent
SCHEMA2 = json.loads((KIT / "card.schema2.json").read_text(encoding="utf-8"))
CAPS2 = {"next": 3, "blockers": 10, "questions": 20, "owner_actions": 10, "deadlines": 10}
SECTIONS = ("next", "blockers", "questions", "owner_actions", "deadlines")

# ---- wider privacy patterns (section 6 of kit/CARD_SCHEMA_2.md) ----
PATH2 = [re.compile(p, re.I) for p in (
    r"""(?:^|[\s("'=])~[/\\]""",                                                                   # P1 tilde path after text
    r"""(?:^|[\s("'=])~?/[A-Za-z0-9._-]+/""",                                                      # P2 root-style path after text
    r"(?<![\w/.-])(?:[\w.-]+[/\\])+[\w.-]+\.[A-Za-z][A-Za-z0-9]{0,4}\b",                           # P3 relative path with a file name
    r"(?<!\w)\.env(?:\.\w+)?\b|\bid_(?:rsa|ed25519|ecdsa)\b|\b[\w.-]+\.(?:pem|p12|pfx)\b",         # P4 secret file names
)]
SECRET2 = [re.compile(p, re.I) for p in (
    r"(?<![a-z0-9])(?:password|passwd|pwd|secret|token|api[_-]?key|apikey)\s*[:=]\s*(?=\S*[\d!@#$%^&*_+/-])\S{4,}",  # S1
    r"\bAKIA[0-9A-Z]{16}\b|\bgh[pousr]_[A-Za-z0-9]{20,}|\bsk-[A-Za-z0-9_-]{16,}|\bxox[baprs]-[A-Za-z0-9-]{10,}"
    r"|\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{2,}\.|-----BEGIN [A-Z ]*PRIVATE KEY-----|\bBearer\s+[A-Za-z0-9._~+/=-]{8,}",  # S2
)]


def has_path2(s):
    return has_path(s) or any(p.search(s) for p in PATH2)


def has_secret2(s):
    return bool(SECRET.search(s)) or any(p.search(s) for p in SECRET2)


def real_date(s):
    try:
        return isinstance(s, str) and bool(re.fullmatch(r"\d{4}-\d\d-\d\d", s)) and bool(date.fromisoformat(s))
    except ValueError:
        return False


def _dates(d):
    out = [e.get("since") for sec in ("blockers", "questions", "owner_actions") for e in d.get(sec, []) if isinstance(e, dict) and "since" in e]
    return out + [e.get("date") for e in d.get("deadlines", []) if isinstance(e, dict)]


def doctor(raw, now=None, blocklist=()):
    """Rule names a card breaks. A schema 1 card goes to the schema 1 doctor; schema 2 uses the wider patterns."""
    if len(raw) > MAX_BYTES:
        return {"too-large"}
    d, bad = parse(raw)
    if bad:
        return {bad}
    if c1.depth(d) > MAX_DEPTH:
        return {"too-deep"}
    if d.get("kind") != "kickoff-card":
        return {"wrong-kind"}
    sv = d.get("schema")
    if not isinstance(sv, int) or isinstance(sv, bool) or sv < 1:
        return {"schema-missing"}
    if sv == 1:
        return c1.doctor(raw, now, blocklist)
    if sv > 2:
        return {"schema-newer"}
    rules = {"over-cap" if k in ("maxItems", "maxLength") else "invalid" for k, _ in validate(d, SCHEMA2, SCHEMA2)}
    if any(not real_date(x) for x in _dates(d)):
        rules.add("invalid")
    repo = d.get("repo")
    for q in d.get("questions", []) if isinstance(d.get("questions"), list) else []:
        qid = q.get("id") if isinstance(q, dict) else None
        if isinstance(qid, str) and isinstance(repo, str) and ":" in qid and qid.split(":", 1)[0] != repo:
            rules.add("repo-mismatch")
    for s in strings(d):
        if has_path2(s):
            rules.add("path")
        if has_secret2(s):
            rules.add("secret")
        if CONTROL.search(s):
            rules.add("control-char")
        if any(t.lower() in s.lower() for t in blocklist):
            rules.add("blocklist")
    g = when(d.get("generated_at"))
    if isinstance(d.get("generated_at"), str) and g is None:
        rules.add("invalid")
    if g and g > (now or datetime.now(timezone.utc)) + timedelta(hours=24):
        rules.add("future")
    return rules


def reader(raw, last_commit=None):
    """Reference reader result for one card; schema 1 goes to card_lib.reader (and is told so by its counts only). Never raises."""
    if len(raw) > MAX_BYTES:
        return {"outcome": "ignored", "warnings": ["too-large"]}
    d, bad = parse(raw)
    if bad:
        return {"outcome": "ignored", "warnings": [bad]}
    if depth(d) > MAX_DEPTH:
        return {"outcome": "ignored", "warnings": ["too-deep"]}
    if d.get("kind") != "kickoff-card":
        return {"outcome": "ignored", "warnings": []}
    sv = d.get("schema")
    if not isinstance(sv, int) or isinstance(sv, bool) or sv < 1:
        return {"outcome": "ignored", "warnings": ["schema-missing"]}
    if sv == 1:
        r = c1.reader(raw, last_commit)
        if r["outcome"] == "parsed":
            r.update(owner_actions=0, deadlines=0)
        return r
    if sv > 2:
        return {"outcome": "ignored", "warnings": ["schema-newer"]}
    props = SCHEMA2["properties"]
    for k in ("generated_at", "generator", "repo", "state"):
        if k not in d or validate(d[k], props[k], SCHEMA2) or (k == "generated_at" and when(d[k]) is None):
            return {"outcome": "ignored", "warnings": ["bad-value"]}
    warns, kept, texts, phase_name = [], {}, [], None
    if "phase" in d:
        p = d["phase"]
        if isinstance(p, dict) and isinstance(p.get("name"), str):
            p = dict(p, name=squash(p["name"], NAME_CAP))
        if validate(p, props["phase"], SCHEMA2):
            warns.append("bad-value")
        else:
            texts.append(p["name"])
            phase_name = p["name"]
    for sec in SECTIONS:
        if sec not in d:
            continue
        lst = d[sec]
        if not isinstance(lst, list):
            warns.append("bad-value")
            continue
        if len(lst) > CAPS2[sec]:
            lst = lst[:CAPS2[sec]]
            warns.append("cut-list")
        good = []
        for e in lst:
            if isinstance(e, dict) and isinstance(e.get("text"), str):
                e = dict(e, text=squash(e["text"], TEXT_CAP))
            if isinstance(e, dict) and sec in ("blockers", "questions", "owner_actions") and "since" in e and not real_date(e["since"]):
                e = {k: v for k, v in e.items() if k != "since"}  # a wrong optional since drops that key only
                warns.append("bad-value")
            if validate(e, props[sec]["items"], SCHEMA2) or (sec == "deadlines" and not real_date(e.get("date"))):
                warns.append("bad-value")
            elif sec == "questions" and e["id"].split(":", 1)[0] != d["repo"]:
                warns.append("foreign-question")
            else:
                good.append(e)
                texts.append(e["text"])
        kept[sec] = good
    if any(has_path2(t) for t in texts):
        warns.append("path-in-text")
    g, lc = when(d["generated_at"]), when(last_commit)
    stale = None if lc is None else (lc - g) > timedelta(hours=24)
    res = {"outcome": "parsed", "warnings": sorted(warns), "stale": stale, "flags": []}
    for sec in SECTIONS:
        res[sec] = len(kept.get(sec, []))
    res.update(_kept=kept, _repo=d["repo"], _phase=phase_name)
    return res
