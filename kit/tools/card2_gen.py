"""Card schema 2 generator part (opt-in; kit/CARD_SCHEMA_2.md section 4). Stdlib only.
Takes the schema 1 card that card.py built and adds `since`, `owner_actions` and `deadlines`, then leaves out any entry whose text
breaks a schema 2 privacy rule, with one WARN per entry naming the section, the rule and the source file and line, never the text."""
import re
import shutil
import subprocess

import card2_lib
import card_lib

OWNER_MARK = re.compile(r"^\s*\*\*Waiting on you:\*\*\s*$", re.I)
OWNER_LINE = re.compile(r"^\s*(?:[-*]\s*|\d+[.)]\s*)?(decide|test|approve):\s*(.+?)\s*(?:\(since (\d{4}-\d\d-\d\d)\))?\s*$", re.I)
Q_LINE = re.compile(r"^\s*(?:[-*]\s*)?(Q[0-9]{1,6}):\s*(.+)$")


def squash(s):
    return re.sub(r"\s+", " ", s).strip()[:card_lib.TEXT_CAP].strip()


def first_seen(root, needle, relpath):
    """YYYY-MM-DD of the first commit that added `needle` to `relpath`, or None (no git, not committed, or unreadable). Read only."""
    if not shutil.which("git") or not needle:
        return None
    try:
        r = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), "log", "--reverse", "--format=%as", "-S" + needle, "--", relpath],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    lines = r.stdout.split() if r.returncode == 0 else []
    return lines[0] if lines and card2_lib.real_date(lines[0]) else None


def read_lines(path):
    try:
        return path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return []


def owner_actions(root):
    """[(entry, line number)] from the `**Waiting on you:**` section of NEXT.md (HTML comments are ignored; line numbers are kept)."""
    out, on = [], False
    try:
        text = (root / "NEXT.md").read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        text = ""
    text = re.sub(r"<!--.*?-->", lambda m: re.sub(r"[^\n]", "", m.group(0)), text, flags=re.S)
    for n, line in enumerate(text.splitlines(), 1):
        if OWNER_MARK.match(line):
            on = True
            continue
        if not on:
            continue
        m = OWNER_LINE.match(line)
        if m:
            e = {"kind": m.group(1).lower(), "text": squash(m.group(2))}
            if m.group(3) and card2_lib.real_date(m.group(3)):
                e["since"] = m.group(3)
            out.append((e, n))
        elif out and not line.strip() or line.startswith("**") or line.startswith("#"):
            break
    return out


def deadlines(root):
    fm = {}
    try:
        import card  # noqa: E402  (front_matter lives in card.py)
        fm = card.front_matter(root / "PROJECT_STATUS.md")
    except ImportError:
        pass
    return [{"date": fm[k], "text": t} for k, t in (("deadline", "Deadline"), ("target_date", "Target date")) if card2_lib.real_date(fm.get(k, ""))]


def entry_rule(entry):
    """First schema 2 privacy rule an entry breaks, or None."""
    for s in card_lib.strings(entry):
        if card2_lib.has_path2(s):
            return "path"
        if card2_lib.has_secret2(s):
            return "secret"
        if card_lib.CONTROL.search(s):
            return "control-char"
    return None


def build2(root, card, repo):
    """Return (schema 2 card, [WARN lines]). `card` is the schema 1 card from card.py build(); it is not changed."""
    c = dict(card, schema=2)
    c["generator"] = dict(card["generator"])
    q_lines = {}
    for n, line in enumerate(read_lines(root / "OPEN_QUESTIONS.md"), 1):
        m = Q_LINE.match(line)
        if m and m.group(1) not in q_lines:
            q_lines[m.group(1)] = n
    where = {}  # (section, index) -> (file, line or None)
    c["questions"] = [dict(q) for q in card.get("questions", [])]
    for i, q in enumerate(c["questions"]):
        qn = q["id"].split(":", 1)[1]
        d = first_seen(root, qn + ":", "OPEN_QUESTIONS.md")
        if d:
            q["since"] = d
        where[("questions", i)] = ("OPEN_QUESTIONS.md", q_lines.get(qn))
    c["blockers"] = [dict(b) for b in card.get("blockers", [])]
    for i, b in enumerate(c["blockers"]):
        d = first_seen(root, b["text"], "PROJECT_STATUS.md")
        if d:
            b["since"] = d
        where[("blockers", i)] = ("PROJECT_STATUS.md", None)
    oas = owner_actions(root)
    for i, (e, n) in enumerate(oas[:card2_lib.CAPS2["owner_actions"]]):
        c.setdefault("owner_actions", []).append(e)
        where[("owner_actions", i)] = ("NEXT.md", n)
    dl = deadlines(root)
    if dl:
        c["deadlines"] = dl
        for i in range(len(dl)):
            where[("deadlines", i)] = ("PROJECT_STATUS.md", None)
    for i in range(len(c.get("next", []))):
        where[("next", i)] = ("NEXT.md or the plan", None)
    warns = []
    for sec in ("next", "blockers", "questions", "owner_actions", "deadlines"):
        if sec not in c:
            continue
        keep = []
        for i, e in enumerate(c[sec]):
            rule = entry_rule(e)
            if rule:
                f, n = where.get((sec, i), ("the source files", None))
                warns.append(f"WARN: left out {sec}[{i}] ({rule}) from {f}" + (f" line {n}" if n else ""))
            else:
                keep.append(e)
        if keep:
            c[sec] = keep
        else:
            del c[sec]
    if "phase" in c and entry_rule(c["phase"]):
        warns.append("WARN: left out phase (" + entry_rule(c["phase"]) + ") from the plan")
        del c["phase"]
    for sec in ("blockers", "questions", "owner_actions", "deadlines"):
        if sec in c and not c[sec]:
            del c[sec]
    return c, warns
