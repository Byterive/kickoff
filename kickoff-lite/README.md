# kickoff-lite

Start a project, and pick it up again in the next session.

This is the text-only edition of kickoff. It has no scripts and no hooks: Claude does the work by following written steps. The full edition, with a health check, undo, upgrade, plugin switches and plan tracking, is on the [Byterive kit page](https://github.com/Byterive/kit).

Made by [Byterive](https://byterive.com).

NetSuite and integration studio. We connect business systems and share our tools.

Version 1.0.3 · MIT · Made for Claude Code

## What it does

`/kickoff-lite:kickoff` asks you a few questions about your project. Then it shows you the files it wants to create, and writes them after your yes: a brief, a status page, a decisions log, a list of requirements, a `PROJECT_RULES.md` with the working rules, a `.gitignore`, index files and a note for the next session. It creates a project folder only when there is something to put in it. The next day, `/kickoff-lite:resume` reads that note and the rules, and shows the next 3 steps.

## Try it

1. `/kickoff-lite:profiles` lists the project types it knows.
2. `/kickoff-lite:kickoff utility --dry-run` goes through the setup and writes nothing.
3. `/kickoff-lite:kickoff` starts the real setup.

## Commands

| command | what it does | what it writes |
|---|---|---|
| `/kickoff-lite:kickoff <profile>` | sets up a project; `--dry-run` writes nothing, `--plan-only` stops after the brief and the decisions log | the project files, after your yes |
| `/kickoff-lite:resume` | shows where the last session stopped and the next 3 steps | nothing |
| `/kickoff-lite:checkpoint` | saves the state in the middle of a session | `NEXT.md`, `PROJECT_STATUS.md`, and new requirements and decisions |
| `/kickoff-lite:wrapup` | saves knowledge and decisions, runs the checks under "How to verify" in `PROJECT_RULES.md` (without that file, those your project's documentation names), and writes the note for the next session | the project's notes, `PROJECT_RULES.md` when you corrected Claude, and the `INDEX.md` files |
| `/kickoff-lite:status` | summarizes the status page | nothing |
| `/kickoff-lite:audit <profile>` | lists what an existing project holds | only the folder `_audit/` |
| `/kickoff-lite:reindex` | rewrites the `INDEX.md` files and checks file sizes and headers | the `INDEX.md` files; a missing header only after your yes |
| `/kickoff-lite:profiles` | lists the project types | nothing |

Project types: backend (also `backend-go`, `backend-node`, `backend-rust` and `backend-python`), frontend (also `frontend-react` and `frontend-vue`), data research, utility, personal utilities, mobile app, desktop app, Unity, NetSuite, or your own.

One agent is included. `netsuite-engineer` helps with NetSuite scripts. It reads and writes files and runs no commands.

`NEXT.md` can start with up to 5 pinned rules that you approved. Checkpoint and wrap-up are told to keep them word for word, and resume repeats them. They are reminders to Claude, not a lock.

## This edition or the full one

| | kickoff-lite | kickoff |
|---|---|---|
| Setup, resume, checkpoint, wrap-up, status, audit | yes | yes |
| Index files and size checks | Claude reads and writes them, so check the result in large projects | done by a script |
| Health check, undo, upgrade | no | yes |
| Switching plugins on and off per project | no | yes |
| Plan with dates, project cards | no | yes |
| Working rules that Claude loads by itself in every session | no | yes |
| Agent that checks the work before you call it done | no | yes |
| Claude plugin project type | no | yes |
| Trading research project type, its test log and review agent | no | yes |

Both use the same project files, except `PROJECT_RULES.md`, which only this edition uses. You can change edition later, but the full one does not read that file: ask Claude to move your rules over. Use one of them, not both. To change, remove this one and follow the steps on the [kit page](https://github.com/Byterive/kit).

## Limits

- There is no undo command. The setup lists every file it creates and never overwrites one.
- Made for Claude Code. We have not tested it in Cowork or claude.ai.
- The rules in `PROJECT_RULES.md` are advice to Claude. They do not block anything. Claude reads them when you use resume, checkpoint or wrapup, not by itself in other sessions.
- Privacy: see [PRIVACY.md](PRIVACY.md).

## Support

Ask a question or report a problem on the [issues page](https://github.com/Byterive/kickoff/issues). Don't put private data in a public issue.

## Licence

License: MIT. Copyright (c) 2026 Junaid Iqbal (Byterive).

Unity and NetSuite are trademarks of their owners; this project is not affiliated with them.

*Independent project by Byterive. Not affiliated with or endorsed by Anthropic.* · [byterive.com](https://byterive.com)
