![kickoff: start any project in one command, and pick it up again tomorrow](assets/readme-banner.png)

# kickoff

Start any project in one command, and pick it up again tomorrow.

Version 1.6.0 · MIT · Works with Claude Code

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
| `/kickoff:upgrade` | Brings an older project up to this version; lists first and writes only after your yes; adds what is missing, can repoint old kit references in `CLAUDE.md` and refresh unedited `.kickoff/kit/` copies, and with `--refresh-tools` replaces the tool copies in `tools/` after saving the old ones | a TODO list, then the applied changes |
| `/kickoff:plugins` | Turns plugins and skills on or off for one project | the project's on and off list; `undo` restores the backup of the last write, if there is one |
| `/kickoff:audit <profile>` | Read-only inventory of an existing project; writes only to `_audit/` | `_audit/SUMMARY.md` for your review |
| `/kickoff:status` | Summarizes `PROJECT_STATUS.md` | what is done, in progress, blocked and next |
| `/kickoff:reindex` | Rebuilds every `INDEX.md` and checks budgets | fixed or reported violations |
| `/kickoff:undo` | Removes the project files `/kickoff` created, if they are still unchanged, and the git pre-commit hook if it is the one setup installs; dry run first | a list, then the removals |
| `/kickoff:trust` | Lets the Stop hook run this project's own `tools/build_index.py`: shows the source first and records its hash only after your yes; `--revoke` undoes it | the source, then one line |
| `/kickoff:card` | Writes this project's card (`.kickoff/card.json`): state, phase, next steps, blockers and open questions, for tools that look across projects; `--apply` writes it, with no flag it only previews | the card, then one line |
| `/kickoff:siblings` | Shows the cards of the other projects you listed in `.kickoff/siblings.json`: state, phase, next step, blockers, open questions, and whether each card is stale; read only | one line per project |
| `/kickoff:idea2spec [status\|profile]` | Checks that the separate idea2spec plugin is installed (if your kickoff config names its marketplace, shows the install command and runs it only after your yes); `status` only reports; starts its idea-to-spec run when you ask; uses a READY spec (verdict GO or GO (unaudited), or an explicit override) as the first draft of the kickoff brief; a CLARIFY, KILL or PARK verdict stops there, and so does a Gate B KILL, unless the spec is an override; read only except the steps you approve | the install state, then the brief draft |
| `/kickoff:profiles` | Lists the profiles as families, with aliases and what each adds, and the profiles you saved | the profile list |
| `/kickoff:new-profile <name>` | Drafts a reusable profile from a finished project; saves only after you approve | a draft profile |

## Commands

One block per command, in the order of the table. "Asks" means Claude waits for your answer.

### `/kickoff:kickoff`
- **When:** to start a project. A folder with files but no `_audit/` gets the audit first; a folder that already has `PROJECT_STATUS.md` is pointed to `/kickoff:resume`.
- **Arguments:** `<profile|custom>` (with none, you get a numbered list); `--dry-run` lists every file and plugin change and writes nothing; `--plan-only` drafts `PROJECT_BRIEF.md` and the open decisions, then stops.
- **Writes and asks:** folders, `tools/`, `CLAUDE.md`, `PROJECT_STATUS.md`, `DECISIONS.md`, `NEXT.md`, `REQUIREMENTS.md`, `.gitignore`, `.gitattributes` and `.kickoff/`; deny rules merged into `.claude/settings.json`; plugin choices in `.claude/settings.local.json`; in a git repository, a pre-commit hook that runs the project's `tools/build_index.py` and `tools/check_budgets.py`. The main files are shown before they are written. It asks about uncommitted changes, the brief, the plugin set, a guide, tracking fields, the Claude contribution line, the VS Code extensions file and each companion plugin install. A custom profile you name is also saved in `~/.claude/kickoff/profiles/`.
- **Skills:** `project-bootstrap` (and `project-audit` when files already exist).
- **Example:** `/kickoff:kickoff backend-go --dry-run`

### `/kickoff:bootstrap`
Alias of `/kickoff:kickoff`, for example `/kickoff:bootstrap unity`.

### `/kickoff:resume`
- **When:** at the start of a session.
- **Arguments:** none.
- **Writes and asks:** writes nothing. Reads `NEXT.md`, `PROJECT_STATUS.md` and the root `INDEX.md`, the plan if the project has one, and the hub inbox for a program hub member.
- **Example:** `/kickoff:resume`

### `/kickoff:checkpoint`
- **When:** in the middle of a session, before `/clear`.
- **Arguments:** none.
- **Writes and asks:** writes without asking: `NEXT.md`, `PROJECT_STATUS.md`, plan step statuses if there is a plan, and the project card; `REQUIREMENTS.md` and `DECISIONS.md` only if something new was decided or asked. No reindex, no commit.
- **Example:** `/kickoff:checkpoint`

