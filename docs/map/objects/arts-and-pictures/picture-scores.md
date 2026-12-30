---
type: object
cluster: arts-and-pictures
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Where the card added was in Enhanced Search's list for a scan
entity: app/schema.sql:541
tables: [picture_scores]
---

# Picture scores

For each scan, where the card finally added sat in Enhanced Search's list (1 is first, 0 not listed). Table `picture_scores`.

## Why this shape

Kept to measure how well picture matching does, without keeping photos.

## Shape

- Key `scan_id`; `rank`, `at`.

Citations: `app/schema.sql:541`, `app/pictures.py:690`

## Connected to

- **owns:** nothing.
- **owned-by:** [Scans](../scanning/scans.md).
- **joins:** none.
- **looks-like-but-is-not:** [Learned pictures](learned-pictures.md).

## If you change this

- **Hits:** the accuracy shown on Data sources (`pictures.py`).
- **Does not hit:** [Scan matches](../scanning/scan-matches.md).

## Surfaces

| Surface | Role |
|---|---|
| `pictures.py`, Data sources (clear) | write |
| `pictures.py` | read |

## See

- Source: `app/pictures.py`
- Spec: [scanning](../../../specs/scanning.md)
