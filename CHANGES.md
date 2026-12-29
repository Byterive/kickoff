---
title: Changes in 1.8.0, 1.7.0, 1.6.1, 1.6.0, 1.5.0, 1.4.6, 1.4.5, 1.4.4, 1.4.3, 1.4.2, 1.4.1, 1.4.0 and 1.3.0
summary: What changed in kickoff 1.8.0 (pinned rules in NEXT.md, an optional compaction guard, NetSuite environments table), 1.7.0 (no Claude Code hooks registered, listing icon and links), 1.6.1 (guidebook found without a PATH bin/ folder, author name Byterive, shorter README), 1.6.0 (three file-handling fixes, corrected wording and the opt-in card schema 2), 1.5.0 (program hubs, project card, sibling view, saved profiles, trust for the Stop hook, idea2spec), 1.4.1 (safety fixes from the guidebook project), 1.4.0 (clarity rule, requirements ledger, status sections) and 1.3.0 (defect fixes D1 to D10 and the shared plan file), files created and changed, behaviour changes, decisions taken, and how to update the installed plugin.
keywords: [changes, release, 1.8.0, pinned rules, compaction, 1.7.0, guards, 1.6.1, 1.6.0, schema 2, 1.5.0, programs, hub, card, siblings, trust, idea2spec, 1.4.1, 1.4.0, 1.3.0, clarity, requirements, plan, hooks, proj_toggle]
status: confirmed
updated: 2026-12-29
---

# kickoff 1.8.0 changes (2026-12-29)

- New optional guard `kit/guards/compact_handoff.py`, for kickoff projects only. Before a compaction it tells the summary what to keep; after it, it shows Claude `NEXT.md` (quoted as project data, cut at 5,000 characters) and the live git state. It writes no files and does not record decisions or tasks itself. The plugin does not register it: GUIDE.md ("Optional guards") shows the settings to add. Off switch: `KICKOFF_DISABLED_HOOKS=compact`. Tests: `kit/tools/test_compact_hook.py`.
- NEXT.md can hold a `**Pinned rules:**` section: at most 5 rules you approved. `/kickoff:checkpoint` and `/kickoff:wrapup` are told to keep it word for word, and `/kickoff:resume` restates it.
- The `netsuite` profile has an Environments table: account alias, sandbox or production, auth id name, and where the credentials are kept. Account IDs still stay out of the files.
- `/kickoff:plugins` points to `claude plugin details <name>` for a plugin's estimated token cost.
- Setup finds guidebook through the installed plugin's `scripts/guidebook` when no `guidebook` command is on PATH, as the doctor and the wrap-up already do.
- GUIDE.md and README say that kickoff is not tested in Cowork or claude.ai; GUIDE.md said it installs there.

# kickoff 1.7.0 changes (2026-12-28)

- The plugin registers no Claude Code hooks: `hooks/hooks.json` is gone. The plugin directory accepts command hooks only from Verified organizations, and claude.ai chat mostly ignores them.
- The three hook scripts moved to `kit/guards/` as optional guards. GUIDE.md ("Optional guards") shows how to add them to your own settings.
- `INDEX.md` files are rebuilt by `/kickoff:reindex` and `/kickoff:wrapup` (as before); there is no automatic rebuild after each turn unless you add the Stop guard. `/kickoff:trust` now governs those commands.
- `/kickoff:doctor` reports the co-author block from the git `commit-msg` hook (or `.kickoff/attribution.json`), and warns when neither is set up.
- plugin.json: `icon` (a square 1024x1024 PNG in the assets folder), `supportUrl` and `documentationUrl` for the directory listing; the description says "optional safety guards" instead of "safety hooks".
- README: a "Made by Byterive" line and a Support section.
- The backend-node profile names the project's own `tsc` and `eslint` instead of an unpinned `npx` call.
- Tests: `test_hooks.py` checks the guards in their new folder and that the plugin registers no hooks; R40 and R49 follow the new doctor messages.

# kickoff 1.6.1 changes (2026-12-10)

- The doctor and the guide prompts find guidebook through the installed plugin's `scripts/guidebook` (run with python) when no `guidebook` command is on PATH. guidebook 0.3.1 has no `bin/` folder, so it is no longer on PATH.
- The plugin author name is Byterive.
- The README is shorter: the per-command detail is in the kit how-to (linked from the README).

