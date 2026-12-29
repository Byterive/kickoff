![kickoff: start any project in one command, and pick it up again tomorrow](assets/readme-banner.png)

# kickoff

Start any project in one command, and pick it up again tomorrow.

Made by [Byterive](https://byterive.com).

NetSuite and integration studio. We connect business systems and share our tools.

Version 1.8.0 · MIT · Works with Claude Code

## What it does

We built kickoff to keep every Claude Code project readable and cheap to resume. Each document has a short header, each folder has an index, and a one-page status file tells a new session where to start. `/kickoff:kickoff <profile>` interviews you for a brief, asks which plugins and skills the project needs, and builds the folders, `CLAUDE.md`, `PROJECT_STATUS.md`, `DECISIONS.md`, `NEXT.md`, `.gitignore` and a git hook, then ends with a health check.

## How it works

![How Kickoff works: project brief, start, health check, resume, wrap up](assets/workflow.png)

1. Answer the setup questions, or fill in a project brief first.
2. `/kickoff:kickoff` builds the project folders and files.
3. The health check prints OK, WARN, FAIL or INFO lines.
4. Next day, `/kickoff:resume` shows the next 3 steps.
5. `/kickoff:wrapup` saves knowledge and decisions and writes the next-session note.

## Install

```
/plugin marketplace add Byterive/kit
/plugin install kickoff@byterive-kit
```

After a new version is released: `/plugin marketplace update byterive-kit`.

## Try it

1. `/kickoff:profiles`
   It lists the project profiles.
2. `/kickoff:kickoff --dry-run`
   It goes through the setup for a new project and writes nothing.
3. `/kickoff:doctor`
   It checks the project and prints one line per check: OK, WARN, FAIL or INFO, with the fix where one is needed.

![An excerpt of /kickoff:doctor output: four WARN lines and three OK lines](assets/health-check.png)

## What you get

| command | what it does | result |
|---|---|---|
| `/kickoff:kickoff` | Starts a project end to end (`/kickoff:bootstrap` is an alias); `--dry-run` writes nothing | a ready project folder and a health report |
| `/kickoff:resume` | Reads where the last thread stopped (and, for a program hub member, the hub inbox) | the next 3 steps |
| `/kickoff:checkpoint` | Light mid-session save of NEXT.md and PROJECT_STATUS.md (no reindex, no commit), so `/clear` then `/resume` is safe | one line: what it saved |
| `/kickoff:wrapup` | Saves knowledge and decisions, writes the next-session note | a list of changed files |
| `/kickoff:doctor` | Health check: status freshness, `CLAUDE.md` size, budgets, plugin set, stale installs, risky permissions | OK, WARN, FAIL and INFO lines |
| `/kickoff:upgrade` | Brings an older project up to this version; lists first, writes only after your yes | a TODO list, then the applied changes |
| `/kickoff:plugins` | Turns plugins and skills on or off for one project; `undo` restores the last backup | the project's on and off list |
| `/kickoff:audit <profile>` | Read-only inventory of an existing project; writes only to `_audit/` | `_audit/SUMMARY.md` for your review |
| `/kickoff:status` | Summarizes `PROJECT_STATUS.md` | what is done, in progress, blocked and next |
| `/kickoff:reindex` | Rebuilds every `INDEX.md` and checks budgets | fixed or reported violations |
| `/kickoff:undo` | Removes the files `/kickoff` created, if still unchanged; dry run first | a list, then the removals |
| `/kickoff:trust` | Lets `/kickoff:reindex` and `/kickoff:wrapup` run this project's own `tools/build_index.py`, after you read it and say yes; `--revoke` undoes it | the source, then one line |
| `/kickoff:card` | Writes this project's card (`.kickoff/card.json`) for tools that look across projects; no flag previews, `--apply` writes | the card, then one line |
| `/kickoff:siblings` | Shows the cards of the projects you listed in `.kickoff/siblings.json`; read only | one line per project |
| `/kickoff:idea2spec [status\|profile]` | Checks the separate idea2spec plugin is installed; a READY spec becomes the first draft of the kickoff brief; asks before anything is installed or started | the install state, then the brief draft |
| `/kickoff:profiles` | Lists the profiles as families, with aliases and what each adds, and the profiles you saved | the profile list |
| `/kickoff:new-profile <name>` | Drafts a reusable profile from a finished project; saves only after you approve | a draft profile |

## More

- Every command with its arguments, what it writes and what it asks, plus profiles, hooks, agents and the normal flow: the [kickoff how-to](https://github.com/Byterive/kit/blob/main/docs/howto/01-kickoff.md).
- Profiles come in families, a main profile plus secondaries that add only what differs: backend (backend-go, backend-python, backend-rust, backend-node), frontend (frontend-react, frontend-vue), data-research (trading-research), utility (personal-utilities). Standalone: unity, netsuite, mobile-app, desktop-app, claude-plugin, or your own custom profile. `/kickoff:profiles` lists them.
- The plugin registers no Claude Code hooks. `/kickoff:reindex` and `/kickoff:wrapup` rebuild the `INDEX.md` files when you run them, with the plugin's own `build_index.py`; they run a project's own `tools/build_index.py` only after you approve that exact file with `/kickoff:trust`. The git pre-commit hook that setup installs runs the project's own copies. Four optional guards (block common recursive forced deletes, block Claude co-author lines in commits, rebuild `INDEX.md` after each turn, show Claude `NEXT.md` and the git state again after a compaction) are in `kit/guards/` for Claude Code users who add them to their own settings; [GUIDE.md](GUIDE.md) shows how.
- Setup also merges deny rules into the project's `.claude/settings.json` and installs a git pre-commit hook. Saved profiles go to `~/.claude/kickoff/profiles/`, and approvals from `/kickoff:trust` to `~/.claude/kickoff/trust.json`, outside the project.
- `NEXT.md` can start with up to 5 pinned rules that you approved: checkpoint and wrap-up are told to keep them word for word, and `/kickoff:resume` repeats them.
- Three review agents are included: `verifier`, `backtest-skeptic` and `netsuite-engineer`.

## Needs and limits

- Python 3 (standard library only) for the tools.
- Made for Claude Code. We have not tested it in Cowork or claude.ai, and plugin switches are not available in Cowork projects.
- Profiles may suggest companion plugins by name, such as Unity's own skills and frontend-design. Third-party ones are not made or endorsed by us, and nothing is installed without your yes.
- The clarity rule (Claude asks first when a requirement is new) is advice to Claude, not a blocking hook.
- Privacy: see [PRIVACY.md](PRIVACY.md).

## Tests

```
python kit/tools/smoke_test.py
```

Other suites are in `kit/tools/` (such as `test_hooks.py`, `test_plan.py`, `test_programs.py`, `test_safety.py`, `test_card.py` and `test_siblings.py`). Each exits 1 on any failure.

## Support

Ask a question or report a problem on the [issues page](https://github.com/Byterive/kickoff/issues). Don't put private data in a public issue.

## Licence

License: MIT. Copyright (c) 2026 Junaid Iqbal (Byterive).

Unity and NetSuite are trademarks of their owners; this project is not affiliated with them.

*Independent project by Byterive. Not affiliated with or endorsed by Anthropic.* · [byterive.com](https://byterive.com)
