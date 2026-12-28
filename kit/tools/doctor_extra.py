"""Extra doctor checks (stdlib only): profile changed since setup, companion plugins, missing profile_lib.py, program hubs, the project's own build_index.py, the project card.
checks(root, kit) returns [(level, message)] with level OK, WARN or INFO."""
import json
import os
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import companions  # noqa: E402
import profile_lib  # noqa: E402


def checks(root, kit):
    return profile_checks(root, kit) + program_checks(root) + index_trust_checks(root) + card_checks(root)


def _bundled_index():
    """The plugin's own build_index.py. Looked up from CLAUDE_PLUGIN_ROOT, from this file when it runs inside the plugin's kit/tools,
    then from the plugin records in ~/.claude/plugins/installed_plugins.json (the usual case: the doctor runs from the project's tools/)."""
    here = Path(__file__).resolve().parent
    cands = [Path(os.environ["CLAUDE_PLUGIN_ROOT"]) / "kit" / "tools"] if os.environ.get("CLAUDE_PLUGIN_ROOT") else []
    if here.parent.name == "kit":
        cands.append(here)
    try:
        recs = json.loads((Path.home() / ".claude" / "plugins" / "installed_plugins.json").read_text(encoding="utf-8")).get("plugins", {})
        for k, v in recs.items():
            if k.split("@")[0] == "kickoff" and isinstance(v, list):
                cands += [Path(e["installPath"]) / "kit" / "tools" for e in v if isinstance(e, dict) and e.get("installPath")]
    except (OSError, ValueError, AttributeError):
        pass
    for cand in cands:
        if (cand / "build_index.py").is_file():
            return cand / "build_index.py"
    return None


def _trust_lib(bundled):
    """trust_lib from this folder, else the plugin's (an older project copy of the tools has none); None when neither exists."""
    try:
        import trust_lib
        return trust_lib
    except ImportError:
        if bundled is None or not (bundled.parent / "trust_lib.py").is_file():
            return None
        sys.path.insert(0, str(bundled.parent))
        import trust_lib
        return trust_lib


def runners(root):
    """(index command, budget command, label) for doctor.py: the plugin's own build_index.py and check_budgets.py, so a cloned repo's tools/ never runs
    from /kickoff:doctor. The project's own tools/build_index.py runs only when its hash is trusted (trust.py). The project's tools/budgets.json is
    passed as data. None when the plugin's scripts are not found."""
    bundled = _bundled_index()
    cb = bundled.parent / "check_budgets.py" if bundled else None
    if cb is None or not cb.is_file():
        return None
    tl = _trust_lib(bundled)
    own = bool(tl and tl.is_trusted(root))
    bi = tl.choose(root, bundled) if tl else str(bundled)
    bg = Path(root) / "tools" / "budgets.json"
    return ([sys.executable, bi, str(root), "--verbose"], [sys.executable, str(cb), str(root)] + (["--budgets", str(bg)] if bg.is_file() else []),
            "the project's own, trusted index script" if own else "the plugin's index script")


def index_trust_checks(root):
    """/kickoff:reindex runs the plugin's build_index.py; the project's own copy runs there only when trusted (trust.py)."""
    bundled = _bundled_index()
    trust_lib = _trust_lib(bundled)
    if trust_lib is None:
        return []
    if trust_lib.is_link(trust_lib.local_script(root)) or trust_lib.is_link(Path(root) / "tools"):
        return [("WARN", "tools/ or tools/build_index.py is a link or junction: it is never trusted and never run by /kickoff:reindex or the doctor")]
    st = trust_lib.status(root, bundled)
    if st == "trusted":
        return [("OK", "tools/build_index.py is trusted (hash recorded outside the project): /kickoff:reindex runs it")]
    if st != "untrusted":
        return []
    if bundled is None:
        return [("INFO", "tools/build_index.py is not trusted, so /kickoff:reindex runs the plugin's copy; run /kickoff:doctor from the plugin to compare the two")]
    return [("WARN", "tools/build_index.py differs from the plugin's copy and is not trusted: /kickoff:reindex runs the plugin's copy, not yours. "
                     "If you customised it, read it and trust it with /kickoff:trust. "
                     "If it is just an old copy, /kickoff:upgrade --refresh-tools replaces it")]


def program_checks(root):
    """Program hub membership (.kickoff/programs.json): WARN only; nothing when the file is absent."""
    if not (Path(root) / ".kickoff" / "programs.json").exists():
        return []
    try:
        import programs
    except ImportError:
        return [("WARN", ".kickoff/programs.json exists but programs.py / programs_lib.py are not next to doctor.py: update the kickoff plugin")]
    return programs.doctor_checks(root)


