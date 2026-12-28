"""Trust record for a project's own tools/build_index.py (stdlib only).

/kickoff:reindex runs the copy of build_index.py bundled with the plugin. A project's own tools/build_index.py runs there only after
you trusted that exact file: its sha256 is recorded in ~/.claude/kickoff/trust.json, OUTSIDE the project (a record inside the project
could be shipped by a cloned repo). Any change to the file makes it untrusted again. Used by reindex.py, the optional guard kit/guards/reindex_if_project.py,
doctor_extra.py and trust.py. Never raises on a missing or damaged record: that means "not trusted".
"""
import hashlib
import json
import os
import stat
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def trust_file():
    return Path.home() / ".claude" / "kickoff" / "trust.json"


def key(root):
    """One stable key per project folder: real path, case-folded on Windows."""
    return os.path.normcase(os.path.realpath(str(root)))


def local_script(root):
    return Path(root) / "tools" / "build_index.py"


def sha(path, normalize=False):
    data = Path(path).read_bytes()
    return hashlib.sha256(data.replace(b"\r\n", b"\n") if normalize else data).hexdigest()


def _load():
    try:
        d = json.loads(trust_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) and isinstance(d.get("projects"), dict) else {}


def _save(d):
    f = trust_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(f.parent), prefix="trust-", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as h:
        h.write(json.dumps(d, indent=1) + "\n")
    os.replace(tmp, f)


def is_link(path):
    """True for a symlink, a Windows junction or any other reparse point (checked without following it)."""
    try:
        st = os.lstat(str(path))
    except OSError:
        return False
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def usable(path):
    """A plain file only: not a link or junction, and not inside a folder that is one (its own folder is checked, as undo.py does)."""
    p = Path(path)
    return p.is_file() and not is_link(p) and not is_link(p.parent)


def is_trusted(root):
    """True when the project's own tools/build_index.py exists and its hash is the recorded one."""
    p = local_script(root)
    if not usable(p):
        return False
    rec = _load().get("projects", {}).get(key(root))
    try:
        return isinstance(rec, dict) and rec.get("build_index_sha256") == sha(p)
    except OSError:
        return False


def choose(root, bundled):
    """The script the hook runs: the project's own only when trusted, else the bundled one."""
    return str(local_script(root)) if is_trusted(root) else str(bundled)


def status(root, bundled=None):
    """absent | trusted | same-as-bundled | untrusted (same-as-bundled needs the bundled path; line endings are ignored there)."""
    p = local_script(root)
    if not usable(p):
        return "absent"
    if is_trusted(root):
        return "trusted"
    try:
        if bundled and usable(bundled) and sha(p, True) == sha(bundled, True):
            return "same-as-bundled"
    except OSError:
        pass
    return "untrusted"


def record(root, expect=None):
    """Record the current hash of the project's own script as trusted. Returns the hash. With expect, records nothing (ValueError) unless the
    file's hash is exactly that: the hash is computed once and the one recorded is that one, so unseen content is never trusted, not even briefly."""
    p = local_script(root)
    if not usable(p):
        raise FileNotFoundError(f"{p} is not a plain file")
    h = sha(p)
    if expect is not None and h != expect:
        raise ValueError(h)
    d = _load() or {}
    d["schema"] = 1
    d.setdefault("projects", {})[key(root)] = {"build_index_sha256": h, "recorded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    _save(d)
    return h


def revoke(root):
    """Remove the record for this project. Returns True when there was one."""
    d = _load()
    if key(root) not in d.get("projects", {}):
        return False
    del d["projects"][key(root)]
    _save(d)
    return True
