---
title: kickoff-lite privacy policy
summary: What kickoff-lite reads, writes and sends, how long data is kept, and how to contact us.
keywords: [kickoff-lite, privacy, data, policy]
status: confirmed
updated: 2026-12-29
---

# kickoff-lite privacy

This page says what kickoff-lite does with your data. It applies to version 1.0.0 and later, until a newer version of this file replaces it. Date: 2026-12-29.

kickoff-lite is text only. It holds instructions that Claude follows, and no program of its own.

## What it reads
The files in the project folder where you start it, its own instruction files, and the latest commit and the list of changed files from git. The setup, the audit and the `verifier` agent are told not to open files that hold secrets. The commands kickoff, audit, wrapup and reindex may read and search files without asking you each time. That permission is not limited to the project folder, although the instructions ask only for project files. Deny rules in your own Claude settings still apply.

## What it writes and where
Only files in your project folder: `PROJECT_BRIEF.md`, `PROJECT_STATUS.md`, `DECISIONS.md`, `REQUIREMENTS.md`, `NEXT.md`, `CLAUDE.md`, `.gitignore`, the `INDEX.md` files, a missing header in your notes after your yes, the project folders, your project's own notes at wrap-up, a report in `results/` when you log a trading test, scripts and notes when you ask the `netsuite-engineer` agent for them, `.kickoff/profile.md` for a custom profile, and `_audit/` for an audit. The setup shows the list first and writes after your yes. At wrap-up Claude runs the commands under "How to verify" in your `CLAUDE.md`, the `verifier` agent runs your project's own build, test and lint commands, and the `netsuite-engineer` agent can run commands too. Those commands can write files of their own.

## What it sends and to whom
kickoff-lite sends nothing anywhere and adds no connection. Its commands run inside Claude, so what Claude reads in a session is handled by Claude like any other session text.

## How long data is kept
The files stay in your project folder until you delete them. kickoff-lite keeps nothing outside the project.

## Who it is for
We do not design kickoff-lite for people under 18, and we do not knowingly collect data from them.

## Other software
kickoff-lite runs inside Claude. Claude and the other tools it works with handle your data under their own terms. This page covers only kickoff-lite.

## Contact
Use the contact details on [byterive.com](https://byterive.com), or open an issue at [github.com/Byterive/kickoff/issues](https://github.com/Byterive/kickoff/issues). Don't put private data in a public issue.

*Independent project by Byterive. Not affiliated with or endorsed by Anthropic.* · [byterive.com](https://byterive.com)
