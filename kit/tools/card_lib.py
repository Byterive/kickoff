"""Project card schema 1: the schema subset validator and the doctor rules (stdlib only).
Moved out of test_card.py so card.py (the generator) checks its own output with the same rules. Rules: kit/CARD_SCHEMA.md."""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
SCHEMA = json.loads((KIT / "card.schema.json").read_text(encoding="utf-8"))
MAX_BYTES, MAX_DEPTH, TEXT_CAP, NAME_CAP = 65536, 4, 300, 80
CAPS = {"next": 3, "blockers": 10, "questions": 20}
ISO = "%Y-%m-%dT%H:%M:%SZ"


def _ecma(pattern):
    """JSON Schema patterns are ECMA regexes: a final `$` means the end of the text only. Python's `$` also matches before a final newline."""
    return pattern[:-1] + r"\Z" if pattern.endswith("$") and not pattern.endswith("\\$") else pattern


# ---- JSON Schema subset (only the keywords card.schema.json uses) ----
def validate(v, s, root=SCHEMA, path="$"):
    """Return a list of (keyword, path)."""
    errs = []
    if "$ref" in s:
        node = root
        for part in s["$ref"][2:].split("/"):
            node = node[part]
        return validate(v, node, root, path)
    t = s.get("type")
    if t:
        okt = {"object": isinstance(v, dict), "array": isinstance(v, list), "string": isinstance(v, str),
               "integer": isinstance(v, int) and not isinstance(v, bool)}[t]
        if not okt:
            return [("type", path)]
    if "const" in s and (v != s["const"] or type(v) is not type(s["const"])):
        errs.append(("const", path))
    if "enum" in s and v not in s["enum"]:
        errs.append(("enum", path))
    if isinstance(v, str):
        if "pattern" in s and not re.search(_ecma(s["pattern"]), v):
            errs.append(("pattern", path))
        if "minLength" in s and len(v) < s["minLength"]:
            errs.append(("minLength", path))
        if "maxLength" in s and len(v) > s["maxLength"]:
            errs.append(("maxLength", path))
    if isinstance(v, list):
        if "maxItems" in s and len(v) > s["maxItems"]:
            errs.append(("maxItems", path))
        if "items" in s:
            for i, x in enumerate(v):
                errs += validate(x, s["items"], root, f"{path}[{i}]")
    if isinstance(v, dict):
        errs += [("required", f"{path}.{k}") for k in s.get("required", []) if k not in v]
        for k, sub in s.get("properties", {}).items():
            if k in v:
                errs += validate(v[k], sub, root, f"{path}.{k}")
        for part in s.get("allOf", []):
            errs += validate(v, part, root, path)
        if "if" in s and not validate(v, s["if"], root, path):
            errs += validate(v, s.get("then", {}), root, path)
        if "not" in s and not validate(v, s["not"], root, path):
            errs.append(("not", path))
    return errs


# ---- parsing helpers ----
class Dup(Exception):
    pass


def _pairs(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise Dup()
    return dict(pairs)


def parse(raw):
    """Return (data, problem code or None). BOM, bad UTF-8, bad JSON, duplicate keys and non-objects are 'bad-json'."""
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs)
    except (UnicodeDecodeError, ValueError, Dup, RecursionError):
        return None, "bad-json"
    return (data, None) if isinstance(data, dict) else (None, "bad-json")


def depth(v):
    if isinstance(v, dict):
        return 1 + max([depth(x) for x in v.values()] + [0])
    if isinstance(v, list):
        return 1 + max([depth(x) for x in v] + [0])
    return 0


def strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for k, x in v.items():
            yield k
            yield from strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from strings(x)


def when(s):
    try:
        return datetime.strptime(s, ISO).replace(tzinfo=timezone.utc) if isinstance(s, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", s) else None
    except ValueError:
        return None


# ---- privacy patterns (CARD_SCHEMA.md section 6) ----
PATH_START = re.compile(r"^(?:[/\\]|~(?:[/\\]|$))")
PATH_ANY = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]|\\\\[^\\\s]+\\|(?<![A-Za-z0-9])file:[/\\]|(?:^|[\s\\/])\.\.[\\/]|[\\/]\.\.(?:\s|$)|^\.\.$", re.I)
SECRET = re.compile(r"[^\s@/]+@[^\s@/]+\.[A-Za-z]{2,}|[A-Za-z][A-Za-z0-9+.-]*://[^\s/@]+:[^\s/@]*@|(?<![a-z0-9])(?:key|token|secret|password)\s*=|[A-Za-z0-9+/]{32,}", re.I)
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def has_path(s):
    return bool(PATH_START.search(s) or PATH_ANY.search(s))


