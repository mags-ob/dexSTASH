---
type: object
cluster: jobs-and-startup
universe: live
status: verified
verified: 2026-12-30 74afc43
description: Numbered steps that change the database once each, in order
entity: app/db.py
---

# Database steps

The numbered changes to the database, run once each in order at start-up. Product word: database step; code `db.STEPS`, `LATEST`.

## Why this shape

A step is never changed or undone once released, and the database records the last step it ran (`PRAGMA user_version`), so an older app refuses a newer database instead of breaking it. Each step runs in its own transaction after a backup. `schema.sql` and `catalog.sql` are applied first and only create what's missing.

## Shape

- `_step_1` to `_step_31` in `STEPS`; `LATEST = 31`; `init()` runs them; `_add_columns` adds a column only when missing; `UNUSED_COLUMNS` lists columns no longer used.

Citations: `app/db.py:861` (`LATEST`), `app/db.py:864` (`init`), `app/db.py:907` (`UNUSED_COLUMNS`)

## Connected to

- **owns:** every table's shape after `schema.sql`.
- **owned-by:** none.
- **joins:** [Startup](startup.md) (runs them), [Upgrade tasks](upgrade-tasks.md) (run next).
- **looks-like-but-is-not:** [Upgrade tasks](upgrade-tasks.md), which fix data, not tables.

## If you change this

- **Hits:** every table. A new step raises `LATEST`, needs a `Host:` line in the pull request, and means a backup before updating. Tests pin the number: `tests/test_binder_pictures.py:54` asserts `LATEST == 31`.
- **Does not hit:** [Upgrade tasks](upgrade-tasks.md).

## Surfaces

| Surface | Role |
|---|---|
| `db.init` at start-up | writes the schema |

## See

- Source: `app/db.py`
- Spec: [architecture](../../../specs/architecture.md)
