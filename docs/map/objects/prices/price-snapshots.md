---
type: object
cluster: prices
universe: live
status: verified
verified: 2026-12-30 74afc43
description: Price history: each source's and each average's price over time
entity: app/schema.sql:136
tables: [price_snapshots]
---

# Price snapshots

One point of price history for a printing, from one source or the average. Table `price_snapshots`.

## Why this shape

History is per source as well as the average (the price-sources rule), and each point keeps its local-currency amount from its own day, so a past price doesn't move when the exchange rate does. Old points are thinned to weekly or monthly, with `samples` saying how many days one stands for.

## Shape

- `card_id`, `variant`, `source` (a source, the average, or ≈ another printing), `price`, `captured_at`, `basis`.
- `local`, `local_currency`; for an average `low`, `low_source`, `high`, `high_source`; `samples`.
- `source = 'cardmarket'` rows are leftovers from before Cardmarket was dropped.

Citations: `app/schema.sql:136`, `app/prices.py:84` (`apply_tcgcsv`), `app/prices.py:609` (`_history`), `app/value.py:420` (`_thin`)

## Connected to

- **owns:** nothing.
- **owned-by:** written by [Prices](prices.md) work.
- **joins:** [Cards](../collection/cards.md).
- **looks-like-but-is-not:** [Prices](prices.md), today's price.

## If you change this

- **Hits:** the card page's price chart (`routes/cards.py`), value over time (`value.py`), Home movers, `fx.py`, clearing history on Data sources.
- **Does not hit:** [Prices](prices.md): deleting history never changes today's price.

## Surfaces

| Surface | Role |
|---|---|
| `prices.py`, `value.py`, `catalog.remove_set`, upgrades | write |
| card page, value, Home | read |

## See

- Source: `app/prices.py`, `app/value.py`
- Spec: [prices](../../../specs/prices.md)
