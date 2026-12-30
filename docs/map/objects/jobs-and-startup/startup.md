---
type: object
cluster: jobs-and-startup
universe: live
status: verified
verified: 2026-12-24 74afc43
description: What runs before the first page and after it
entity: app/startup.py
---

# Startup

Starting the app, in three phases: settings, before the first page, after the first page. Module `startup.py`.

## Why this shape

The part before the first page (a backup before an upgrade, database steps, quick upgrade tasks, time zone and currency, the first account) must succeed. If it fails, every address shows a page with the error and the backup to put back, and nothing else starts. Slow work runs after the first page in the background.

## Shape

- `settings_phase()`, `before_first_page()`, `after_first_page()`, `start()`.

Citations: `app/startup.py:1` (module docstring), `app/startup.py:46`, `app/startup.py:74`, `app/startup.py:112`

## Connected to

- **owns:** nothing.
- **owned-by:** `main.py`'s start-up hook.
- **joins:** [Database steps](database-steps.md), [Upgrade tasks](upgrade-tasks.md), [Jobs](jobs.md) (stops leftovers), data fixes.
- **looks-like-but-is-not:** the nightly run, a job.

## If you change this

- **Hits:** every start. Slow work added here delays the first page unless it goes in `after_first_page`.
- **Does not hit:** [Jobs](jobs.md).

## Surfaces

| Surface | Role |
|---|---|
| `main.py` | runs |

## See

- Source: `app/startup.py`
- Spec: [architecture](../../../specs/architecture.md)
