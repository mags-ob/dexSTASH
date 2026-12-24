---
type: object
cluster: prices
universe: leftover
status: verified
verified: 2026-12-24 74afc43
description: Which PriceCharting product each printing matched (paused source)
entity: app/catalog.sql:110
tables: [pc_matches]
---

# PriceCharting matches

Which PriceCharting product a printing matched, checked weekly. Table `catalog.pc_matches`.

## Why this shape

PriceCharting is "Coming soon" under Price sources: a saved key was removed at the upgrade, and `pricecharting.py` returns at once without a token. The table and code stay so the source can come back without a new database step.

## Shape

- Key (`card_id`, `variant`); `product_id`, `name`, `console`, `checked_at`.

Citations: `app/catalog.sql:110`, `app/pricecharting.py:144` (returns when there's no token), `app/pricecharting.py:157`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Cards](../collection/cards.md); quotes would go to [Price quotes](price-quotes.md) as `pricecharting`.
- **looks-like-but-is-not:** a PriceCharting price typed by hand, in [Typed prices](typed-prices.md).

## If you change this

- **Hits:** nothing in use today, while the source is paused.
- **Does not hit:** [Typed prices](typed-prices.md): typed PriceCharting prices still count.

## Surfaces

| Surface | Role |
|---|---|
| `pricecharting.py` | writes and reads (only with a token) |

## See

- Source: `app/pricecharting.py`
