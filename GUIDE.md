---
title: Commands guide and troubleshooting
summary: Step-by-step command sequence for starting and running a project with the kickoff plugin, plus fixes for common problems.
keywords: [commands, steps, troubleshooting, unity, plugin, how to]
status: confirmed
updated: 2026-12-28
---

# Commands, step by step

Run these inside Claude, from the project root (for Unity: the folder that contains `Assets/`).
Replace `unity` with `backend`, `backend-go`, `backend-python`, `backend-rust`, `backend-node`, `frontend`, `frontend-react`, `frontend-vue`, `data-research`, `utility`, `netsuite`, `mobile-app`, `desktop-app`, `personal-utilities`, `trading-research`, `claude-plugin` or `custom`.
`<kit>` below means the kickoff plugin's `kit/` folder (`${CLAUDE_PLUGIN_ROOT}/kit`).

## Before you start (once per project)
| Step | Do | Why |
|---|---|---|
| 1 | Back up or commit the project (`git status` should be clean) | Setup may propose moving files |
| 2 | `git init` if it is not a repo | The pre-commit hook needs git |
| 3 | Copy `<kit>/PROJECT_BRIEF.template.md` to `PROJECT_BRIEF.md` and fill it in (see `<kit>/examples/`), or skip this and let `/kickoff:kickoff` interview you | Gives Claude the details once |
| 4 | Put loose notes, PDFs and links in `_inbox/` | Keeps raw material out of the index |

## Commands
| # | Command | What it does |
|---|---|---|
| 1 | `/kickoff:audit unity` | Read-only inventory of what exists. Writes only to `_audit/`. Stops at `_audit/SUMMARY.md` for your review. Run first on an existing project. |
| 2 | (you) read `_audit/SUMMARY.md` | Check statuses, gaps and risks. Fix anything wrong by telling Claude. |
| 3 | `/kickoff:kickoff unity` | Reads the brief and the audit, asks up to 10 questions, then builds folders, `tools/`, `PROJECT_STATUS.md`, `CLAUDE.md`, and the git hook. Stops for your review. |
| 4 | (you) answer questions, approve the file-move plan, say "go" | Nothing is moved until you approve. |
| 5 | work normally | Claude reads `INDEX.md` and `PROJECT_STATUS.md` first and updates docs as it goes. |
| 6 | `/kickoff:status` | Short summary of `PROJECT_STATUS.md`: counts, in-progress, gaps, next steps. Use at the start of a session. |
| 7 | `/kickoff:reindex` | Rebuilds every `INDEX.md` and checks budgets; fixes violations by splitting or condensing. |
| 7b | `/kickoff:checkpoint` | Mid-session: saves NEXT.md and PROJECT_STATUS.md in seconds (REQUIREMENTS.md and DECISIONS.md only if something new was decided). No reindex, budget check, knowledge capture or commit; it warns if changes are uncommitted. Then `/clear` and `/resume` are safe; resume tells you the last save was a checkpoint (`saved: checkpoint` in NEXT.md). |
| 8 | `/kickoff:wrapup` | End of thread: saves knowledge, updates status and next steps, reindexes, lists every changed file. Always run before closing. |

New project with no existing files: skip commands 1 and 2.

## Daily routine
Start: `/kickoff:status` -> work -> `/kickoff:wrapup`.

# Troubleshooting

