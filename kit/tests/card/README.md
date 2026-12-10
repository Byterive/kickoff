---
title: Card fixtures and the pin method
summary: The conformance fixtures for the project card schema 1 (kit/CARD_SCHEMA.md): 19 cases with expected results, what expected.json holds, and how another tool pins the same bytes.
keywords: [card, fixtures, pin, conformance, expected.json]
status: confirmed
updated: 2026-12-04
---

# Card fixtures (schema 1)

Synthetic data only: repos `project-a` to `project-d`, ids `p1-s2` and `Q3`, a vendor called `vendor-x`. The one path (a Windows user-folder path in case `invalid-absolute-path`) is made up on purpose.
Each case is a folder a reader scans for `**/.kickoff/card.json` (a tree case holds several cards and `plan.json` files) plus an `expected.json`:
`cards` has, per card path, the `reader` result (`outcome`, `warnings`, `stale`, `flags`, kept `next`/`blockers`/`questions` counts) and the `doctor` result (`ok`, `rules`);
`last_commit` (optional) is the repo's last commit date for the stale view; `refs` (tree cases) gives the status of each `step` and `question` blocker reference.
Warning, rule and status names are defined in `kit/CARD_SCHEMA.md` sections 7 and 8.

| case | holds | reader | doctor |
|---|---|---|---|
| `valid-minimal` | required keys only | parsed, not stale | pass |
| `valid-full` | every key, next 3, all blocker kinds, plain and prefixed question ids | parsed | pass |
| `valid-prefixed-id` | `project-a:CM-Q42`, `project-a:ABCDE1-Q7` (6-character prefix) | parsed | pass |
| `invalid-kind` | `kind` is `other-tool` | ignored, no warning | `wrong-kind` |
| `invalid-bad-state` | `state` is `Done` | ignored, `bad-value` | `invalid` |
| `invalid-absolute-path` | a Windows path in a text | parsed, `path-in-text` | `path` |
| `invalid-path-slash-command` | a text that begins with `/kickoff:resume` | parsed, `path-in-text` | `path` |
| `invalid-json` | truncated file | ignored, `bad-json` | `bad-json` |
| `stale` | last commit 10 days after `generated_at` | parsed, stale | pass |
| `missing-version` | no `schema` | ignored, `schema-missing` | `schema-missing` |
| `invalid-schema-zero` | `schema` 0 | ignored, `schema-missing` | `schema-missing` |
| `invalid-schema-negative` | `schema` -1 | ignored, `schema-missing` | `schema-missing` |
| `newer-version` | `schema` 2 | ignored, `schema-newer` (schema 1 reader only; a schema 2 reader parses it) | `schema-newer` |
| `oversized` | about 70 KiB | ignored, `too-large` | `too-large` |
| `over-cap-lists` | next 4, questions 21 | parsed, cut, two `cut-list` | `over-cap` |
| `slug-clash` | two folders with `repo: project-a`, one card pointing at it | both flagged `repo-name-used-twice`, reference `ambiguous` | pass |
| `umbrella-3-children` | plain parent, three children, one reference of each status | references resolved, broken, unchecked, unknown-repo | pass |
| `invalid-question-id-lower-prefix` | `project-a:cm-Q42` | parsed, question dropped, `bad-value` | `invalid` |
| `invalid-question-id-long-prefix` | `project-a:ABCDEFG-Q42` | parsed, question dropped, `bad-value` | `invalid` |

Rules with no fixture (they would need a bad file each) are tested in `kit/tools/test_card.py` on cards built in memory: duplicate keys, depth, BOM, control characters,
e-mail addresses, credentials, secret-like runs, `..` and UNC paths, the 24-hour clock rule, the block list, a question id with another repo part.

## Pin method
Same as `kit/tests/plan/` and `kit/tests/programs/`: kickoff owns the files; another tool keeps a pinned copy of the same bytes (for example `tests/fixtures/card/`) with a README
that names the kickoff commit it was copied from, and does not edit it. New edge cases are sent back to kickoff as additions. No code is shared, only the bytes.
Which commit to pin: a dev commit while the release is not out, then the release commit (kickoff sends the id). Run `python kit/tools/test_card.py` to see the reference verdicts.