def profile_checks(root, kit):
    root, out = Path(root), []
    try:
        stamp = json.loads((root / ".kickoff" / "profile.stamp.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return out + [("INFO", "no profile stamp (.kickoff/profile.stamp.json): /kickoff:upgrade --profile NAME --apply records which profile version this project uses")]
    name = stamp.get("profile", "")
    now = profile_lib.fingerprint(name, root, [kit])
    if not now:
        out.append(("WARN", f"profile '{name}' recorded at setup was not found in the kit"))
    elif now != stamp.get("fingerprint"):
        out.append(("WARN", f"profile '{name}' changed in the kit since this project was set up (kit {stamp.get('kit_version', 'UNKNOWN')} then): review it, then /kickoff:upgrade --profile {name} --apply to record the new version"))
    else:
        out.append(("OK", f"profile '{name}' unchanged since setup"))
    for r in companions.status(name, root, [kit]):
        if r["state"] != "installed":
            out.append(("WARN", f"companion plugin {r['name']} is {r['state']} ({r['role']}); {r['install'] or 'turn it on with /kickoff:plugins'}"))
    return out


def _card2_lib(lib):
    """card2_lib.py beside the card_lib that was found (None when it is not there, as in older plugin copies)."""
    import importlib.util
    p = Path(lib.__file__).parent / "card2_lib.py"
    if not p.is_file():
        return None
    try:
        spec = importlib.util.spec_from_file_location("card2_lib", p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except (ImportError, OSError, ValueError):
        return None


def _card_lib():
    """card_lib from this folder, else the plugin's (older project copies of the tools do not have it); None when neither exists."""
    try:
        import card_lib
        return card_lib
    except (ImportError, OSError, ValueError):  # a stray copy without card.schema.json beside it fails at import
        sys.modules.pop("card_lib", None)
        bundled = _bundled_index()
        if bundled is None or not (bundled.parent / "card_lib.py").is_file() or not (bundled.parent.parent / "card.schema.json").is_file():
            return None
        sys.path.insert(0, str(bundled.parent))
        try:
            import card_lib
            return card_lib
        except (ImportError, OSError, ValueError):
            sys.modules.pop("card_lib", None)
            return None


def card_checks(root):
    """.kickoff/card.json (kit/CARD_SCHEMA.md): nothing when there is no card. Rule names only, never the card's text."""
    card = Path(root) / ".kickoff" / "card.json"
    if not card.is_file():
        return [("WARN", "card.json is not a regular file")] if os.path.lexists(card) else []
    lib = _card_lib()
    if lib is None:
        return [("INFO", "card.json exists but the plugin's card_lib.py was not found (card check skipped; run /kickoff:doctor from the installed plugin)")]
    try:
        raw = card.read_bytes()
    except OSError:
        return [("WARN", "card.json cannot be read")]
    rules = lib.doctor(raw)
    if rules == {"schema-newer"}:  # a schema 2 card (opt-in): judged by card2_lib from the same folder as card_lib
        lib2 = _card2_lib(lib)
        if lib2 is not None:
            rules = lib2.doctor(raw)
    out = [("WARN", f"card.json breaks card rule(s): {', '.join(sorted(rules))} (the text is not shown; rebuild it with /kickoff:card --apply)")
           if rules else ("OK", "card.json passes the card schema and privacy rules")]
    gi = Path(root) / ".gitignore"
    try:
        ignored = b".kickoff/card.json" in (x.strip() for x in gi.read_bytes().splitlines())
    except OSError:
        ignored = False
    if not ignored:
        out.append(("WARN", "card.json is not in .gitignore: it can hold project text and must not be committed (/kickoff:card --apply adds the line)"))
    if (Path(root) / ".git").exists():
        try:
            r = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(root), "ls-files", "--error-unmatch", ".kickoff/card.json"], capture_output=True, timeout=20)
            if r.returncode == 0:
                out.append(("WARN", "card.json is tracked by git: remove it from the index with git rm --cached .kickoff/card.json"))
        except (OSError, subprocess.SubprocessError):
            pass
    if not rules:
        d, _ = lib.parse(raw)
        g = lib.when(d.get("generated_at"))
        newest = max([p.stat().st_mtime for p in (Path(root) / "PROJECT_STATUS.md", Path(root) / "NEXT.md") if p.is_file()] or [0])
        if g and newest and (newest - g.timestamp()) > timedelta(hours=24).total_seconds():
            out.append(("INFO", "card.json is more than 24 hours older than PROJECT_STATUS.md or NEXT.md (refresh it with /kickoff:card --apply)"))
    return out
