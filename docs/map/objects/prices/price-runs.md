---
type: object
cluster: prices
universe: live
status: verified
verified: 2026-12-24 74afc43
description: One run of the price update: when, how it went, and a summary per source
entity: app/schema.sql:104
tables: [price_runs]
---

# Price runs

One full price update: when it ran and finished, whether it was ok, partial or failed, and what each source did. Table `price_runs`.

## Why this shape

Kept so Data sources and Home can say when prices were last updated and what failed, without reading logs. Only the last 30 runs keep their summary (`RUNS_KEPT`; older rows stay as a mark of the day); a short run after adding cards is kept in `app_meta` instead of here.

## Shape

- Key `ran_at`; `finished_at`, `status` (`ok`, `partial`, `failed`), `fx_date`, `summary_json`.

Citations: `app/schema.sql:104`, `app/sync.py:140`

## Connected to

- **owns:** nothing.
- **owned-by:** written by the nightly sync.
- **joins:** [Exchange rates](exchange-rates.md) by `fx_date`.
- **looks-like-but-is-not:** [Jobs](../jobs-and-startup/jobs.md), which track any background work, including the run itself.

## If you change this

- **Hits:** "prices updated" on Home and value (`home.py`, `value.py`), the Data sources run summary.
- **Does not hit:** [Prices](prices.md): a run's record doesn't change any price.

## Surfaces

| Surface | Role |
|---|---|
| `sync.py` | writes |
| Home, value, Data sources | read |

## See

- Source: `app/sync.py`
- Spec: [prices](../../../specs/prices.md)
