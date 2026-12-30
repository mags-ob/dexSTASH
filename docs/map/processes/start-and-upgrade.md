---
type: process
status: verified
verified: 2026-12-30 74afc43
description: Starting the app: backup, database steps, upgrade tasks, data fixes, then slow work after the first page
consumes: [../objects/jobs-and-startup/database-steps.md, ../objects/jobs-and-startup/upgrade-tasks.md, ../objects/catalog-and-sources/data-fixes.md]
produces: [../objects/accounts-and-settings/app-settings.md, ../objects/jobs-and-startup/jobs.md, ../objects/accounts-and-settings/logins.md]
---

# Start and upgrade

What happens every time the app starts, and once after each update.

## Input → Movement → Output

Input: the database as the last version left it. Movement: a backup if code will change tables, the database steps, quick upgrade tasks, data fixes, settings, the first account; then after the first page, slow upgrade tasks and leftover work. Output: a database at `LATEST`, every upgrade task marked done, and the app answering pages.

## Why this shape

The part before the first page must succeed or the app shows only a failure page naming the backup to put back, so a half-upgraded database is never used. Slow work waits until after the first page so the app answers quickly after an update.

## Steps

1. `settings_phase`: the activity log, then a check of the setting names (`app/startup.py:30`).
2. `before_first_page`: backup before an upgrade, `db.init` runs the steps, leftover jobs stopped, `upgrades.run(slow=False)`, data fixes, time zone, currency, first account (`app/startup.py:46`).
3. `db.init` refuses a database newer than `LATEST` and runs each step in its own transaction (`app/db.py:864`).
4. `after_first_page`: slow upgrade tasks (pages say the upgrade is finishing), the catalog download, picture work, and scans left from before the restart (`app/startup.py:74`).
5. `start` turns a failure before the first page into the failure page (`app/startup.py:112`).

## If you change this

- **Hits:** [Database steps](../objects/jobs-and-startup/database-steps.md), [Upgrade tasks](../objects/jobs-and-startup/upgrade-tasks.md), [Startup](../objects/jobs-and-startup/startup.md), backups. A new step raises `LATEST` and needs a backup before updating.
- **Does not hit:** [Jobs](../objects/jobs-and-startup/jobs.md) already waiting: a restart stops them rather than resuming them (only scans carry on).

## Surfaces

| Surface | Role |
|---|---|
| `main.py` start-up hook | calls `startup.start` |
| Host | sees the failure page and the backup to restore |

## See

- Objects: [Database steps](../objects/jobs-and-startup/database-steps.md), [Upgrade tasks](../objects/jobs-and-startup/upgrade-tasks.md), [Data fixes](../objects/catalog-and-sources/data-fixes.md), [App settings](../objects/accounts-and-settings/app-settings.md), [Jobs](../objects/jobs-and-startup/jobs.md), [Logins](../objects/accounts-and-settings/logins.md)
- Source: [app/startup.py](../../../app/startup.py)
- Spec: [architecture.md](../../specs/architecture.md)