| Problem | Likely cause | Fix |
|---|---|---|
| Commands do not appear when typing `/` | Plugin not installed or session not restarted | Reopen the terminal in the project, run `/plugin`, confirm `kickoff` is installed and enabled, restart the session |
| Command says unknown / skill not found | Plugin prefix missing | Use the full name `/kickoff:wrapup`, not `/wrapup` |
| `/plugin` marketplace add fails | Wrong source or invalid JSON | Use `/plugin marketplace add Byterive/kit` (or the folder of a local clone of that repo); check its `.claude-plugin/marketplace.json` exists |
| Claude cannot find the kit or profile files | Skill path not resolved | The kit is the plugin's `kit/` folder (`${CLAUDE_PLUGIN_ROOT}/kit`). Run `/plugin`, confirm kickoff is enabled, start a new session. Outside Claude, set `CLAUDE_PLUGIN_ROOT` or put the kit path in `.kickoff/kit_path` |
| `python` not recognized | Python not on PATH | Install Python or run `py tools/build_index.py`; the optional guards do not work without Python, and on Windows without Git Bash a failing PreToolUse guard blocks the command |
| `check_budgets` reports missing frontmatter | A `.md` has no header | Ask Claude to add title/summary/keywords/status/updated, or add `README.md`/`CLAUDE.md` (already exempt) |
| Budget fails: file too long / too many files | Over 300 lines or 15 .md per folder | Ask Claude to split into focused files or subfolders. Do not raise the limit unless it is justified |
| INDEX.md out of date | Not regenerated | Run `/kickoff:reindex`. Never edit INDEX.md by hand |
| INDEX files appear for Unity folders you do not want | Unity or library folders included | Add folder names to `skip_dirs` in `tools/budgets.json` (e.g. `Assets/ThirdParty`) |
| Claude wants to move or rename Unity assets | Setup proposes a migration | Reject it. Moving assets without `.meta` files breaks references. Keep docs in `docs/`, leave `Assets/` as is |
| Commit blocked with "do not add Claude as co-author" | The optional co-author guard worked | Re-commit without the Co-Authored-By / Generated-with line |
| Pre-commit hook blocks a commit | Budget violations | Read the listed files, fix them (or run `/kickoff:reindex`), commit again |
| Reindex did nothing | Folder has no `PROJECT_STATUS.md` | Reindex only runs in set-up projects; run `bootstrap` first |
| Status words missing or invented | Brief lacks definitions | Fill section 6 of `PROJECT_BRIEF.md` with exact criteria, then ask Claude to re-check statuses |
| Claude forgot earlier work in a new thread | Docs were not saved | Start with `/kickoff:status`; always end threads with `/kickoff:wrapup` and check its changed-files list |
| Edited a profile but nothing changed | Plugin uses its bundled copy | Put your own profile in the project's `.kickoff/profile.md` or in `~/.claude/kickoff/profiles/<name>/`; edits inside the plugin cache are lost on update |


New in 1.5.0: program hubs (optional). A hub folder holds the shared goals, decisions and messages for several projects, and DevHarbor reads it. A member project has `.kickoff/programs.json`. `/kickoff:resume` then shows a "Program inbox" with the open requests and decisions addressed to it and the hub goals linked to its plan, `/kickoff:wrapup` asks before adding answers or new messages as new files in the hub, and `/kickoff:doctor` warns about a missing hub or an unknown member key. For a new hub, pick profile custom and answer Yes to "Program hub": `programs.py hub-init` lists the missing hub files, writes them only with `--apply` and never touches `program.json`. Contract: `kit/PROGRAMS_CONTRACT.md`.

New in 1.8.0: an optional compaction guard. When Claude Code compacts a session in a kickoff project, it tells the summary what to keep (decisions, open questions, open tasks, changed files) and then shows Claude `NEXT.md` and the git state again. It writes no files, so `/kickoff:checkpoint` is still how you save. It runs only if you add it to your settings: see "Optional guards" below. `NEXT.md` can also start with a `**Pinned rules:**` section, at most 5 rules you approved, which `/kickoff:resume` restates each time.

New in 1.6.1: the doctor and the guide prompts find guidebook through the installed plugin's `scripts/guidebook` when no `guidebook` command is on PATH.

New in 1.6.0: card schema 2 is opt-in (`/kickoff:card --schema 2`, or a `.kickoff/card_schema` file holding `2`; plain UTF-8, no BOM). Schema 1 stays the default. Contract: `kit/CARD_SCHEMA_2.md`.

Also new in 1.5.0: `/kickoff:card` writes a small git-ignored project card (`.kickoff/card.json`: state, phase, next steps, blockers, open questions; `/kickoff:wrapup` and `/kickoff:checkpoint` refresh it), `/kickoff:siblings` shows the cards of other projects you list in `.kickoff/siblings.json` (read only), `/kickoff:trust` lets `/kickoff:reindex` and `/kickoff:wrapup` run a project's own `tools/build_index.py` after you read it (otherwise the plugin's copy runs), `/kickoff:idea2spec` turns a rough idea into a spec with the separate idea2spec plugin and, on a GO, uses that spec as the first draft of your brief, and the profile choice in `/kickoff:kickoff` and `/kickoff:audit` lists your saved profiles first. Contract: `kit/CARD_SCHEMA.md`.