### `/kickoff:wrapup`
- **When:** at the end of a thread.
- **Arguments:** none.
- **Writes and asks:** updates knowledge documents, `PROJECT_STATUS.md`, `DECISIONS.md`, `NEXT.md`, `REQUIREMENTS.md`, the `INDEX.md` files, the plan, the project card and, for your corrections, `CLAUDE.md`; runs `guidebook update` if a guide is enabled. It runs the commands listed under "How to verify" in `CLAUDE.md`. It also re-runs the "How to run" and "Setup" commands in `PROJECT_STATUS.md` that this thread touched or that are marked GUESSED (copied from the project's own files). It follows `.kickoff/kit/WRAPUP_PROMPT.md` from the project when that file exists, so read it in a project you did not set up. It asks before writing a program hub message or raising a budget, and commits only if you ask.
- **Skill:** `wrap-up-thread`.
- **Example:** `/kickoff:wrapup`

### `/kickoff:doctor`
- **When:** to check a project's health.
- **Arguments:** `--repair` removes stale plugin install records; add `--dry-run` to only list them.
- **Writes and asks:** in a project with the kickoff tools, it rebuilds `INDEX.md` files and lists the ones it changed (also with `--dry-run`). With `--repair` it edits `~/.claude/plugins/installed_plugins.json` after saving a backup, without a further question.
- **Example:** `/kickoff:doctor --repair --dry-run`

### `/kickoff:upgrade`
- **When:** to bring an existing kickoff project up to the installed version.
- **Arguments:** `--profile NAME`, `--guide local`, `--fields none|fields|plan`, `--sections yes|no`, `--clarity yes|no`, `--refresh-tools`.
- **Writes and asks:** lists what it would do and writes only after your yes: missing files and folders, missing lines in `.gitignore` and `.gitattributes`, status sections, tracking fields, and the clarity rule in `CLAUDE.md` with `REQUIREMENTS.md` (on unless `--clarity no`). It can repoint old kit references in `CLAUDE.md` and refresh `.kickoff/kit/` copies you have not edited. `--refresh-tools` replaces the tool copies in `tools/` and saves the old ones in `.kickoff/backup/`. Then it runs the doctor.
- **Example:** `/kickoff:upgrade --fields plan`

### `/kickoff:plugins`
- **When:** to choose which plugins and skills are on in this project.
- **Arguments:** `list`, `on <names>`, `off <names>`, `find <term>`, `preset <profile> [--tier minimal|recommended|full]`, `choose`, `undo`.
- **Writes and asks:** writes `.claude/settings.local.json`, keeping a backup if the file already existed. `on`, `off` and `preset` show a dry run and then apply it unless you said not to. `choose` asks, then gives you one command to run yourself. `undo` restores that backup, so it reverses only the last write. Start a new session to apply.
- **Example:** `/kickoff:plugins preset unity --tier minimal`

### `/kickoff:audit`
- **When:** a project already has files and you want an inventory before setup.
- **Arguments:** `<profile>` (with none, you get a numbered list).
- **Writes and asks:** writes only in `_audit/`, ending with `_audit/SUMMARY.md` and a draft status file, then stops. Moves, renames and deletes nothing.
- **Skill:** `project-audit`.
- **Example:** `/kickoff:audit netsuite`

### `/kickoff:status`
- **When:** to see what is done, in progress, blocked and next.
- **Arguments:** none.
- **Writes and asks:** writes nothing. Reads `PROJECT_STATUS.md`, the root `INDEX.md` and the plan if there is one.
- **Example:** `/kickoff:status`

### `/kickoff:reindex`
- **When:** after adding or changing documents, or before a commit.
- **Arguments:** none.
- **Writes and asks:** rebuilds the `INDEX.md` files and checks the budgets. It then fixes violations without asking first: it writes missing summaries, splits or shortens long files and creates subfolders for crowded folders. It asks before raising a budget. A subfolder with its own `.git` is left alone, and the output says so.
- **Skill:** `index-and-budget`.
- **Example:** `/kickoff:reindex`

### `/kickoff:undo`
- **When:** to take back what setup created.
- **Arguments:** `--apply`; the list is still shown and confirmed first.
- **Writes and asks:** shows a dry run and asks. After your yes it removes the recorded files that are still unchanged and folders left empty, and `.git/hooks/pre-commit` if it is identical to the hook setup installs; any other or edited hook is kept and reported. Edited files are kept. Secret files (`.env`, `.env.*`, `*.pem`, `*.key`, `secrets/`) are never read or removed. Files that existed before setup are listed, not reverted. It refuses to run when `.kickoff/before.json` or `.kickoff/manifest.json` is a symlink, junction or hard link.
- **Example:** `/kickoff:undo`

### `/kickoff:trust`
- **When:** you want the project's own `tools/build_index.py` to run instead of the plugin's copy.
- **Arguments:** `--revoke` removes the approval.
- **Writes and asks:** shows the status, the file's hash and its source (for a long file, the parts that matter) and asks. Only after your yes it records the hash in `~/.claude/kickoff/trust.json`, outside the project. The Stop hook, the doctor and reindex then run that file; any edit to it removes the approval.
- **Example:** `/kickoff:trust`

### `/kickoff:card`
- **When:** to give tools that look across projects a short summary of this one.
- **Arguments:** `--apply` writes the card. `--schema 2` (or a `.kickoff/card_schema` file holding `2`) writes the schema 2 card instead (opt-in, see CHANGES.md).
- **Writes and asks:** without `--apply` it shows the card and asks whether to write it. Writing creates `.kickoff/card.json` and adds that path to `.gitignore`. No card is made without a plan or a `project_status` in `PROJECT_STATUS.md`, or if a text matches its path, secret or e-mail patterns. The patterns do not catch every one, so read the card before you share it.
- **Example:** `/kickoff:card --apply`

### `/kickoff:siblings`
- **When:** to see where your related projects stand.
- **Arguments:** `--json`.
- **Writes and asks:** writes nothing. Reads only the folders listed in `.kickoff/siblings.json`, for example `{"paths": ["../project-b"]}`: their card, their plan and the time of their last commit. You create that file yourself. It does not print the listed folders' paths, but it shows text from their cards, and a path written there can appear.
- **Example:** `/kickoff:siblings`

### `/kickoff:idea2spec`
- **When:** you start from a rough idea. Needs the separate idea2spec plugin.
- **Arguments:** `status` only shows the plugin state and your ideas; `<profile>` is the profile for the setup that follows.
- **Writes and asks:** the check writes nothing. It asks before installing the plugin and before starting its run. A spec is READY when its verdict is GO or GO (unaudited) and the decision file also says GO, or when it is an explicit override. A last Gate B verdict of KILL (the real test failed) is not READY; an explicit override spec stays READY. From a READY spec it drafts `PROJECT_BRIEF.md` and continues like `/kickoff:kickoff`.
- **Example:** `/kickoff:idea2spec status`

### `/kickoff:profiles`
- **When:** to pick a profile.
- **Arguments:** none.
- **Writes and asks:** writes nothing. Lists the built-in families, aliases and your saved profiles. It does not start a setup.
- **Example:** `/kickoff:profiles`

### `/kickoff:new-profile`
- **When:** a finished project has a layout you want to reuse.
- **Arguments:** `<name>` (lowercase letters, digits, hyphens), `--extends <main-profile>`.
- **Writes and asks:** shows a draft and asks about everything it could not find. After your yes it saves `~/.claude/kickoff/profiles/<name>/profile.md` and never overwrites an existing profile.
- **Example:** `/kickoff:new-profile data-tool --extends utility`

### Skill without a command
`trading-test-logger`: after a backtest or strategy test finishes, it writes a results file in `results/`, updates `PROJECT_STATUS.md` and reindexes (for the trading-research profile).

## Profiles

Profiles come in families, a main profile plus secondaries that add only what differs: backend (backend-go, backend-python, backend-rust, backend-node; the old name go-backend still works), frontend (frontend-react, frontend-vue), data-research (trading-research), utility (personal-utilities). Standalone: unity, netsuite, mobile-app, desktop-app, claude-plugin, or your own custom profile. `/kickoff:profiles` lists them.

## Hooks and agents

Three hooks run on your computer as Python scripts. Two safety hooks block common recursive forced deletes and Claude co-author lines in commits (unless you chose that line for the project), and a Stop hook regenerates the `INDEX.md` files in a kickoff project after each turn: the Stop hook runs the `build_index.py` bundled with the plugin; it runs a project's own `tools/build_index.py` only after you read that exact file and approved it with `/kickoff:trust`, and any edit to the file removes the approval. Turn them off with `KICKOFF_DISABLED_HOOKS` (`rmrf`, `coauthor`, `reindex`, comma-separated).

Three review agents are included. `verifier` runs your build, test and lint commands and reports the real output; it never edits files. `backtest-skeptic` reviews trading backtests and ML results; it never edits files. `netsuite-engineer` helps with NetSuite customization and can edit files.

The full list is in the [how-to](https://github.com/Byterive/kit/blob/main/docs/howto/01-kickoff.md) and in `GUIDE.md`.

## Needs and limits

- Python 3 (standard library only) for the tools.
- Plugin switches are not available in Cowork projects.
- Profiles may suggest companion plugins by name, such as Unity's own skills and frontend-design. Third-party ones are not made or endorsed by us, and nothing is installed without your yes.
- The clarity rule (Claude asks first when a requirement is new) is advice to Claude, not a blocking hook.
- Privacy: see [PRIVACY.md](PRIVACY.md).

## Tests

```
python kit/tools/smoke_test.py
```

Other suites are in `kit/tools/` (such as `test_hooks.py`, `test_plan.py`, `test_programs.py`, `test_safety.py`, `test_card.py` and `test_siblings.py`). Each exits 1 on any failure.

## Licence

License: MIT. Copyright (c) 2026 Junaid Iqbal (Byterive).

Unity and NetSuite are trademarks of their owners; this project is not affiliated with them.

*Independent project by Byterive. Not affiliated with or endorsed by Anthropic.* · [byterive.com](https://byterive.com)
