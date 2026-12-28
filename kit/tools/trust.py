#!/usr/bin/env python3
"""Trust (or stop trusting) a project's own tools/build_index.py for /kickoff:reindex and /kickoff:wrapup (stdlib only).

Usage: python trust.py [project_root]            show the status, the sha256 and the full source of tools/build_index.py; changes nothing
       python trust.py [project_root] --apply --sha256 HASH   record the hash as trusted, only if the file still has exactly that sha256 (the one shown)
       python trust.py [project_root] --revoke   forget the record; reindex uses the plugin's copy again
Run this from the kickoff plugin folder (kit/tools/trust.py), never from a copy inside the project: a copy there is project code.
The record lives in ~/.claude/kickoff/trust.json, outside the project. Without it reindex runs the plugin's bundled build_index.py.
"""
import hashlib
import sys
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding="utf-8", errors="replace")  # a piped output is cp1252 on Windows
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trust_lib as tl  # noqa: E402

_i = sys.argv.index("--sha256") if "--sha256" in sys.argv[1:-1] else None
want = sys.argv[_i + 1].lower() if _i else None
args = [a for k, a in enumerate(sys.argv) if k and not a.startswith("--") and k != (_i + 1 if _i else -1)]  # the hash is skipped by position, so a folder named like it still counts
root = Path(args[0]).resolve() if args else Path.cwd()
local = tl.local_script(root)
bundled = HERE / "build_index.py"

if "--revoke" in sys.argv:
    print("trust record removed" if tl.revoke(root) else "no trust record for this project")
    sys.exit(0)
if not tl.usable(local):
    sys.exit(f"{local} does not exist, is a link or junction (or is in one), or is not a plain file: nothing to trust")
if (root / "tools" / "trust.py").exists() and (root / "tools" / "trust.py").resolve() == Path(__file__).resolve():
    sys.exit("run trust.py from the kickoff plugin folder, not from the project's own tools/")

st = tl.status(root, bundled)
raw = local.read_bytes()  # what is shown and what is hashed come from the same read
cur = hashlib.sha256(raw).hexdigest()
text = raw.decode("utf-8", errors="replace").replace(chr(13) + chr(10), chr(10))
print(f"project : {root}")
print(f"script  : {local}")
print(f"sha256  : {cur}")
print(f"lines   : {text.count(chr(10)) + 1}")
print(f"status  : {st}" + ("  (same as the plugin's bundled copy, nothing to trust)" if st == "same-as-bundled" else ""))
print("----- source (this is what /kickoff:reindex would run) -----")
print(text.rstrip("\n"))
print("----- end of source -----")
if "--apply" in sys.argv:
    if want is None:
        sys.exit("refused: --apply needs --sha256 <the sha256 shown by the run without --apply>; nothing recorded")
    if want != cur:
        sys.exit("refused: the file changed since you read it (sha256 now " + cur + "); nothing recorded. Run without --apply again and read the new source")
    if st == "trusted":
        print("already trusted")
    else:
        try:
            h = tl.record(root, expect=want)  # records only if the file still has exactly the hash you read
        except ValueError:
            sys.exit("refused: the file changed while recording; nothing recorded")
        print("trusted: sha256 " + h + " recorded in " + str(tl.trust_file()))
else:
    print("changed nothing. Read the source above; to trust exactly this file run again with --apply --sha256 " + cur)