# kickoff 1.6.0 changes (2026-12-09)

1.6.0 is one release: the 1.5.1 fixes (never released on their own) and card schema 2, which is opt-in. Schema 1 stays the default and is unchanged, so the card pin (`b7e4d5f`) of DevHarbor and Core still holds; a reader that knows only schema 1 ignores a schema 2 card (`schema-newer`).

## Fixes (first prepared as 1.5.1)

| fix | what changes |
|---|---|
| undo and a linked record | `/kickoff:undo` and its snapshot and record steps refuse to run, and change nothing, when `.kickoff/before.json` or `.kickoff/manifest.json` is a symlink, junction or hard link |
| non-English file names | the tools write their output as UTF-8, so a name the Windows code page cannot show no longer stops a script; the doctor reads that output the same way |
| nested repositories | the index and budget scripts leave a subfolder with its own `.git` (also a submodule or worktree) alone and name it in their output; `INDEX.md` files already inside it stay |
| wording | texts about the card, `/kickoff:siblings`, `plugins undo` and `hub-init` now say what the code does: the card's path and secret patterns (schema 1) do not catch every one, `undo` reverses only the last write, `hub-init` writes only with `--apply`. No behaviour change |

## Card schema 2 (opt-in)

| change | detail |
|---|---|
| card schema 2 (`kit/CARD_SCHEMA_2.md`, `kit/card.schema2.json`) | adds optional `since` (blockers and questions), `owner_actions` (`decide`, `test`, `approve`) and `deadlines`, and six wider privacy patterns: a path or a secret inside a sentence is now caught (paths such as `src/app/main.py` or `/home/x/y`, secret file names, `password: ...`, known key shapes). A wrong `since` drops that key only; a wrong deadline date or action kind drops that entry |
| opt-in generator | `/kickoff:card --schema 2`, or a `.kickoff/card_schema` file holding `2`. `since` is the first-seen commit date (left out when unknown, never guessed); `deadlines` come from the front matter `deadline` and `target_date`; `owner_actions` from a `**Waiting on you:**` section in NEXT.md. An entry that breaks a privacy rule is left out with one `WARN: left out ...` line (section, rule, file, line, never the text) |
| doctor and siblings | `/kickoff:doctor` and `/kickoff:siblings` read a schema 2 card; a schema 3 card is still `schema-newer` |
| wrap-up, checkpoint, NEXT template | the wrap-up keeps or adds the `**Waiting on you:**` section with dates; the checkpoint keeps it; the NEXT template carries a hint (a comment, ignored by the card) |
| tests | `test_card2.py` (11 fixtures in `kit/tests/card2/`, pattern checks) and `test_card2_gen.py`; the schema 1 fixtures and tests are unchanged |

Existing projects get the new wrap-up text only after `/kickoff:upgrade`, and a project keeps its old copies in `tools/` until `/kickoff:upgrade --refresh-tools`. The schema 1 card does not catch the extra paths and secrets; use schema 2 for that.

Version bumped from 1.5.0 to 1.6.0 (1.5.1 was never released).

# kickoff 1.5.0 changes (2026-12-08)

Program hubs. These are optional, and a project without `.kickoff/programs.json` sees no change. Contract:
`kit/PROGRAMS_CONTRACT.md`, the same rules as DevHarbor, which reads and writes hubs.

