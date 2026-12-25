---
type: object
cluster: scanning
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Cards a matched scan points at, kept priced until it's added
entity: app/schema.sql:655
tables: [scan_matches]
---

# Scan matches

The card a matched scan points at while the photo waits to be added. Table `scan_matches`.

## Why this shape

It lets `prices.py` count a scanned card as kept, so it has a price on the review page before anyone adds it.

## Shape

- Key (`scan_id`, `card_id`).

Citations: `app/schema.sql:655`, `app/scans.py:1357`, `app/prices.py:140`

## Connected to

- **owns:** nothing.
- **owned-by:** [Scans](scans.md).
- **joins:** [Cards](../collection/cards.md).
- **looks-like-but-is-not:** `scans.guesses_json`, the list of guesses.

## If you change this

- **Hits:** which cards are kept and priced (`prices.KEPT_SQL`), batch review.
- **Does not hit:** [Copies](../collection/copies.md).

## Surfaces

| Surface | Role |
|---|---|
| `scans.py` | writes |
| `scans.py`, `prices.py` | read |

## See

- Source: `app/scans.py`
