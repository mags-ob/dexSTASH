---
type: object
cluster: scanning
universe: live
status: verified
verified: 2026-12-30 74afc43
description: One photo in a batch: what was read, the guesses, and what was added
entity: app/schema.sql:285
tables: [scans]
---

# Scans

One card photo and its journey: waiting, reading, ready, then added, skipped or expired. Table `scans`.

## Why this shape

`status` drives the work: the scanner picks up `waiting` scans (and `picture_*` ones for Enhanced Search) straight from this table, with no job row. `rev` goes up on every change so the batch page fetches only changed rows. A deleted scan keeps `prev_status` for Put back.

## Shape

- `id`, `batch_id` → [Scan batches](scan-batches.md), `collection_id`, `created_by`, `photo` (NULL once the scan is added, or once its batch is done; a deleted scan keeps it for Put back), `status`.
- `read_json`, `guesses_json` (up to 5), `picture_json`; the result `card_id`, `variant`, `condition`, `quantity`, `paid`, `added_by`, `message`, `done_at`, `rev`, `prev_status`.
- Added by steps: `language`, `language_sure`, `paid_currency`, `side`, `from_line`, `by_guest`, `trade_price`, `in_binder`, `undo_json` and more.

Citations: `app/schema.sql:285`, `app/db.py:279`, `app/db.py:618`, `app/scan_worker.py:79`, `app/scans.py:126`

## Connected to

- **owns:** [Scan matches](scan-matches.md), [Picture scores](../arts-and-pictures/picture-scores.md).
- **owned-by:** [Scan batches](scan-batches.md).
- **joins:** [Cards](../collection/cards.md) (the guess or the card added), [Copies](../collection/copies.md) on Add.
- **looks-like-but-is-not:** [Copy history](../collection/copy-history.md); adding a scan writes history with `source = scan`.

## If you change this

- **Hits:** the scanner (`scan_worker.py`), batch review and Add (`scans.py`, `routes/scans.py`), prices kept for matched scans (`prices.py`), trades, scanning into a binder.
- **Does not hit:** [Learned pictures](../arts-and-pictures/learned-pictures.md): they're written only when a scan is confirmed.

## Surfaces

| Surface | Role |
|---|---|
| `scans.py`, `routes/scans.py`, database steps | write |
| `scan_worker.py`, scan pages, prices, trades | read |

## See

- Source: `app/scans.py`
- Spec: [scanning](../../../specs/scanning.md)
