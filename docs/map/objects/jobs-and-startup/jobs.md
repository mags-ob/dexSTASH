---
type: object
cluster: jobs-and-startup
universe: live
status: verified
verified: 2026-12-24 74afc43
description: A long piece of background work: one at a time per process
entity: app/schema.sql:569
tables: [jobs]
---

# Jobs

Background work: a price update, the nightly run, picture saving, fingerprinting. Product word: the Running now box; table `jobs`.

## Why this shape

Each process (the app, the scanner) has one runner that takes its next waiting job: jobs a person asked for first, then scheduled ones, oldest first. Pages come first: a job waits between steps while a page is answered. A restart stops everything ("Stopped by a restart"); only scans carry on.

## Shape

- `id`, `key` (one job per key at a time), `label`, `kind`, `arg`, `runs_in` (`app` or `scanner`), `priority`, `status`, `done`, `total`, `step`, `result`, `error`, `created_at`, `started_at`, `finished_at`.

Citations: `app/schema.sql:569`, `app/jobs.py:1` (module docstring), `app/jobs.py:155`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Price runs](../prices/price-runs.md) (the price job's record), [Scanner](../scanning/scanner.md).
- **looks-like-but-is-not:** [Scans](../scanning/scans.md), which queue by status, not in jobs.

## If you change this

- **Hits:** Running now on Data sources, every background feature, the scanner. A new job kind needs a handler in the process that runs it.
- **Does not hit:** [Outside sites](../catalog-and-sources/outside-sites.md): job pacing is separate from the per-site request queue.

## Surfaces

| Surface | Role |
|---|---|
| `jobs.py`, `scan_worker.py`, database steps | write |
| `jobs.py`, Data sources, `card_index.py` | read |

## See

- Source: `app/jobs.py`
- Spec: [architecture](../../../specs/architecture.md)
