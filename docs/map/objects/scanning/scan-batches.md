---
type: object
cluster: scanning
universe: live
status: verified
verified: 2026-12-30 74afc43
description: A batch of scanned photos, or a trade, waiting to be reviewed
entity: app/schema.sql:275
tables: [scan_batches]
---

# Scan batches

One go at taking card photos, which can be left and picked up later; a trade is a batch too. Product words: batch, trade; table `scan_batches`.

## Why this shape

The batch carries what applies to all its cards (language, where you got them), so each photo needn't ask. A trade reuses batches (`trade_with` set) rather than a table of its own, so trade scans get reading, review and adding for free. Adding a scan deletes its photo and read text at once, so only the outcome stays. A deleted (skipped) scan keeps its photo for Put back until the batch is done: Add all with nothing left to match, Delete batch, or Clear finished batches (`app/scans.py:292`, `app/scans.py:315`, `app/routes/scans.py:984`).

## Shape

- `id`, `collection_id`, `created_by`, `origin`, `language` (decides which sets cards are matched against), `name`, `created_at`.
- Added by steps: `trade_with` (a trade), `touched_at`.

Citations: `app/schema.sql:275`, `app/db.py:618` (`trade_with`), `app/db.py:676`, `app/scans.py:65`

## Connected to

- **owns:** [Scans](scans.md), [Trade invites](../imports-trade-grid/trade-invites.md), [Trade agreements](../imports-trade-grid/trade-agreements.md).
- **owned-by:** a collection.
- **joins:** [Binders](../binders/binders.md) when scanning into a binder (`binder_scan.py`).
- **looks-like-but-is-not:** [Import batches](../imports-trade-grid/import-batches.md), which come from a file.

## If you change this

- **Hits:** Scan and batch review pages (`scans.py`, `routes/scans.py`), trades (`trade_link.py`, `routes/trade_link.py`), scanning into a binder.
- **Does not hit:** [Copies](../collection/copies.md): nothing is owned until a scan is added.

## Surfaces

| Surface | Role |
|---|---|
| `scans.py`, `binder_scan.py`, database steps | write |
| scan pages, trade link | read |

## See

- Source: `app/scans.py`
- Spec: [scanning](../../../specs/scanning.md)
