---
type: object
cluster: arts-and-pictures
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Fingerprints of confirmed scans, so matching learns from them
entity: app/schema.sql:546
tables: [picture_learned]
---

# Learned pictures

The fingerprint of a scan someone confirmed, so Enhanced Search can match that card better next time. Table `picture_learned`.

## Why this shape

Only the fingerprint (512 numbers) is kept, never the photo, and at most 5 per card.

## Shape

- Key `key` (`scan:<id>`); `card_id`, `set_id`, `lang`, `vector` (512 float32), `at`.

Citations: `app/schema.sql:546`, `app/pictures.py:697`, `app/scan_worker.py:136`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Cards](../collection/cards.md).
- **looks-like-but-is-not:** [Picture scores](picture-scores.md).

## If you change this

- **Hits:** picture matching in the scanner (`scan_worker.py`), Data sources (clear).
- **Does not hit:** [Scans](../scanning/scans.md).

## Surfaces

| Surface | Role |
|---|---|
| `pictures.py`, Data sources | write |
| `pictures.py`, `scan_worker.py` | read |

## See

- Source: `app/pictures.py`
- Spec: [scanning](../../../specs/scanning.md)