New in 1.4.3: `/kickoff:upgrade` keeps the profile reference inside the project (a custom profile points at `.kickoff/profile.md`; a built-in one is copied to `.kickoff/kit/profiles/<name>.md`), with a note in DECISIONS.md. New opt-in `--refresh-tools` replaces out-of-date tool copies in `tools/` after saving the old ones to `.kickoff/backup/<date>/` (never `budgets.json`). `/kickoff:doctor` now says how to fix an inactive co-author block: install the plugin, or switch it on for the project. Tests: `kit/tools/test_upgrade143.py`.

New in 1.4.2: nothing private lands in a project's repo. `guide.json` no longer stores your hub path (it stays in `~/.claude/kickoff/config.json`), the audit writes paths relative to the project, and `/kickoff:plugins` (`proj_toggle.py`) now writes your plugin and skill choices to the git-ignored `.claude/settings.local.json`; `python tools/proj_toggle.py localize` moves the choices already in the shared `settings.json`. `/kickoff:doctor` lists tracked files that contain absolute local paths (and says if one includes a user account name) and warns when a tracked `.claude/settings.json` names plugins. Tests: `kit/tools/test_privacy.py`.

New in 1.4.1: safety fixes found in the guidebook project. `tools/build_index.py` now reads the project's own skip list (`tools/budgets.json`, matching folder names and paths such as `tests/fixtures`), writes nothing under skipped folders, never overwrites a file that is not a generated INDEX.md (also when only the capitalisation differs, such as `index.md`), and refuses a folder that is not a kickoff project; `/kickoff:doctor` prints which script ran and lists the files it created or changed. `/kickoff:upgrade` no longer asks about a guide when guidebook already built one, rewrites the two absolute kit paths in `CLAUDE.md` to `.kickoff/kit/` (shown in the dry run, noted in DECISIONS.md), and writes every file with the project's own line ending. New `kit/tools/fix_hashes.py` fixes commit-hash references after a history rewrite from an old-to-new map. Doctor also warns about paths outside the project, kit copies older than the kit, hashes no branch contains, a stale NEXT.md, and whether the co-author block is active. Wrap-up recomputes the uncommitted list from `git status`. Tests: `kit/tools/test_safety.py`.

New in 1.4: a clarity rule and a requirements ledger, and four status sections. `/kickoff:upgrade` (and a new `/kickoff:kickoff`) appends one marked block to `CLAUDE.md` ("Clarify before you record or build": when a phase starts, a requirement is added or anything new needs a decision, ask first with a numbered brief, each item with options, a recommendation and the question; record what it changes in DECISIONS.md, the plan and REQUIREMENTS.md) and creates `REQUIREMENTS.md`; `--clarity no` opts out. `--sections yes` adds How to run, Setup, Data and Troubleshooting to `PROJECT_STATUS.md`, pre-filled from the README, CLAUDE.md and the repo and marked GUESSED, never touching an existing heading. Wrap-up now confirms the sections (re-runs commands, checks data paths) and updates the ledger; doctor reports the sections, open requirements and unanswered questions. Choices are stored in `.kickoff/options.json`. Wrap-up has 15 steps. An optional hook that blocks writes until you confirm is deferred. Update with `/plugin marketplace update byterive-kit`, then run `/kickoff:upgrade` in each project.

New in 1.3: fixes and the shared plan file. Fixes: the delete-blocking hook now ignores text that only mentions a delete (echo, heredocs, commit messages) and still blocks real ones; the co-author hook also covers PowerShell; `proj_toggle.py` finds its presets from a project copy (`.kickoff/presets/`, `CLAUDE_PLUGIN_ROOT`, or `.kickoff/kit_path`) and always keeps `kickoff` (plus your own list in `~/.claude/kickoff/always.json`); generated files no longer hold absolute plugin paths (`CLAUDE.md` points to `.kickoff/kit/`, copies that upgrade refreshes only while you have not edited them); wrap-up has one list of steps (`kit/WRAPUP_PROMPT.md`); the reindex hook finds the project from a subfolder; `progressive-disclosure` is no longer in the always-keep list. New: tier `plan` with `.kickoff/plan.json` (phases, steps, planned and actual dates, priority; schema in `kit/PLAN_SCHEMA.md`), `kit/tools/plan.py` (validate, show, next, set-status, render-status, init), default phases per profile, a plan step in `/kickoff:wrapup`, plan checks in `/kickoff:doctor`, and `/kickoff:resume` and `/kickoff:status` that read the live plan. Ownership: planned dates and priority belong to you (you, by hand); status and actual dates belong to wrap-up through `plan.py`. Tests: `kit/tools/smoke_test.py`, `test_hooks.py`, `test_plan.py`. Update the installed plugin with `/plugin marketplace update byterive-kit`.

