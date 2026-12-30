---
type: process
status: verified
verified: 2026-12-30 74afc43
description: Every night: check for updates, update prices, new sets for Enhanced Search, then backup and tidy
consumes: [../objects/accounts-and-settings/app-settings.md]
produces: [../objects/jobs-and-startup/jobs.md, ../objects/prices/price-runs.md, ../objects/catalog-and-sources/find-catalog-sets.md, ../objects/catalog-and-sources/data-fixes.md]
---

# Nightly run

The scheduled night: four jobs added in order at the nightly time.

## Input → Movement → Output

Input: the nightly switch and time in `app_meta`, read every 30 seconds. Movement: at the time, four jobs are added with the same priority so the runner takes them in order. Output: tonight's price run, Check for updates results, new picture sets, a backup and tidy-up, and `nightly_last` / `nightly_error` in `app_meta`.

## Why this shape

Each step is its own job, so one that fails is logged and the rest still run, and Running now shows each one. A night missed while the server was off isn't caught up, so a restart never starts a price run by surprise.

## Steps

1. `Nightly._loop` checks every 30 s, following a new time or time zone tonight (`app/sync.py:442`).
2. `run_once` skips the night if a price run is already going (`app/sync.py:484`).
3. It adds, in order: Nightly check for updates, Nightly price update (`run_night`), Nightly new sets for Enhanced Search, Nightly backup and tidy-up (`app/sync.py:501`).
4. `run_night` runs the full price update and writes what happened to `app_meta` (`app/sync.py:461`).

## If you change this

- **Hits:** [Jobs](../objects/jobs-and-startup/jobs.md), the [Price update](price-update.md), [App settings](../objects/accounts-and-settings/app-settings.md) keys `nightly_*`, backups. Data fixes are applied again after Check for updates.
- **Does not hit:** [Startup](../objects/jobs-and-startup/startup.md): a restart doesn't run the night.

## Surfaces

| Surface | Role |
|---|---|
| Data sources › Nightly | switch and time |
| Running now | shows the four jobs |

## See

- Objects: [App settings](../objects/accounts-and-settings/app-settings.md), [Jobs](../objects/jobs-and-startup/jobs.md), [Price runs](../objects/prices/price-runs.md), [Find catalog sets](../objects/catalog-and-sources/find-catalog-sets.md), [Data fixes](../objects/catalog-and-sources/data-fixes.md)
- Source: [app/sync.py](../../../app/sync.py)
- Spec: [data-sources.md](../../specs/data-sources.md)
