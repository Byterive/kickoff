---
title: Ignore lists per profile
summary: The lines setup puts in a project's .gitignore, one common list plus one per profile.
keywords: [gitignore, profile, setup]
status: confirmed
updated: 2026-12-29
---

# Ignore lists

Use the common list plus the list of the chosen profile. A profile that `extends` another also gets the list of that one. Only append lines that are missing.

## common

```text
# secrets
.env
.env.*
*.pem
*.key
secrets/
# editors and OS
.vscode/*
!.vscode/extensions.json
.idea/
.DS_Store
Thumbs.db
# Claude local state
.claude/settings.local.json
.claude/settings.json.bak
.claude/settings.local.json.bak
# caches
__pycache__/
*.pyc
node_modules/
```

## backend-go

```text
/bin/
/vendor/
*.test
*.out
coverage.*
```

## backend-node

```text
node_modules/
dist/
build/
coverage/
*.tsbuildinfo
.env
.env.*
!.env.example
```

## backend-python

```text
__pycache__/
.venv/
.pytest_cache/
.ruff_cache/
*.egg-info/
.coverage
```

## backend-rust

```text
/target/
**/*.rs.bk
*.pdb
```

## backend

```text
coverage.*
```

## claude-plugin

```text
node_modules/
dist/
*.tsbuildinfo
tsconfig*.json
```

## data-research

```text
# raw data and big outputs (keep scripts and reports)
data/raw/
*.parquet
*.feather
*.pkl
.ipynb_checkpoints/
.venv/
```

## desktop-app

```text
target/
node_modules/
dist/
src-tauri/gen/
src-tauri/target/
*.sqlite
*.sqlite-wal
*.sqlite-shm
```

## frontend

```text
node_modules/
dist/
build/
.next/
.nuxt/
coverage/
playwright-report/
test-results/
```

## mobile-app

```text
build/
.gradle/
Pods/
*.keystore
*.jks
local.properties
```

## netsuite

```text
# account credentials and local SDF auth
.sdf
*.token
project.json.local
```

## personal-utilities

```text
dist/
*.log
.venv/
```

## trading-research

```text
# raw market data and big result dumps (keep scripts and reports)
data/raw/
data/*.csv
data/*.parquet
*.feather
results/*.pkl
```

## unity

```text
/[Ll]ibrary/
/[Tt]emp/
/[Oo]bj/
/[Bb]uild/
/[Bb]uilds/
/[Ll]ogs/
/[Uu]ser[Ss]ettings/
*.csproj
*.sln
```

## utility

```text
dist/
*.log
.venv/
```