| change | detail |
|---|---|
| contract | `.kickoff/programs.json` `{"hubs": [{"path", "member"}]}` in a member project, written only by the member's own Claude. Covers the hub's `program.json` rules (schema 1, kind `devharbor-hub`, two levels, goal owner is the program or a sub-program), shared ids such as `BRAND-D1` adopted by id, and immutable message files whose status is derived (open, answered, closed or info) |
| `/kickoff:resume` | a "Program inbox" per hub lists the open requests and decisions addressed to this member, its sub-programs or `all`, plus the hub goals that link this project's plan items. Read only. A missing hub or a bad file gives one warning line |
| `/kickoff:wrapup` | new step 13: asks first, then writes each answer, close or new item as a NEW file in `<hub>/messages/` (exclusive create, one second later on a collision). It never edits the hub's `program.json`, `DECISIONS.md` or `REQUIREMENTS.md`, or another member's files. Steps 14 to 16 were 13 to 15 (the card step was added after them, so the final summary is now step 17) |
| `/kickoff:doctor` | WARN when a hub path is missing, the hub's `program.json` is not a devharbor hub, or the member key is not in its members. INFO when the hub file has problems |
| hub template | `kit/templates/program-hub/`. Under profile `custom`, the "Program hub" question runs `programs.py hub-init`, which adds only what is missing (DECISIONS.md, REQUIREMENTS.md, `programs/<sub>/README.md`, `messages/`, `prompts/README.md`, the CLAUDE.md rule, and `messages` in budgets `skip_dirs`). It never creates or overwrites `program.json` |
| tools | `kit/tools/programs.py` (`inbox`, `write`, `check`, `hub-init`, `validate-hub`, `messages`) and `programs_lib.py`, stdlib only. `upgrade.py --refresh-tools` copies them into members |
| fixtures | `kit/tests/programs/`: one valid hub with 21 message files (each type, missing reply_to, duplicate id, no front matter, bad id, from, to and type), 3 valid and 23 invalid hub files, and `expected.json` (`{"valid": bool}` per hub file, status or `"ignored"` per message). Checked against DevHarbor's validator and reader with no differences. `test_programs.py` runs from `smoke_test.py` |
| project card schema | `kit/CARD_SCHEMA.md` (schema 1, frozen), `kit/card.schema.json` (draft 2020-12), `kit/examples/card.example.json`, 19 fixture cases in `kit/tests/card/` with `expected.json` per case and a README that states the pin method, and `kit/tools/test_card.py` (run from `smoke_test.py`). Schema and fixtures only. The card, `.kickoff/card.json`, is git-ignored; the generator, the wrap-up and checkpoint steps and the doctor checks are the next three rows |
| card generator | `kit/tools/card.py` and `/kickoff:card` build `.kickoff/card.json` from the project's own files: state, phase and next steps from `.kickoff/plan.json` (or the `project_status` and `next` keys), blockers from `blocked_by`, open questions from `OPEN_QUESTIONS.md`. It checks its own output against the card privacy rules and writes nothing when a text breaks one (paths, secrets, e-mail addresses); it adds the card to `.gitignore`. Without `--apply` it only previews. A folder name with 32 or more letters or digits in a row is refused, because the schema's secret rule matches it. The validator moved to `kit/tools/card_lib.py`; `test_card.py` and `test_card_gen.py` (60 checks) use it |
| card refresh | `/kickoff:wrapup` (new step 16, the final summary is now step 17) and `/kickoff:checkpoint` (new step 4) run `card.py --apply` after the status files are final and report its one line. `NO CARD`, `REFUSED` or `ERROR` is reported and never stops the wrap-up or the checkpoint. A project needs `/kickoff:upgrade` to get the new wrap-up steps |
| card doctor checks | `/kickoff:doctor` checks `.kickoff/card.json` when it exists (nothing otherwise): OK when it passes the card schema and privacy rules; WARN naming the broken rules (never the text), when the card is not in `.gitignore`, or when git tracks it; INFO when it is more than 24 hours older than PROJECT_STATUS.md or NEXT.md. A card path that is not a regular file is a WARN. The check needs the plugin's `card_lib.py` (it reads `card.schema.json` beside the plugin's kit folder, so it is not copied into projects); without the plugin it prints one INFO and skips. Run `/kickoff:upgrade --refresh-tools` to get the check in a project's own `tools/doctor_extra.py` |
| sibling view | `/kickoff:siblings` (`kit/tools/siblings.py`) shows the cards of the projects listed in `.kickoff/siblings.json` (`{"paths": [...]}`, at most 50, relative or absolute): one line each with state, phase, first next step, blocker and question counts, stale or fresh (the sibling's last commit more than 24 hours after its card), and a `Warnings:` line (missing folder, no card, a card that cannot be read, a repeated repo name, a step or question reference that is broken, unchecked or unknown). Read only: it reads those folders' card, `plan.json` and last commit time, writes nothing, never shows folder paths, hides the text of a card that contains a path, an e-mail address or a secret-like value, prints every card text as one cleaned line (control, escape and bidi characters removed), never runs a listed folder's git signature program, and reads `plan.json` and `siblings.json` with size limits. The card reader moved to `card_lib.py` so the sibling view and the schema tests share one set of rules; `test_siblings.py` has 42 checks |
| `/kickoff:idea2spec` | New command and `kit/tools/idea2spec.py` (stdlib, read only). `status` says whether the idea2spec plugin is installed here, off in this project or missing (the install command comes from `~/.claude/kickoff/config.json` or an installed copy, never guessed, and runs only after your yes) and lists each `idea2spec/<slug>/` folder with its verdict and whether its spec is READY (GO, GO (unaudited) or override). `brief --slug` prints the goal, audience, success metrics, MVP scope, Must features and risks of a READY spec as data, with control characters stripped, nothing written; links and junctions, bad slugs and files over 400 KB are refused. The command uses it as the first draft of `PROJECT_BRIEF.md` and then continues like `/kickoff`; CLARIFY, KILL and PARK stop there. `companions.py` gains `plugin_state()`, which `status()` now uses. A spec is READY only when its verdict matches 01-decision.md (GO or GO (unaudited)); only an explicit `override` may differ. A last Gate B verdict of KILL (the real test failed) is not READY either, except for an override. Verdict words must match whole (`GOOD` or `go not` are UNKNOWN) and a repeated verdict key is a conflict. Tests: `test_idea2spec.py` (62 checks) |
| saved profiles listed | Profiles you saved in `~/.claude/kickoff/profiles/<name>/` (and a project's own `.kickoff/profile.md` and `.kickoff/profiles/`) were found only when you typed the exact name. `profile_lib.discover()` now lists all three places (project, user, built-in) with source, name and the profile's summary line; `python kit/tools/profiles.py list [--json]` prints the list, `/kickoff:profiles` adds a saved section, and `/kickoff` and `/kickoff:audit` with no profile show a numbered list: saved first, then the built-ins, then custom (new). The same name in two places is shown twice and the one that is used is marked (project beats user beats built-in, as before); a broken or empty saved profile is listed as unreadable with the reason. Read only: it never writes, moves or deletes a saved profile, and the list shows no folder paths. `/kickoff <saved-name>` works as before. `test_profiles.py` has 49 checks. A project that keeps DECISIONS.md or REQUIREMENTS.md under `docs/` still gets the "missing" warnings; the setup prompt now says so |
| doctor without git | `/kickoff:doctor` no longer stops with a traceback when git is not installed: the git checks (unresolvable commit hashes, stale NEXT.md, absolute paths in tracked files) are skipped and the rest runs. With git installed the output is unchanged. `test_doctor_git.py` has 4 checks. Run `/kickoff:upgrade --refresh-tools` to get it in a project's own `tools/doctor.py` |
| Stop hook trust | the `reindex` Stop hook no longer runs a project's own `tools/build_index.py` automatically. It runs the copy bundled with the plugin; the project's own script runs there only after you trusted that exact file: `/kickoff:trust` (or `python <plugin>/kit/tools/trust.py <project>`) shows its source and hash, and records the hash only after your yes (`--apply --sha256 <the hash shown>`: it refuses if the file changed since you read it, and refuses a `tools/` folder or script that is a link or junction) in `~/.claude/kickoff/trust.json` (outside the project), `--revoke` removes it. Any edit to the script makes it untrusted again. `/kickoff:doctor` warns when the local script differs from the plugin's copy and is not trusted, and now runs the plugin's own doctor, index and budget scripts (the project's `tools/budgets.json` is read as data; its own `build_index.py` runs only when trusted), so a cloned repo's `tools/` code never runs from it. `/kickoff:reindex`, `/kickoff:wrapup`, `/kickoff:checkpoint`, `/kickoff:resume`, `/kickoff:status` and the setup prompts do the same: they run the plugin's `plan.py`, `programs.py`, `doctor.py` and the new `reindex.py` (plugin index and budget scripts; the project's own `build_index.py` only when trusted), not the project's `tools/` copies. A project that has its own `.kickoff/kit/WRAPUP_PROMPT.md` follows that file, and an older one can still run the `tools/` copies. The git pre-commit hook that setup installs still runs those copies. The "Before ending" rule that setup writes into `CLAUDE.md` now points to `/kickoff:reindex`. Projects that customized the script keep working but the hook uses the bundled copy until they trust it. `trust_lib.py` is a refreshed tool; `trust.py` is deliberately not copied into projects |
| undo and secret files | `/kickoff:undo` also removes `.git/hooks/pre-commit` when it is identical to the hook setup installs; any other or edited hook is kept and reported. The undo snapshot and record never read secret files (`.env`, `.env.*`, `*.pem`, `*.key`, `secrets/`), and `.kickoff/before.json` is added to the ignore rules. In a project set up earlier, `/kickoff:upgrade` adds that ignore line; an existing `before.json` is not changed |
| undo path safety | `undo.py` checks every path in `.kickoff/manifest.json` before it hashes or deletes anything. A path that is absolute (leading slash, drive letter, or a drive-relative `C:name`), has an empty, `.` or `..` segment, contains a control character, resolves outside the project, or passes through a link (or is one itself) makes undo REFUSE the whole run, dry run included, and change nothing; the same goes for a manifest that is not a record with a `created` table, a hash that is not text, or a `.kickoff` folder that is itself a link. The path is checked again right before each delete, and empty-folder cleanup never touches a link |

Version bumped from 1.4.6 to 1.5.0.

# kickoff 1.4.6 changes (2026-11-14)

| change | detail |
|---|---|
| README | "Try it" section, a Privacy line, images in `assets/`, a trademark line for Unity and NetSuite, and the health-check wording: the doctor prints OK, WARN, FAIL and INFO lines |
| privacy | `PRIVACY.md` added |
| doctor command | `commands/doctor.md` names the OK, WARN, FAIL and INFO lines |
| guide contract | `kit/GUIDE_CONTRACT.md` wording about the guidebook hub corrected |
| safety hook | `hooks/block_rm_rf.py` carries a comment that the hook only reads and blocks command text; no behaviour change |
| local folder | `.claude/` (per-project plugin on/off list) is git-ignored |
| test fixture | the safety test fixture uses `noreply@example.com` |
| release archive | `.gitattributes` no longer holds export-ignore lines; this repository holds release files only |

# kickoff 1.4.5 changes (2026-11-12)

| change | detail |
|---|---|
| companion list trimmed | Presets and profile companion lines no longer suggest a withdrawn plugin |
| export-ignore | `.gitattributes` keeps bootstrap files out of the release archive (dev repo only; the release repo has none since 1.4.6) |
| new built-in profile `claude-plugin` | for Claude Code plugins/mods in TypeScript: `kit/profiles/claude-plugin.md`, minimal preset, gitignore |
| profile families | a secondary profile says `extends: <main>`; `kit/tools/profile_lib.py` resolves it for plan.py, proj_toggle.py, check_budgets.py, upgrade.py. Sections: a secondary replaces the main's, except Never do, Known pitfalls, VS Code and Companion plugins, which are merged. Families: `backend` (`backend-go`, `backend-python`, `backend-rust`, `backend-node`; `go-backend` stays an alias), `frontend` (`frontend-react`, `frontend-vue`), `data-research` (`trading-research` now extends it), `utility` (`personal-utilities` now extends it); existing names and content are unchanged. `.kickoff/budgets.json` and `.gitignore` keep generated INDEX.md files out of this repo |
| VS Code sections | every profile has `## VS Code` (extensions, settings); `kit/tools/vscode_ext.py` builds `.vscode/extensions.json` after approval (merge, no overwrite, skips unverified ids, never installs); `.vscode/extensions.json` is no longer git-ignored |
| companion plugins | `## Companion plugins` per profile (plugin names only); `kit/tools/companions.py` reports installed, off or missing and the install command; install runs only after the user agrees |
| new commands | `/kickoff:profiles` (families and aliases), `/kickoff:new-profile` (draft a profile from a finished project), `/kickoff:undo` (removes what bootstrap created while unchanged; uses `.kickoff/before.json` and `manifest.json`) |
| doctor | `doctor_extra.py`: profile changed since setup (stamp in `.kickoff/profile.stamp.json`), missing companion plugins, `profile_lib.py` missing from tools/ |
| tooling | `upgrade.py` split (`upgrade_lib.py`, 386 lines, was 462); `check_profiles.py` linter; `test_families.py`; GitHub Actions workflow runs the smoke test on Windows and Linux |
| `/kickoff:checkpoint` | light mid-session save (command only): always NEXT.md (`saved: checkpoint`) and PROJECT_STATUS.md, REQUIREMENTS.md and DECISIONS.md only if something new; plan.py for step status, never planned dates or priority; no reindex, budgets, knowledge capture or commits; warns about uncommitted changes; wrap-up now writes `saved: wrapup` and `/kickoff:resume` reports a checkpoint save |
| Claude contribution line option | setup step 4f asks Yes/No (default No); `kit/tools/attribution.py` writes `.kickoff/attribution.json` and the CLAUDE.md Git rule (both the Co-Authored-By trailer and the PR Generated-with line); no git hook; the plugin's co-author hook and `/kickoff:doctor` read the file, so a project that chose Yes is no longer blocked. Tests in `test_hooks.py` |
| repo | PROJECT_BRIEF.md, DECISIONS.md, REQUIREMENTS.md, PROJECT_STATUS.md, NEXT.md and `_audit/` for this repo itself |

Version bumped from 1.4.4 to 1.4.5.

# kickoff 1.4.4 changes (2026-11-10)

Cleanup before the public launch.

| change | detail |
|---|---|
| tracking tiers are `none`, `fields` and `plan` | the extra project-viewer tier and its `.kickoff/project.json` are gone; an older tier name in `fields.json` is read as `fields` (or `plan` when the file has `"plan": true`) and nothing is rewritten |
| your own always-keep plugins | `~/.claude/kickoff/always.json` (`{"keep": ["name"]}`) is added to the kit's list on your machine only; the kit's `_always.json` keeps only `kickoff`, and the trading-research preset no longer names a plugin |
| internal references removed | docs no longer point at private notes or project names |

# kickoff 1.4.3 changes (date UNKNOWN, before 2026-11-10)

Found by the guidebook session.

| issue | fix | test (`kit/tools/test_upgrade143.py`) |
|---|---|---|
| CLAUDE.md still pointed at a profile file outside the project | upgrade rewrites the profile reference: custom -> `.kickoff/profile.md` (no copy), built-in -> copied to `.kickoff/kit/profiles/<name>.md` (hash-tracked) and referenced there; DECISIONS.md note; doctor already flags any other outside path | custom, built-in, dry run, idempotence, doctor before and after |
| co-author warning gave no fix | doctor says whether kickoff is not installed (`claude plugin install kickoff@byterive-kit`) or installed but switched off here (`proj_toggle.py on kickoff`). Finding: re-adding a marketplace removes its plugin installs, so kickoff was truly not installed. `proj_toggle list` shows kickoff once installed | not installed, installed but off, enabled, list |
| tool copies in projects never refreshed | `upgrade.py --refresh-tools`: dry run first, saves old copies to `.kickoff/backup/<date>/`, never touches `budgets.json`; without the flag upgrade only reports which copies differ | report, dry run, apply, backup, budgets untouched, second run quiet |

# kickoff 1.4.2 changes (date UNKNOWN, before 2026-11-10)

Found by a security scan of a project.

| issue | fix | test (`kit/tools/test_privacy.py`) |
|---|---|---|
| hub path copied into `.kickoff/guide.json` | `upgrade.py` writes `"hub": ""`; the guide reads `~/.claude/kickoff/config.json` itself; contract, template and bootstrap skill updated | user config with a hub: not in the project file |
| `_audit/` holds absolute project paths | audit skill: every path relative to the project root | rule present; doctor flags absolute paths in `_audit/` |
| plugin choices (private marketplace names) in committed `.claude/settings.json` | `proj_toggle.py` writes `.claude/settings.local.json` (git-ignored; shared file only read); `list` and `pick` read both; new `localize` moves existing toggles and `Skill()` rules (dry run first); undo uses `settings.local.json.bak` | toggle, shared untouched, list, dry run, move, repeat, secret deny rule kept |
| nothing warned about any of it | doctor: tracked files with absolute local paths (file and lines, account-name note; generic placeholder user folders, `.guidebook/` and kickoff's own tools skipped) and a tracked `settings.json` naming plugins | path hits, placeholder, `.guidebook`, `_audit`, settings warning, gone after `localize`, clean project |

Not changed: existing projects keep what they have until you run `localize` or fix the files.

# kickoff 1.4.1 changes

Seven issues reported from the guidebook project on 2026-11-04.

| issue | fix | test (`kit/tools/test_safety.py`) |
|---|---|---|
| 1 index ignores the project's skip list | Finding: doctor already ran the project's own script; the stray files came from a run of the kit script from the wrong folder, which read the kit's `budgets.json`. `build_index.py` now reads the project's `tools/budgets.json` (else `.kickoff/budgets.json`), matches names and relative paths, never writes under skipped folders, never overwrites a non-generated file (also case-insensitively), refuses a folder with no `PROJECT_STATUS.md` and no `tools/build_index.py` (`--force` overrides), and `--verbose` lists created and changed files. Doctor prints which script ran, its skip list and what it created or changed. Wrap-up and the index skill say: the project's own tools, never the kit copy | skip_dirs and two existing `index.md` pages: no INDEX.md in skipped folders, no existing file modified, doctor output; kit copy run from another folder; refusal and `--force` |
| 2 guide question when a guide exists | upgrade detects `.guidebook/`, `docs/guide-src/` or a guidebook-built `docs/guide/` and prints "guide already present, built by guidebook"; doctor says the same | project with `.guidebook/`; project without a guide is still offered one |
| 3 CLAUDE.md points outside the project | upgrade rewrites only the `CLAUDE_INSTRUCTIONS.md` and `WRAPUP_PROMPT.md` references to `.kickoff/kit/` (visible in the dry run, one marker comment, one line in DECISIONS.md); doctor warns about other absolute paths and kit copies older than the kit | dry run, apply, idempotence, remaining path warning, old-copy warning |
| 4 stale hashes after a history rewrite | `kit/tools/fix_hashes.py`: `--make-map` pairs old and new commits (same trees and subjects), then `--map FILE [--apply]` fixes short and full hashes in NEXT.md, PROJECT_STATUS.md, DECISIONS.md, REQUIREMENTS.md and `.guidebook/state.json`; ambiguous short hashes are left alone; doctor warns about hashes git cannot find or no branch contains. Kickoff has no history-rewrite tool by design. Maps for the 7 repos rewritten on 2026-11-04 are next to the backup bundle | real filter-branch in a temp repo: map pairs, dry run, fix, doctor quiet, ambiguity |
| 5 line endings | upgrade writes each file with its own line ending, new files with the project's (from CLAUDE.md, then `.gitattributes` eol=crlf, else LF); copy hashes ignore line endings; `.gitattributes` template gains `*.json text eol=lf`; doctor recommends the lines | CRLF project, LF project, `.gitattributes`-decided project, idempotence |
| 6 stale handover | wrap-up step 12 recomputes "Half-done / uncommitted" from `git status --short` and the latest commit; doctor flags NEXT.md older than HEAD and "uncommitted" text on a clean tree | temp git repo |
| 7 co-author block | doctor reports whether it is active: kickoff enabled for the project, `KICKOFF_DISABLED_HOOKS` without `coauthor`, `commit-msg` hook noted if installed. The hook itself is covered by `test_hooks.py` | enabled, switched off, project turns kickoff off, hook blocks the trailer |

Not changed: tool copies already inside a project (`tools/*.py`) are not refreshed by upgrade; a project keeps the version it was bootstrapped with. Update the installed plugin with `/plugin marketplace update byterive-kit`.

# kickoff 1.4.0 changes

Requested by the user on 2026-11-04.

## New
| item | behaviour |
|---|---|
| Clarity rule | `kit/templates/clarity-rule.md`: a marked block appended to `CLAUDE.md` by `/kickoff:upgrade` (existing and new projects; on by default, `--clarity no` opts out). When a phase starts, a requirement is added or anything new needs a decision: ask first with a numbered brief (options, recommendation, question), wait for an explicit answer per number, record what it changes in DECISIONS.md, the plan and REQUIREMENTS.md, list anything dropped. Advisory; a blocking hook is deferred (R32). Also summarised in `CLAUDE_INSTRUCTIONS.md` |
| Requirements ledger | `REQUIREMENTS.md` per project (`kit/templates/REQUIREMENTS.template.md`); wrap-up step 7 updates it and traces requirements to evidence; doctor reports open requirements and unanswered questions |
| Status sections | `--sections yes`: How to run, Setup, Data and Troubleshooting headings in `PROJECT_STATUS.md`, pre-filled from the README, CLAUDE.md "How to verify" and the repo layout (a data folder, download/fetch scripts) and marked GUESSED; an existing heading is never changed; wrap-up step 6 confirms them (re-runs commands, checks data paths, records downloader parameters and settings); doctor reports "N of 4 confirmed" |
| Options file | `.kickoff/options.json` stores the two choices so upgrade does not ask again |
| Wrap-up | 15 steps (new steps 6 and 7) |
| Brief | section 13 for what you already know about running, setup, data and known problems |
| Tests | smoke test covers pre-fill, idempotence, opt-out, doctor counts, and two regression tests for earlier gaps: no drive paths in generated templates (D4) and a single wrap-up step list (D5) |

## Decisions taken (user answers 2026-11-04)
Status sections: on for new projects, offered by upgrade for existing ones; inside `PROJECT_STATUS.md`; pre-filled as GUESSED; Data = sources, current paths, how to obtain them, and the project's downloader with usage, parameters and settings; Setup and Troubleshooting are their own pages in the guide. Clarity rule: new and existing projects, also in the user-level `~/.claude/CLAUDE.md` (wording to be approved), per-project ledger with wrap-up and doctor checks, advisory first and a hook later.

## Not in this release
The guide pages for these sections are in guidebook 0.2.0, a separate plugin.

# kickoff 1.3.0 changes

## Fixed (review D1 to D10)
| id | fix |
|---|---|
| D1 | `proj_toggle.py` finds the kit by `CLAUDE_PLUGIN_ROOT`, its own `kit/`, or `.kickoff/kit_path`; a project copy also reads `.kickoff/presets/` (copied by upgrade). No silent default: it stops with a clear message. `_always.json` now keeps `kickoff` |
| D2 | `block_rm_rf.py` blocks only a deleter in command position with both recursive and force flags; text in quotes, heredocs, here-strings and commit messages passes. Shell `-c` strings, `eval`, `$( )` and `xargs`/`find -exec` still count. Unparseable input falls back to the old match |
| D3 | co-author hook registered for PowerShell too |
| D4 | no absolute or versioned plugin paths in generated files; `.kickoff/kit/` copies of `CLAUDE_INSTRUCTIONS.md` and `WRAPUP_PROMPT.md` with stored hashes; `upgrade` refreshes a copy only while unchanged |
| D5 | wrap-up skill points to `WRAPUP_PROMPT.md` (single list of 13 steps) |
| D7 | README and GUIDE profile lists include `desktop-app`; GUIDE paths and links corrected; a test keeps profiles and docs in step. README install line `Byterive/kit` is correct (the kickoff repo has no marketplace file) and was kept |
| D8 | `progressive-disclosure` removed from `_always.json` (nothing else in the kit used it) |
| D9 | `/kickoff:resume` and `/kickoff:status` read the live plan and front matter keys |
| D10 | reindex hook walks up from the current folder to the first `PROJECT_STATUS.md`, stopping at a repository top |

## New: shared plan file (tier `plan`)
Files: `kit/PLAN_SCHEMA.md`, `kit/templates/plan.template.json`, `kit/tools/plan.py` + `plan_lib.py`, `kit/examples/plan.example.json`, `kit/tests/plan/` (valid and invalid files with `expected.json`), default phases in every profile, `kit/tools/test_plan.py`, `kit/tools/test_hooks.py`.
Behaviour: wrap-up step 5 sets status, actual dates and evidence through `plan.py` and refreshes the "Where we are" block; doctor validates the plan and warns about late steps; `upgrade --fields plan` creates the file; bootstrap step 4c interviews for phases, dates and priority.
Ownership: structure and planned dates and priority are yours (you, by hand); status, actual dates and evidence are wrap-up's, through `plan.py` only. `plan.py` merges a concurrent edit instead of refusing, and never changes start, end, priority, ids, names or unknown keys.

## Decisions taken
- Structure of the plan belongs to you; wrap-up only proposes changes under "Plan changes proposed" in `NEXT.md`.
- Profile words PASSED, WIP and similar are accepted as input aliases for DONE, IN_PROGRESS (see `PLAN_SCHEMA.md`).
- `plan.py` is two files (`plan.py`, `plan_lib.py`) to stay under the 400-line code budget in projects.
- Presets and the profile file are copied into `.kickoff/` so project tools work without the plugin folder.

## Update the installed plugin
`/plugin marketplace update byterive-kit`, then `claude plugin update kickoff@byterive-kit` (or reinstall) and start a new session. Existing projects: run `/kickoff:upgrade` (dry run first) to get `.kickoff/kit/`, `.kickoff/presets/` and the newer tools; add `--fields plan` to use the plan file.
