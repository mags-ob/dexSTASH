---
type: object
cluster: prices
universe: live
status: verified
verified: 2026-12-24 74afc43
description: TCGCSV's daily TCGplayer dumps: groups, products, prices and matches
entity: app/catalog.sql:55
tables: [tcgcsv_groups, tcgcsv_sets, tcgcsv_cards, tcgcsv_products, tcgcsv_product_prices, tcgcsv_group_reads, tcgcsv_prices]
---

# TCGCSV tables

What dexSTASH reads from TCGCSV (TCGplayer's prices as daily files): groups and products, their prices, and which of our cards and sets each matches. All in the catalog database.

## Why this shape

TCGCSV is read in whole groups, so groups and products are kept and matched once, and `tcgcsv_group_reads` remembers what was read to skip it next time. `tcgcsv_prices` is the per-printing result; the quote that counts goes to [Price quotes](price-quotes.md) as source `tcgplayer`, basis `tcgcsv`.

## Shape

- `tcgcsv_groups`, `tcgcsv_sets` (our set ↔ group), `tcgcsv_cards` (our card ↔ product).
- `tcgcsv_products` (key `group_id`, `product_id`; `number`, `name`, `market`), `tcgcsv_product_prices`, `tcgcsv_group_reads`.
- `tcgcsv_prices`: key (`card_id`, `variant`); `market`, `low`, `mid`, `updated_at`.

Citations: `app/catalog.sql:55`, `app/catalog.sql:80`, `app/tcgcsv.py:183`, `app/tcgcsv.py:487`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Cards](../collection/cards.md), [Sets](../collection/sets.md), [Price quotes](price-quotes.md).
- **looks-like-but-is-not:** [CardTrader tables](cardtrader-tables.md).

## If you change this

- **Hits:** TCGplayer prices (`tcgcsv.py`), tile prices for cards not in a stash (`tile_prices.py`), data fixes, English set names, upgrades.
- **Does not hit:** [Prices](prices.md) directly: only via quotes and `resolve`.

## Surfaces

| Surface | Role |
|---|---|
| `tcgcsv.py`, `data_fixes.py`, upgrades | write |
| `tile_prices.py`, `web.py`, `english.py`, `catalog.py` | read |

## See

- Source: `app/tcgcsv.py`
- Spec: [data sources](../../../specs/data-sources.md)
