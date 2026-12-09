---
description: "Write or preview this project's card (.kickoff/card.json): state, phase, next 3, blockers and open questions for tools that look across projects"
argument-hint: "[--apply]"
allowed-tools: Bash(python:*)
---

The card is a small generated summary of this project (schema 1, `kit/CARD_SCHEMA.md`). It is git-ignored and never hand-typed. Schema 1 is the default. Schema 2 (opt-in, `kit/CARD_SCHEMA_2.md`: adds `since`, `owner_actions` from the `**Waiting on you:**` section of NEXT.md, and `deadlines`) is chosen by passing `--schema 2` or by a `.kickoff/card_schema` file holding `2` (plain UTF-8, no BOM); an entry that breaks a privacy rule is left out and printed as a `WARN: left out ...` line (section, rule, file and line, never the text).

1. Run `python "${CLAUDE_PLUGIN_ROOT}/kit/tools/card.py"` in the project (always the plugin's copy). With no flag it only prints the card and changes nothing. With `--apply` it writes `.kickoff/card.json` and adds that path to `.gitignore`.
2. If I passed `--apply`, run it with `--apply`. Otherwise show me the preview and ask whether to write it.
3. Report the one result line. If it says `NO CARD`, say why in plain words: the project has no valid `.kickoff/plan.json` and no usable `project_status` in PROJECT_STATUS.md. If it says `REFUSED`, name the rule and the field it printed; never print the text that broke the rule, and do not edit the card by hand. Say that a refusal leaves any older card file as it was.
