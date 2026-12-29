---
title: Unity game profile
summary: Folder skeleton, status tables, budgets and never-do rules for Unity game projects.
keywords: [unity, game, c#, scenes, prefabs, builds]
status: confirmed
updated: 2026-10-17
---

# Profile: unity

## Folder skeleton (docs live beside, not inside, Assets/)
docs/design (pitch, mechanics) | docs/systems (one note per gameplay system) | docs/scenes-prefabs (what each does)
| docs/playtests | docs/builds (per platform) | docs/decisions | tools/ | Assets/ (engine-managed, unchanged)

## Extra frontmatter
system, scene, platform (pc/android/ios/webgl), unity_version, depends_on

## PROJECT_STATUS.md tables
- Features: feature | system | status (IDEA/WIP/DONE/CUT) | owner | evidence/link
- Bugs: id | symptom | repro | severity | status
- Builds: platform | version | date | result | known issues
- Playtests: date | build | tester | findings link
- Gaps and next steps

## Budgets / exclusions
skip: Library, Temp, Logs, obj, Packages, UserSettings, Assets/ThirdParty. Never index .meta, .unity, .prefab, binaries.
Code: max 400 lines per C# file (split MonoBehaviours into components).

## Default phases
Offered in the setup interview as the first phases, one per line.
- Prototype
- Vertical slice
- Alpha
- Beta
- Release

## Never do
Edit .meta/.unity/.prefab YAML by hand without asking; delete or rename assets (breaks GUID refs);
commit Library/ or keystores; upgrade the Unity version or packages without asking.

## DONE means
Feature works in a build on the target platform, playtested, documented in docs/systems.

## Wrap-up additions
Record Unity version, packages added, scenes touched, and the platform tested.
