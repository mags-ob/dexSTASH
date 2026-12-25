---
type: object
cluster: accounts-and-settings
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Install-wide settings and markers, by key
entity: app/schema.sql:326
tables: [app_meta]
---

# App settings

Small install-wide facts by key: which code last ran, site switches, the scanner heartbeat, after-upgrade tasks done, last run times. Table `app_meta`.

## Why this shape

A key-value table that many modules share, so a new marker needs no database step. Because so many modules write it, a key name is effectively an interface: grep for it before renaming.

## Shape

- Key `key`; `value`. Examples: `after_upgrade:N` (upgrades), `kept_rev` (triggers on [Copies](../collection/copies.md)), `eur_usd_at` (`sync.py`), site switches (`sites.py`).

Citations: `app/schema.sql:326`, `app/upgrades.py:1` (`after_upgrade:N`), `app/schema.sql:632` (`kept_rev`)

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** none by key.
- **looks-like-but-is-not:** settings in the `.env` file, which the host sets.

## If you change this

- **Hits:** about 25 modules read or write it, among them `backup.py`, `sites.py`, `sync.py`, `upgrades.py`, `scan_worker.py`, `release_notes.py`, `data_fixes.py`, `web.py`.
- **Does not hit:** [Login preferences](login-preferences.md).

## Surfaces

| Surface | Role |
|---|---|
| about 25 modules | write and read |

## See

- Source: `app/schema.sql`
