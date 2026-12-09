---
title: Project card schema 2
summary: "Schema 2 of .kickoff/card.json: schema 1 plus optional since on blockers and questions, owner_actions and deadlines, and six wider privacy patterns; opt-in, read by the doctor and siblings, written by the card generator with --schema 2."
keywords: [card, schema 2, since, owner_actions, deadlines, card.json]
status: confirmed
updated: 2026-12-09
---

# Project card schema 2 (`.kickoff/card.json`, schema 2)

Released in kickoff 1.6.0, opt-in. Schema 2 adds DevHarbor's keys and wider privacy patterns.
Until readers confirm a new pin, the generator keeps writing schema 1 (Q135 a); schema 2 is opt-in. `kit/CARD_SCHEMA.md` (schema 1) stays frozen and unchanged.

Everything in `kit/CARD_SCHEMA.md` applies to schema 2 unless this file says otherwise: sections 2 (words), 3 (regexes), 5 (caps), 7 (reader behaviour) and 8 (fixtures) carry over. Only the differences are listed.

## 1. Keys (differences from schema 1)
| key | type | req | rule |
|---|---|---|---|
| `schema` | integer | yes | `2` |
| `blockers[].since` | string | no | date `YYYY-MM-DD`, a real date: the day the blocker started waiting |
| `questions[].since` | string | no | same |
| `owner_actions` | list | no | 0-10 entries: `kind` (required: `decide`, `test` or `approve`), `text` (required, 1-300), `since` (optional date) |
| `deadlines` | list | no | 0-10 entries: `date` (required, a real date), `text` (required, 1-300): outside dates |

## 2. Words
New: owner action kind `decide`, `test`, `approve` (Q131 a). No `ref` key on `owner_actions` yet. A new word is a new major.

## 3. Dates
`^\d{4}-\d{2}-\d{2}$` and a real calendar date. A date in the past or the future is allowed; a reader may show a passed `deadlines` date as passed.

## 4. Where values come from (generator rules, Q132 a)
- `since`: the git first-seen date of the question or blocker; the key is left out when it cannot be told. A date is never guessed.
- `deadlines`: the front matter `deadline` keys already read; none found means the key is left out.
- `owner_actions`: the `**Waiting on you:**` section of NEXT.md, one line per action as `decide|test|approve: text (since YYYY-MM-DD)` (Q138 a). The date is typed by wrap-up from the day the line first appears.

## 5. Reader behaviour (differences)
- A reader that knows schema 1 only ignores a schema 2 card with `schema-newer` (unchanged rule); this is why the generator writes schema 1 first.
- A wrong `since` or a wrong `date` in a `deadlines` entry: the `date` of a `deadlines` entry is required, so that entry is dropped (`bad-value`); a wrong optional `since` drops that key only, the entry stays (`bad-value`). A `kind` outside the three words drops that `owner_actions` entry.
- A list over its cap is cut (`cut-list`) before its entries are checked.

## 6. Privacy
Section 6 of schema 1 applies to every text, with six added patterns (Q144 a; exact regexes in `kit/tools/card2_lib.py`, test sentences in `kit/tools/test_card2.py`): P1 a `~/` path after text; P2 a root-style path such as `/home/x/y` after text; P3 a relative path ending in a file name such as `src/app/main.py`; P4 secret file names (`.env`, `id_rsa`, `.pem`, `.p12`, `.pfx`); S1 a secret word (`password`, `passwd`, `pwd`, `secret`, `token`, `api_key`) followed by `:` or `=` and a value with a digit or symbol; S2 known key shapes (AWS key id, `ghp_`-style tokens, `sk-` keys, Slack tokens, a JWT, a private key header, `Bearer` and a token). P1 to P4 raise `path` in the doctor and `path-in-text` in the reader; S1 and S2 raise `secret` in the doctor. A schema 1 card keeps the schema 1 patterns.
The generator (step 4) leaves out a flagged entry and prints one WARN with file and line, never the text (Q145 a).

## 7. What is built
Text and JSON Schema; fixtures (`kit/tests/card2/`); reader and doctor (`kit/tools/card2_lib.py`); the opt-in generator (`kit/tools/card2_gen.py`; `card.py --schema 2` or a `.kickoff/card_schema` file holding `2`; schema 1 stays the default). the NEXT template hint, wrap-up, checkpoint and card command wording.
