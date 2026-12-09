---
title: Project card schema
summary: "The project card .kickoff/card.json (schema 1, FROZEN): a small generated summary of one repo (state, phase, next 3, blockers, questions) for other tools to read; keys, words, regexes, caps, privacy rules, reader and doctor behaviour, fixtures and how they are pinned."
keywords: [card, schema, frozen, state, blockers, questions, fixtures, privacy, card.json]
status: confirmed
updated: 2026-12-03
---

# Project card schema (`.kickoff/card.json`, schema 1, frozen)

One small JSON file per repo that says where the repo stands, for tools that look across repos. **Schema 1 is frozen**: a change to a rule,
a word or a regex below is a new major (`schema: 2`); only new optional keys may be added to schema 1 (section 4).
Kickoff owns the schema and knows no reader. Plain JSON, UTF-8 without BOM, 2-space indent, trailing newline.

Conformance files every reader and the doctor must agree with: `kit/tests/card/` (`README.md` there explains the pin), `kit/card.schema.json`
(JSON Schema, draft 2020-12) and `kit/examples/card.example.json`. All of them hold synthetic data only.

Rules that do not change: the card is generated, never hand-typed, and only the generator writes it. When the card and the repo's own files disagree,
the files win. The card holds sections state, phase, next, blockers and questions only (no items, no facts). The card is **git-ignored**
(the generator adds `.kickoff/card.json` to the project's `.gitignore`); it can hold project text, so it is not committed.
The generator, hooks, doctor checks and commands are not part of this schema step.

## 1. Keys
Top level is one JSON object. Unknown keys are ignored, never an error.
| key | type | req | rule |
|---|---|---|---|
| `kind` | string | yes | exactly `"kickoff-card"`; any other value means "not our file" |
| `schema` | integer | yes | whole number (not a boolean); `1` |
| `generated_at` | string | yes | UTC, seconds, trailing Z, no fraction, no offset, a real date and time (`2026-12-02T09:30:00Z`) |
| `generator` | object | yes | `name` 1-40 chars `[a-z0-9-]`, `version` 1-20 chars `[0-9A-Za-z.+-]` |
| `repo` | string | yes | repo slug (section 3) |
| `state` | string | yes | one of the state words (section 2) |
| `phase` | object | no | `name` required (1-80 chars), `id` optional (plan id regex); leave the whole object out when there is no phase |
| `next` | list | no | 0-3 entries: `text` (required, 1-300 chars), `ref` (optional, a plan id of this repo) |
| `blockers` | list | no | 0-10 entries: `kind` (required), `text` (required, 1-300), `ref` (required for `step` and `question`, absent for `external`) |
| `questions` | list | no | 0-20 entries: `id` (required, question id regex), `state` (required), `text` (required, 1-300) |

A section that is missing means "none stated"; a list that is present and empty means "none". A reader must tell these apart.

## 2. Words (exact case)
- State: `PLANNED`, `IN_PROGRESS`, `DONE`, `BLOCKED`, `CUT` (the plan.json words). When the generator cannot tell the state (no plan, free-text status) it writes no card.
- Question state: `open`, `answered` (answered but not yet recorded in the repo's files). Closed questions are left out.
- Blocker kind: `step` (waits on a step of another repo, `ref` = `<repo>:<step id>`), `question` (waits on a question, `ref` = a question id), `external` (a person, vendor or service; no `ref`).
A new word is a new major.

## 3. Regexes
| what | regex |
|---|---|
| repo slug | `^[a-z0-9][a-z0-9-]{0,63}$` |
| plan step or phase id | `^[A-Za-z0-9][A-Za-z0-9._-]*$` |
| step ref | `^[a-z0-9][a-z0-9-]{0,63}:[A-Za-z0-9][A-Za-z0-9._-]*$` |
| question id, and the `ref` of a `question` blocker | `^[a-z0-9][a-z0-9-]{0,63}:([A-Z][A-Z0-9]{0,5}-)?Q[0-9]{1,6}$` (`project-a:Q12`, `project-a:CM-Q42`; not `project-a:cm-Q42`, not a 7-character prefix) |
| `generated_at` | `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$` and a real date and time |

**Where `repo` comes from.** The generator writes it once, from the project folder name: lower case, every run of characters outside `[a-z0-9]` becomes one
`-`, leading and trailing `-` are stripped, the result is cut at 64 characters (then stripped again). If nothing is left, no card is written and the doctor says so.
The value is kept after a later folder rename. The slug is not a global name: a tool that needs its own ids keeps its own map from slug to id.
A question `id` in `questions` must carry the card's own `repo` before the colon (a card lists its own questions only); a `question` blocker `ref` may name another repo.

## 4. Versioning
`kind` plus integer `schema`. Additive changes (new optional keys, new optional entry keys) keep the major; anything else bumps it.
A reader that meets a `schema` above 1 ignores the card with one warning; a missing, non-integer or below-1 `schema` also gives one warning.
Unknown keys at any level are ignored silently. **Stale** is a reader view, not in the file: the repo's last commit is more than 24 hours after `generated_at`.
A reader never changes a value because of staleness; it shows a badge and the card date.

## 5. Caps
| cap | value | the doctor | a reader |
|---|---|---|---|
| file size | 64 KiB (65536 bytes) | rejects | ignores the card, one warning |
| `next` | 3 entries | rejects | cuts the extra entries, one warning |
| `blockers` | 10 entries | rejects | cuts, one warning |
| `questions` | 20 entries | rejects | cuts, one warning |
| text fields | 300 characters | rejects | collapses whitespace, cuts, no warning |
| `phase.name` | 80 characters | rejects | cuts, no warning |
| nesting depth | 4 (the top object is depth 1) | rejects | ignores the card, one warning |

## 6. Privacy: what the doctor must reject
A card is meant to hold no file paths; the patterns below do not catch every one. The doctor rejects a card when any string value (or key) holds:
1. an absolute path: a value that starts with `/`, `\` or `~/` or `~\` (or is `~`; a text that begins with a slash command such as `/kickoff:resume` is therefore a path, so a generator writes `Run /kickoff:resume`, with the `/` not first); or, anywhere in a value, a drive letter with `/` or `\` after it (`C:\`, not preceded by a letter or digit), `\\server\`, `file:` followed by `/` or `\`, or a `..` path segment (`..` next to a `/` or `\`, or the whole value; `wait..` is not one);
2. an e-mail address; a URL with credentials (`scheme://user:pass@host`); `key=`, `token=`, `secret=` or `password=` (any case); or a run of 32 or more letters, digits, `+` or `/` (a hyphen or space ends a run, so hex digests and base64 are caught);
3. a BOM, invalid UTF-8, a duplicate key at any level, or a control character other than tab, newline and carriage return;
4. the wrong `kind` or `schema`, a missing required key, a word outside section 2, a slug, id or ref that does not match section 3, a date that does not exist, or a question `id` whose repo part is not `repo`;
5. a cap exceeded (section 5);
6. a `generated_at` more than 24 hours in the future;
7. a term from the project's own private block list (kickoff keeps that list; no reader repeats it).
Card text is shown only in local tools; a reader never logs it, exports it or sends it anywhere, never writes into a project and never runs anything from a card.

## 7. Reader behaviour (what the fixtures pin)
A reader never raises: a problem becomes a warning and the scan goes on. Warning codes:
| code | when |
|---|---|
| `too-large`, `bad-json`, `too-deep` | the whole card is ignored (size over cap; not UTF-8 JSON or not an object; depth over 4) |
| `schema-missing`, `schema-newer` | the card is ignored (`schema` missing, not an integer or below 1; above 1) |
| `bad-value` | a required key is missing or wrong (card ignored); or an optional section is wrong (the `phase` object or one list entry is dropped) |
| `cut-list` | a list was over its cap and was cut to the cap (cut happens before entries are checked) |
| `foreign-question` | a question whose `id` repo part is not the card's `repo` is dropped |
| `path-in-text` | a text holds an absolute path (rule 6.1); the card is still parsed and the text shown unchanged |
A card with another `kind` is ignored with no warning. A reader applies only the path flag from section 6; the other privacy rules are the doctor's.
**Duplicates in one scan:** two cards with the same `repo` are both shown and flagged `repo-name-used-twice`, never merged; a reference to that slug is `ambiguous`.
**References** (`<repo>:<id>` in a `step` or `question` blocker), checked read only against the other cards found in the same scan:
`resolved` (the one card with that repo has a plan.json holding that step id, or lists that question id), `broken` (it has not),
`unchecked` (a step ref and that repo has no plan.json), `ambiguous` (repo name used twice), `unknown-repo` (no card with that repo).
Nothing is read from a parent folder that has no card.

## 8. Fixtures and the pin
`kit/tests/card/<case>/` holds one case each: the folder tree a reader scans (a card at `.kickoff/card.json`, more cards or plan.json files for the tree cases)
and `expected.json`: per card, the reader result (`outcome`, `warnings`, `stale`, kept entries) and the doctor result (`ok`, `rules`), and for tree cases the
reference statuses. The doctor rule names are `bad-json`, `too-large`, `too-deep`, `wrong-kind`, `schema-missing`, `schema-newer`, `invalid`, `over-cap`,
`repo-mismatch`, `path`, `secret`, `control-char`, `future`, `blocklist`. `kit/tools/test_card.py` (run from `smoke_test.py`) checks every case with a stdlib
JSON Schema subset check of `card.schema.json` plus the rules JSON Schema cannot express: file size, depth, duplicate keys, the question id's repo part, privacy
patterns, the 24-hour clock rule and the block list. Another tool pins the same bytes (see `kit/tests/card/README.md`) and does not edit them; new edge cases come back to kickoff.
