#!/usr/bin/env python3
"""Optional Stop hook (opt-in, see GUIDE.md "Optional guards"): regenerate INDEX.md files, only in kickoff projects.

The plugin does not register this script; /kickoff:reindex and /kickoff:wrapup do the same job on request.

The project root is the first folder, walking up from the current folder, that holds PROJECT_STATUS.md (the walk
stops at the repository top or the drive root). Runs the build_index.py bundled with the plugin. A project's own
tools/build_index.py runs instead only after you trusted that exact file (kit/tools/trust.py records its hash outside the project);
otherwise the project's script is never run here. Never blocks Claude.
"""
import os as _os
import sys as _sys
if "reindex" in _os.environ.get("KICKOFF_DISABLED_HOOKS", "").split(","):
    _sys.exit(0)
import os
import subprocess
import sys


def find_root(start):
    cur = os.path.abspath(start)
    while True:
        if os.path.exists(os.path.join(cur, "PROJECT_STATUS.md")):
            return cur
        if os.path.exists(os.path.join(cur, ".git")):
            return None  # reached the repository top without a status file: not a kickoff project
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


root = find_root(os.getcwd())
if root:
    tools = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools")
    script = os.path.join(tools, "build_index.py")  # the plugin's own copy: the default
    try:
        sys.path.insert(0, tools)
        import trust_lib  # the plugin's copy, next to the bundled script
        script = trust_lib.choose(root, script)  # the project's own script only when its hash is trusted
    except Exception:
        script = os.path.join(tools, "build_index.py")
    try:
        subprocess.run([sys.executable, script, root], timeout=60, capture_output=True)
    except Exception:
        pass
sys.exit(0)
