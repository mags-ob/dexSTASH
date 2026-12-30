---
type: object
cluster: jobs-and-startup
universe: live
status: verified
verified: 2026-12-24 74afc43
description: After-upgrade work on existing data, each run once
entity: app/upgrades.py
---

# Upgrade tasks

Work an update needs done once on an existing database beyond changing tables, such as working every price out again. Code `upgrades.TASKS`.

## Why this shape

Each task has a number and is recorded in `app_meta` as `after_upgrade:N`, so it runs once. A new database starts with every task marked done. Quick tasks run before the first page; slow ones after it, while pages say the upgrade is finishing.

## Shape

- `TASKS` list; `run(conn, slow)`; tasks such as `prices_again`, `products_again`, `english_names`, `tcgplayer_matches`.

Citations: `app/upgrades.py:1` (module docstring), `app/upgrades.py:166` (`TASKS`), `app/upgrades.py:216` (`run`)

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [App settings](../accounts-and-settings/app-settings.md) (records), [Database steps](database-steps.md) (run first).
- **looks-like-but-is-not:** [Database steps](database-steps.md).

## If you change this

- **Hits:** start-up (`startup.py`), and whatever data each task touches.
- **Does not hit:** [Database steps](database-steps.md).

## Surfaces

| Surface | Role |
|---|---|
| `startup.py` | runs |

## See

- Source: `app/upgrades.py`
