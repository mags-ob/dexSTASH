---
type: object
cluster: prices
universe: live
status: verified
verified: 2026-12-30 74afc43
description: One source's price for one printing: the input to the average
entity: app/catalog.sql:125
tables: [price_quotes]
---

# Price quotes

What one price source says one printing costs, in that source's currency. Product words: price source, price quote; table `catalog.price_quotes`.

## Why this shape

Every source's current price comes in here, so adding a source means adding quotes, not a new path to the screen (the one-price-path rule). Sources also add their own history points to [Price snapshots](price-snapshots.md) (`app/prices.py:95`, `app/prices.py:120`), and TCGdex's raw pricing is kept on the card (`cards.pricing_json`). It lives in the catalog database because quotes can be downloaded again, so backups skip it. A quote with an empty `variant` belongs to no one printing and is placed by `prices.resolve` (for example onto the base printing).

## Shape

- Key (`card_id`, `variant`, `source`); `price` and `currency` as the source gave them; `low`, `mid`, `basis`, `ref`, `url`.
- `updated_at` (when dexSTASH fetched it) and `source_updated_at` (the source's own date).
- `conditions`: CardTrader's per-condition prices and listing counts, JSON, only conditions with listings.

Citations: `app/catalog.sql:125`, `app/db.py:473` and `app/db.py:722` (columns added), `app/prices.py:394` (`resolve` reads them)

## Connected to

- **owns:** nothing.
- **owned-by:** none; one row per printing per source.
- **joins:** [Cards](../collection/cards.md); read by [Prices](prices.md).
- **looks-like-but-is-not:** [Typed prices](typed-prices.md) (what a person typed) and [Price snapshots](price-snapshots.md) (history).

## If you change this

- **Hits:** `prices.resolve` (every shown price), each source's writer (`tcgcsv.py`, `cardtrader.py`, `pricecharting.py`, `prices.store` for TCGdex), `extras.py`, the nightly sync. A new column needs a database step that alters `catalog.price_quotes`.
- **Does not hit:** [Prices](prices.md) directly: a new quote shows only after `resolve` runs for that card.

## Surfaces

| Surface | Role |
|---|---|
| `tcgcsv.py`, `cardtrader.py`, `pricecharting.py`, `prices.store`, `web.py`, upgrades | write |
| `prices.resolve`, `sync.py`, `extras.py` | read |

## See

- Source: `app/prices.py`
- Spec: [prices](../../../specs/prices.md), [data sources](../../../specs/data-sources.md)