New in 1.2: optional tracking fields (`project_status`, `target_date`, `deadline`, `blocked_by`, `next`) in frontmatter, with `/kickoff:upgrade --fields none|fields|plan`, wrap-up refresh, `/doctor` field checks, and the `desktop-app` profile. Also `/kickoff:kickoff <profile> --plan-only` (brief and open decisions only, builds nothing) and the opt-in `python kit/tools/export_registry.py ROOT... [--out projects.json]` (lists project candidates under folders you name; never runs automatically). All optional; works on its own. See `kit/FIELDS_CONTRACT.md`.

New in 1.1: `/kickoff:upgrade` (bring older projects up to date), optional guide setup (`.kickoff/guide.json`), `/doctor` guide checks.

New in 1.0: `/kickoff:kickoff` (replaces bootstrap), `/kickoff:resume`, `/kickoff:plugins`, `/kickoff:doctor`, custom profiles, plugin presets. The full manual is in the Byterive/kit repo (`docs/howto/01-kickoff.md`).

# Optional guards

From 1.7.0 the plugin registers no Claude Code hooks. It is made for Claude Code; we have not tested it in Cowork or claude.ai. The three guards that 1.6 ran as hooks are still in the plugin, in `kit/guards/`, for Claude Code users who want them. A fourth, the compaction guard, is new in 1.8.0. Nothing runs them unless you add them yourself.

| Script | Hook event | What it does |
|---|---|---|
| `block_rm_rf.py` | PreToolUse, matchers `Bash` and `PowerShell` | Blocks common recursive forced deletes so Claude asks you first |
| `block_claude_coauthor.py` | PreToolUse, matchers `Bash` and `PowerShell` | Blocks a commit or PR command that adds a Claude co-author or Generated-with line (unless `.kickoff/attribution.json` allows it) |
| `reindex_if_project.py` | Stop | Rebuilds the `INDEX.md` files after each turn, in kickoff projects only |
| `compact_handoff.py` | PreCompact, and SessionStart with matcher `compact` | Tells the compaction summary what to keep, then shows Claude `NEXT.md` and the git state again, in kickoff projects only; writes no files |

To use one, add it to the `hooks` section of your own `~/.claude/settings.json`, with the full path to the installed plugin folder (`/plugin` shows where it is). For example:

```json
{
  "hooks": {
    "PreToolUse": [
      { "matcher": "Bash", "hooks": [ { "type": "command", "command": "python \"<kickoff plugin folder>/kit/guards/block_rm_rf.py\"" } ] }
    ]
  }
}
```

The compaction guard needs two entries:

```json
{
  "hooks": {
    "PreCompact": [
      { "hooks": [ { "type": "command", "command": "python \"<kickoff plugin folder>/kit/guards/compact_handoff.py\"; exit 0", "timeout": 30 } ] }
    ],
    "SessionStart": [
      { "matcher": "compact", "hooks": [ { "type": "command", "command": "python \"<kickoff plugin folder>/kit/guards/compact_handoff.py\"; exit 0", "timeout": 30 } ] }
    ]
  }
}
```

Write the folder with forward slashes, also on Windows: a single backslash breaks the JSON. If your system has only `python3` (as on Ubuntu), write `python3` instead of `python`. The plugin folder changes when kickoff updates, so correct the path after every update. Python exits with code 2 when the script is not there, and Claude Code reads that as "block": an old path can block every Bash command (the two PreToolUse guards) or keep Claude from stopping (the Stop guard). The compaction entries end in `; exit 0`, so an old path there only switches the guard off. `KICKOFF_DISABLED_HOOKS` (`rmrf`, `coauthor`, `reindex`, `compact`) turns a guard off without editing settings. To strip Claude lines from commit messages without the co-author guard, copy `kit/tools/commit-msg.sample` to `.git/hooks/commit-msg`. `/kickoff:doctor` checks that git hook, not a guard in your settings.
