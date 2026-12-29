---
title: kickoff privacy policy
summary: What kickoff reads, writes and sends, how long data is kept, and how to contact us.
keywords: [kickoff, privacy, data, policy]
status: confirmed
updated: 2026-12-29
---

# kickoff privacy

This page says what kickoff does with your data. It applies to kickoff version 1.8 and later releases, until a newer version of this file replaces it. Date: 2026-12-29.

## What it reads
The files in the project folder where you start it, and `~/.claude/kickoff/config.json` for your settings. For the health check, the plugin switches, the companion plugin list and the index rebuild it also reads, under `~/.claude`: the list of installed plugins, the plugin and skill folders, your user `settings.json`, `kickoff/always.json` and `kickoff/trust.json`. Only when you set them up, it also reads: the card, `plan.json` and last commit time of each folder listed in `.kickoff/siblings.json` (`/kickoff:siblings`, read only); with the opt-in schema 2 card (`--schema 2` or a `.kickoff/card_schema` file), the `git log` dates of lines in `OPEN_QUESTIONS.md` and `PROJECT_STATUS.md` (read only, local, nothing is sent); the hub folders listed in `.kickoff/programs.json`; and your saved profiles in `~/.claude/kickoff/profiles/`.

## What it writes and where
In your project folder: `CLAUDE.md`, `PROJECT_STATUS.md`, `DECISIONS.md`, `NEXT.md`, `.gitignore`, a git hook, plan files, the `INDEX.md` files, the project's plugin on and off list, and `.kickoff/card.json` (a short summary of the project, git-ignored, written by `/kickoff:card`, the checkpoint and the wrap-up). After your yes, kickoff also writes message files in a program hub folder listed in `.kickoff/programs.json`, and that folder can be outside the project. When you set up a folder as a program hub, it adds the missing hub files in that folder. `/kickoff:new-profile --write` saves a profile in `~/.claude/kickoff/profiles/` when you ask, and never overwrites one. `/kickoff:upgrade` lists changes first and writes only after your yes. It adds what is missing, can repoint old kit references in `CLAUDE.md` and refresh `.kickoff/kit/` copies you have not edited, and with `--refresh-tools` replaces the tool copies in `tools/` after saving the old ones in `.kickoff/backup/`. `/kickoff:doctor --repair` removes stale plugin install records from `~/.claude/plugins/installed_plugins.json`, outside the project, after saving a copy of that file next to it.

kickoff registers no Claude Code hooks. `/kickoff:reindex` and `/kickoff:wrapup` rebuild the `INDEX.md` files when you run them, with the `build_index.py` bundled with the plugin; they run a project's own `tools/build_index.py` only after you read that exact file and approved it with `/kickoff:trust`, and any edit to the file removes the approval. The folder `kit/guards/` holds four optional Python scripts (block common recursive forced deletes, block a Claude co-author line in a commit, rebuild `INDEX.md` after each turn, keep the handoff when Claude Code compacts a session). They run only if you add them to your own Claude Code settings yourself; `KICKOFF_DISABLED_HOOKS` (`rmrf`, `coauthor`, `reindex`, `compact`, comma-separated) turns them off again. The compaction guard works only in a kickoff project: before a compaction it tells Claude what the summary must keep; after it, it reads `NEXT.md`, the latest commit id and date and the list of uncommitted files, and shows them to Claude. It writes no files.

## What it sends and to whom
kickoff has no network code of its own and sends nothing anywhere. Its commands run inside Claude Code, so what Claude reads in a session is handled by Claude Code like any other session text. kickoff adds no separate connection.

Some profiles suggest companion plugins by name. Nothing is installed without your yes.

## How long data is kept
The files stay in your project folder until you delete them. Outside the project, kickoff keeps only what you ask for: saved profiles in `~/.claude/kickoff/profiles/`, messages you approved in a program hub folder, and, after your yes to `/kickoff:trust`, a sha256 record of your project's `tools/build_index.py` in `~/.claude/kickoff/trust.json`. `/kickoff:trust --revoke` removes that record. After `/kickoff:doctor --repair`, the copy `installed_plugins.json.bak` stays next to the original until you delete it.

## Who it is for
We do not design kickoff for people under 18, and we do not knowingly collect data from them.

## Other software
kickoff runs inside Claude Code. Claude Code and the other tools it works with handle your data under their own terms. This page covers only kickoff.

## Contact
Use the contact details on [byterive.com](https://byterive.com), or open an issue at [github.com/Byterive/kickoff/issues](https://github.com/Byterive/kickoff/issues) for questions and problem reports. Don't put private data in a public issue.

*Independent project by Byterive. Not affiliated with or endorsed by Anthropic.* · [byterive.com](https://byterive.com)