def doctor(raw, now=None, blocklist=()):
    """Set of rule names the card breaks (empty = passes)."""
    if len(raw) > MAX_BYTES:
        return {"too-large"}
    d, bad = parse(raw)
    if bad:
        return {bad}
    if depth(d) > MAX_DEPTH:
        return {"too-deep"}
    if d.get("kind") != "kickoff-card":
        return {"wrong-kind"}
    sv = d.get("schema")
    if not isinstance(sv, int) or isinstance(sv, bool) or sv < 1:
        return {"schema-missing"}
    if sv > 1:
        return {"schema-newer"}
    rules = {"over-cap" if k in ("maxItems", "maxLength") else "invalid" for k, _ in validate(d, SCHEMA)}
    repo = d.get("repo")
    for q in d.get("questions", []) if isinstance(d.get("questions"), list) else []:
        qid = q.get("id") if isinstance(q, dict) else None
        if isinstance(qid, str) and isinstance(repo, str) and ":" in qid and qid.split(":", 1)[0] != repo:
            rules.add("repo-mismatch")
    for s in strings(d):
        if has_path(s):
            rules.add("path")
        if SECRET.search(s):
            rules.add("secret")
        if CONTROL.search(s):
            rules.add("control-char")
        if any(t.lower() in s.lower() for t in blocklist):
            rules.add("blocklist")
    g = when(d.get("generated_at"))
    if isinstance(d.get("generated_at"), str) and g is None:
        rules.add("invalid")  # matches the pattern or not, but is not a real date and time
    if g and g > (now or datetime.now(timezone.utc)) + timedelta(hours=24):
        rules.add("future")
    return rules


# ---- reference reader (CARD_SCHEMA.md section 7) ----
def squash(s, n):
    return re.sub(r"\s+", " ", s).strip()[:n]


def reader(raw, last_commit=None):
    """Result for one card: outcome, warning codes, stale, kept counts. Never raises."""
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
    if sv > 1:
        return {"outcome": "ignored", "warnings": ["schema-newer"]}
    props = SCHEMA["properties"]
    for k in ("generated_at", "generator", "repo", "state"):
        if k not in d or validate(d[k], props[k]) or (k == "generated_at" and when(d[k]) is None):
            return {"outcome": "ignored", "warnings": ["bad-value"]}
    warns, kept, texts, phase_name = [], {}, [], None
    if "phase" in d:
        p = d["phase"]
        if isinstance(p, dict) and isinstance(p.get("name"), str):
            p = dict(p, name=squash(p["name"], NAME_CAP))
        if validate(p, props["phase"]):
            warns.append("bad-value")
        else:
            texts.append(p["name"])
            phase_name = p["name"]
    for sec in ("next", "blockers", "questions"):
        if sec not in d:
            continue
        lst = d[sec]
        if not isinstance(lst, list):
            warns.append("bad-value")
            continue
        if len(lst) > CAPS[sec]:
            lst = lst[:CAPS[sec]]
            warns.append("cut-list")
        good = []
        for e in lst:
            if isinstance(e, dict) and isinstance(e.get("text"), str):
                e = dict(e, text=squash(e["text"], TEXT_CAP))
            if validate(e, props[sec]["items"], SCHEMA):
                warns.append("bad-value")
            elif sec == "questions" and e["id"].split(":", 1)[0] != d["repo"]:
                warns.append("foreign-question")
            else:
                good.append(e)
                texts.append(e["text"])
        kept[sec] = good
    if any(has_path(t) for t in texts):
        warns.append("path-in-text")
    g, lc = when(d["generated_at"]), when(last_commit)
    stale = None if lc is None else (lc - g) > timedelta(hours=24)
    return {"outcome": "parsed", "warnings": sorted(warns), "stale": stale, "flags": [],
            "next": len(kept.get("next", [])), "blockers": len(kept.get("blockers", [])), "questions": len(kept.get("questions", [])),
            "_kept": kept, "_repo": d["repo"], "_phase": phase_name}


def plan_ids(folder):
    """Phase and step ids of the folder's plan.json, or None when it cannot be read (the plan file may come from an untrusted sibling)."""
    try:
        with (folder / ".kickoff" / "plan.json").open("rb") as f:
            raw = f.read(1048577)
        plan = json.loads(raw.decode("utf-8")) if len(raw) <= 1048576 else None
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(plan, dict) or not isinstance(plan.get("phases", []), list):
        return None
    ids = set()
    for ph in plan.get("phases", []):
        if not isinstance(ph, dict):
            continue
        for node in [ph] + [x for x in (ph.get("steps") if isinstance(ph.get("steps"), list) else []) if isinstance(x, dict)]:
            if isinstance(node.get("id"), str):
                ids.add(node["id"])
    return ids


def scan_folders(entries, read=None):
    """entries: [(label, folder, raw card bytes, last commit ISO time or None)]. Return ({label: (result, folder)}, resolve) with
    duplicate repo names flagged `repo-name-used-twice`; `read` replaces the schema 1 reader (card2_lib.reader reads both schemas); resolve(ref, kind) gives resolved, broken, unchecked, ambiguous or unknown-repo."""
    cards = {}
    for label, folder, raw, last_commit in entries:
        cards[label] = ((read or reader)(raw, last_commit), folder)
    by_repo = {}
    for label, (r, _) in cards.items():
        if r["outcome"] == "parsed":
            by_repo.setdefault(r["_repo"], []).append(label)
    for label in (x for v in by_repo.values() if len(v) > 1 for x in v):
        cards[label][0]["flags"].append("repo-name-used-twice")

    def resolve(ref, kind):
        repo = ref.split(":", 1)[0]
        hits = by_repo.get(repo, [])
        if not hits:
            return "unknown-repo"
        if len(hits) > 1:
            return "ambiguous"
        res, folder = cards[hits[0]]
        if kind == "question":
            return "resolved" if any(q["id"] == ref for q in res["_kept"].get("questions", [])) else "broken"
        ids = plan_ids(folder)
        return "unchecked" if ids is None else ("resolved" if ref.split(":", 1)[1] in ids else "broken")

    return cards, resolve
