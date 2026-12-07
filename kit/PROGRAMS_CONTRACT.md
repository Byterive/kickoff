---
title: Program hubs contract
summary: How a kickoff project takes part in a DevHarbor program hub. Covers .kickoff/programs.json in a member, the hub's program.json rules, shared decisions by namespaced id, immutable message files with derived status, and who may write what.
keywords: [programs, hub, program.json, programs.json, messages, inbox, devharbor, contract]
status: confirmed
updated: 2026-11-14
---

# Program hubs contract

This is optional. A **program hub** is a folder, itself a normal kickoff project, that holds the shared truth for a
group of projects (its **members**): goals, shared decisions and requirements, and messages. DevHarbor (a local
dashboard) reads and writes hubs. The kit lets member projects take part: `/kickoff:resume` shows the inbox,
`/kickoff:wrapup` adds messages and `/kickoff:doctor` checks membership. All of it goes through `tools/programs.py`
(and `programs_lib.py`), stdlib only. A project without `.kickoff/programs.json` sees no change.

There is no server, API or background process. Everything is plain files.

## Member side: `.kickoff/programs.json`
```json
{"hubs": [{"path": "../launch-hub", "member": "web"}]}
```
- `path` is the hub folder. It is relative to the member project root, or absolute.
- `member` is this project's key in the hub's `members` (lowercase letters, digits, `-`).
- A project may belong to several hubs.
- Only the member's own Claude writes this file, when the DevHarbor join prompt tells it to. Kickoff reads it only.

## Hub side: `program.json` (schema 1)
A folder is a hub only when `program.json` at its root has `"kind": "devharbor-hub"`. Any other `program.json`
(another kind, or not JSON) means "not a hub". That is not an error. Shape:

```json
{"schema": 1, "kind": "devharbor-hub",
 "program": {"key": "launch", "name": "Launch 2027", "prefix": "LAUNCH"},
 "subprograms": [{"key": "site", "name": "Website", "prefix": "SITE", "members": ["web", "api"]}],
 "members": {"web": {"path": "../web", "role": "frontend"}, "api": {"path": "C:/work/api"}},
 "goals": [{"id": "G1", "owner": "site", "name": "Site live", "target": "2027-03-01",
            "links": ["web:p2-s3"], "children": [], "milestones": [{"id": "M1", "name": "Staging", "date": "", "done": false}]}]}
```

Validation rules (identical to DevHarbor's `parsers/hub.py`; a hub with any problem is invalid):
- `schema` is 1.
- `program` and each sub-program: `key` is lowercase letters, digits and `-`; `name` is not empty; `prefix` is
  capital letters and digits. Keys are unique across the program and its sub-programs, and so are prefixes.
- Two levels only. A sub-program with its own `subprograms` is invalid.
- `members` is an object mapping a member key (lowercase letters, digits, `-`) to `{path, role?}`. `path` is required
  and not empty, relative to the hub or absolute. `role` is optional text.
- Every key in a sub-program's `members` list exists in `members`.
- A goal `owner` is the program key or a sub-program key, never a member key.
- Goal ids are unique. Milestone ids are unique across all goals and milestones. Ids are letters, digits and `. _ -`.
- `target` and milestone `date` are a real `YYYY-MM-DD` date or empty. Milestone `done` is `true` or `false`.
- A `links` entry is `member:item-id`, and the member exists in `members`. The item id is a phase or step id in
  that member's `.kickoff/plan.json`. The hub does not check that the item exists, but `/kickoff:resume` marks ids it
  cannot find.
- `children` is allowed only on program-owned goals, and each entry is an existing goal owned by a sub-program.
- Unknown keys are allowed, and every writer keeps them.

## Shared decisions and requirements
They live in the hub's `DECISIONS.md` and `REQUIREMENTS.md` with namespaced ids built from the prefixes (`BRAND-D1`,
`SITE-R3`). A member adopts one by id: it writes "adopts BRAND-D1" in its own `DECISIONS.md` and never copies the text.

## Messages: `<hub>/messages/`
Each message is one immutable file. **Never edit or delete a message file.** A correction is a new message.

- File name: `<UTC YYYY-MM-DDTHHMMSSZ>-<from>-to-<to keys joined by ->.md`. The to part is cut to 60 characters.
- Front matter, with the keys in this order:
  ```yaml
  ---
  id: MSG-web-20261114T093005Z      # MSG-<from>-<UTC YYYYMMDDTHHMMSSZ>
  from: web                         # member key, or "you" (written from the DevHarbor dashboard)
  to:                               # member keys, sub-program keys or all
  - api
  type: request                     # request | decision | answer | fyi | close
  refs:                             # ids this message is about
  - SITE-R3
  reply_to: ''                      # message id; required for answer and close
  ---
  Text of the message.
  ```
- Writers create the file exclusively, so it is never overwritten. If the file name or id is taken, the time stamp
  moves on by one second.
- Readers accept a YAML subset: `key: value`, `key: [a, b]`, `key:` followed by `- item` lines, quoted values,
  comments, BOM and CRLF. Anything else counts as no front matter.

**Status is derived, never stored.** `request` and `decision` start as **open**. They become **answered** once an
`answer` names them in `reply_to`, and **closed** once a `close` names them. Closed wins over answered. `fyi`,
`answer` and `close` are **info**.

**Ignored files** (each gives a warning and never changes any status):
- no front matter;
- `id` missing or not letters, digits and `. _ -`;
- `from` missing;
- `to` missing or empty;
- `type` not one of the five;
- `to` or `refs` not a name or a list of names;
- an `answer` or `close` without `reply_to`;
- a later file (in file name order) that repeats an id. The first one is kept.

A message is addressed to a member when its `to` holds the member key, one of the member's sub-programs, or `all`.

## Who writes what
| File | Writer |
|---|---|
| member `.kickoff/programs.json` | the member's own Claude (DevHarbor join prompt) |
| hub `program.json`, `DECISIONS.md`, `REQUIREMENTS.md` | the hub (its own Claude or DevHarbor); never a member |
| hub `messages/*.md` | anyone, by adding a new file only (`programs.py write`, DevHarbor) |
| another member's files | nobody; the hub never edits member projects either |

## Tool
`programs.py inbox | write | check | validate-hub HUB | messages HUB`. See its header for the arguments.

The fixtures are in `kit/tests/programs/`. `expected.json` gives `{"valid": bool}` for each hub file and the derived
status, or `"ignored"`, for each message file. `test_programs.py` runs them, and DevHarbor pins a copy from the
release commit.
