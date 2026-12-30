---
type: object
cluster: prices
universe: live
status: verified
verified: 2026-12-30 74afc43
description: The price shown for each printing: the average of its sources, worked out by prices.resolve
entity: app/schema.sql:77
tables: [prices]
---

# Prices

The stored price every page shows for a printing, with its range, sources and condition prices, in dollars and in the install's currency. Table `prices`.

## Why this shape

Pages read this table and never work a price out while drawing, so a page stays fast; `prices.resolve` works the rows out, deleting and rewriting a card's rows whenever a quote or typed price changes. Three other writers touch it: `localize_all` re-saves the local-currency columns at new rates (`app/prices.py:539`), `prune` deletes rows of cards nobody keeps any more (`app/prices.py:161`), and removing a set deletes its cards' rows once nobody uses them (`app/catalog.py:280`). Local-currency columns are stored at resolve time with the rate used, so a page never converts.

## Shape

- Key (`card_id`, `variant`); `price` (USD, the average), `origin`, `basis`, `low`, `mid`, `updated_at`.
- `range_low`, `range_high`, `sources` (JSON, each source with its price and what was left out).
- `local_currency`, `local_rate`, `price_local`, `range_low_local`, `range_high_local`.
- `by_condition` (JSON: what a copy counts at in each condition, and how).
- `origin` values `cardmarket` and `pricecharting` are leftovers of dropped or paused sources.

Citations: `app/schema.sql:77`, `app/prices.py:394` (`resolve`), `app/prices.py:459` (delete and rewrite)

## Connected to

- **owns:** nothing.
- **owned-by:** worked out from [Price quotes](price-quotes.md), [Typed prices](typed-prices.md) and [Exchange rates](exchange-rates.md).
- **joins:** [Cards](../collection/cards.md); which printings get a row depends on [Copies](../collection/copies.md) and [Chases](../chases-and-pokemon/chases-wants.md).
- **looks-like-but-is-not:** [Price snapshots](price-snapshots.md), the history.

## If you change this

- **Hits:** every price on every page (`value.py`, `home.py`, `tile_prices.py`, `collection.py`, `spending.py`, scans, exports, `web.py`). A column change also needs `PRICE_COLUMNS` in `prices.py` and a database step.
- **Does not hit:** [Price quotes](price-quotes.md): editing a row here by hand is undone the next time `resolve` runs.

## Surfaces

| Surface | Role |
|---|---|
| `prices.resolve` | writes (works the rows out) |
| `prices.localize_all`, `prices.prune`, `catalog.remove_set`, database steps | update or delete |
| every page with a price, exports | read |

## See

- Source: `app/prices.py`
- Spec: [prices](../../../specs/prices.md)
