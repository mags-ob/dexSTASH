---
type: object
cluster: imports-trade-grid
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Each side's agreement to a trade, valid only while nothing changes
entity: app/db.py:636
tables: [trade_agreed]
---

# Trade agreements

Each side's "agreed" on a trade. Table `trade_agreed`.

## Why this shape

An agreement stores the trade's `rev` when given and counts only while the rev still matches, so any change to the trade clears it.

## Shape

- Key (`batch_id`, `side`); `side` (`mine` or `theirs`), `rev`, `at`.

Citations: `app/db.py:636`, `app/trade_link.py:213`

## Connected to

- **owns:** nothing.
- **owned-by:** [Scan batches](../scanning/scan-batches.md).
- **joins:** [Trade invites](trade-invites.md).
- **looks-like-but-is-not:** a finished trade, which is the batch's scans being added.

## If you change this

- **Hits:** the trade pages, `scans.py`.
- **Does not hit:** [Copies](../collection/copies.md).

## Surfaces

| Surface | Role |
|---|---|
| `trade_link.py`, `scans.py` | write |
| `trade_link.py` | read |

## See

- Source: `app/trade_link.py`
