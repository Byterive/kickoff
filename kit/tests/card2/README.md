---
title: Card schema 2 fixtures
summary: Conformance fixtures for card schema 2 (kit/CARD_SCHEMA_2.md): 11 cases with expected results; the schema 1 fixtures in kit/tests/card are unchanged.
keywords: [card, schema 2, fixtures, expected.json]
status: confirmed
updated: 2026-12-09
---

# Card fixtures (schema 2)

Same layout as `kit/tests/card/README.md`: one folder per case with `.kickoff/card.json` and `expected.json` (`reader` and `doctor` results). The reader result also counts `owner_actions` and `deadlines`.
Synthetic data only. The cases `invalid-relative-path` and `invalid-secret-key-shape` cover the wider patterns (Q144 a).
`kit/tools/test_card2.py` checks every case against `kit/card.schema2.json`, real dates, the schema 2 doctor and reader (`kit/tools/card2_lib.py`, step 3) and the pattern lists in `kit/tools/card2_lib.py`. The reader reports path flags only, so a secret in a text shows as `secret` in the doctor result and no reader warning.
