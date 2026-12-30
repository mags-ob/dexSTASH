---
type: object
cluster: scanning
universe: live
status: verified
verified: 2026-12-24 74afc43
description: The scanner process or container that reads photos and does picture work
entity: app/scan_worker.py
---

# Scanner

The process that does the heavy work: reading scan photos, Enhanced Search, fingerprinting pictures, grouping arts and looking up missing pictures. Product words: Scanning, Enhanced Search; module `scan_worker.py`.

## Why this shape

Heavy work runs apart from the web app, at low priority on one CPU, so pages stay fast. It runs where `DEXSTASH_SCANNER` says: `separate` (the `dexstash-scanner` container), `inside` (a low-priority child process) or `off`. It shares the SQLite database and takes work from three places: scan `status`, jobs with `runs_in = 'scanner'`, and [Picture lookups](../arts-and-pictures/picture-lookups.md). A heartbeat in `app_meta` tells the app it's running.

## Shape

- Entry `python -m app.scan_worker`; reads [Scans](scans.md), [Jobs](../jobs-and-startup/jobs.md) and [Picture lookups](../arts-and-pictures/picture-lookups.md); writes results back to the same tables.

Citations: `app/scan_worker.py:1` (module docstring), `app/scan_worker.py:79`, `app/scan_worker.py:130` (heartbeat)

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Learned pictures](../arts-and-pictures/learned-pictures.md), [Outside sites](../catalog-and-sources/outside-sites.md) (its requests).
- **looks-like-but-is-not:** [Jobs](../jobs-and-startup/jobs.md): the scanner is one of the two processes that run jobs.

## If you change this

- **Hits:** `docker-compose.yml` (the `scanner` profile), the Scanning switch in Data sources, every scan and picture feature.
- **Does not hit:** [Copies](../collection/copies.md): the scanner never adds cards; a person does.

## Surfaces

| Surface | Role |
|---|---|
| scanner process | reads and writes scans, jobs, picture tables |

## See

- Source: `app/scan_worker.py`
- Spec: [scanning](../../../specs/scanning.md), [architecture](../../../specs/architecture.md)
