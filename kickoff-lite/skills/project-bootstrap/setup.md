---
title: Setup steps
summary: The steps Claude follows to set up a project with kickoff-lite, from the state check to the first report.
keywords: [setup, bootstrap, interview, profile]
status: confirmed
updated: 2026-12-29
---

# Setup steps

"Me" and "I" are the user. `profiles/`, `templates/` and `examples/` are in the folder of this skill, not in the project.

## 1. Look first
1. Look for uncommitted changes in git. If there are any, ask me to commit or to confirm that I have a backup, before you create anything. If this is not a git repository, say so and ask the same about a backup.
2. If PROJECT_STATUS.md exists, the project is already set up. Suggest `/kickoff-lite:resume` and stop.
3. If the folder has files but no `_audit/`, offer the project-audit skill first. If I say no, continue, and mark as UNKNOWN what you do not know.
4. If `_audit/` exists, use it to fill the brief and the status page.

## 2. Brief
Read PROJECT_BRIEF.md. If it is missing, ask me at most 5 questions: the goal, the profile, the sources, what Claude must never do in this project, and the next steps. Draft the brief from `templates/PROJECT_BRIEF.template.md` and show it to me. Three filled examples are in `examples/`.

With `--plan-only`: after my yes, write PROJECT_BRIEF.md, and DECISIONS.md with a section "Unresolved decisions" for every open choice that changes the scope. Then stop.

## 3. Profile
Use `profiles/<PROFILE>.md`. If the project has a `.kickoff/profile.md`, tell me, and ask which of the two to use. The old name `go-backend` means `backend-go`. When a profile says `extends: <name>`, read that one too: it holds everything the first one does not repeat. For `custom`, follow `profiles/custom.md`.

Offer the profile's "Default phases" as the first phases of the project. I can change them or skip them. Do not guess dates.

If something is missing or contradictory, ask at most 5 more questions, with your recommendation for each. Wait for the answers.

## 4. Show the list
First read the templates and work out the lines for .gitignore, so that the list is exact.

List every file and folder you will create, and every line you will add to an existing file. With `--dry-run`, stop here. Otherwise wait for my yes.

## 5. Write
Leave an existing file as it is, unless a line below says to add to it.

1. **Folders** from the profile's skeleton. Skip a folder that has nothing to hold yet.
2. **PROJECT_BRIEF.md**, as I approved it.
3. **PROJECT_STATUS.md** in the project root: front matter, the phases, the tables of the profile, and the four sections of `templates/status-sections.template.md`. Fill those only with what you find in the project, name the file it came from, and mark it GUESSED until someone has run it. Write UNKNOWN for the rest.
4. **DECISIONS.md**, **NEXT.md** and **REQUIREMENTS.md** from `templates/`. Set today's date and keep `saved: wrapup` in NEXT.md. Leave the pinned rules out of NEXT.md until I name one.
5. **PROJECT_RULES.md** from `templates/project-rules.template.md`, with the profile name and my answer to "never do". Fill "How to verify" only with commands you find in the project, such as in a README, a build file or a CI file, and name that file. Never invent a command. Add the block of `templates/clarity-rule.md`. If a PROJECT_RULES.md exists, show me the sections that are missing and add them only after my yes.
6. **.gitignore**: the usual lines for this type of project, for its languages, tools and build output, for editors, and always for files that hold secrets, such as passwords, keys and signing files. If the file exists, add only the missing lines. If git already tracks a file that may hold secrets, add its line anyway and tell me: the line does not remove it from git.
7. **INDEX.md** files, in the form the index-and-budget skill gives. Create only the ones that do not exist yet, and do not change any other file.

Every .md file you write, except README.md and INDEX.md, starts with title, summary (one specific sentence), keywords, status and updated (YYYY-MM-DD).

Never read files that hold secrets, not even to check them. Write down only where a secret is kept.

## 6. Report
Show me the list of files you created or changed, the open questions as a numbered list, and what is still UNKNOWN. Say that nothing was committed, and that Claude reads PROJECT_RULES.md with resume, checkpoint and wrapup, not by itself in other sessions. Then stop: project work starts when I say so.
