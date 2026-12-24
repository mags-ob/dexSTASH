---
type: object
cluster: prices
universe: live
status: verified
verified: 2026-12-24 74afc43
description: CardTrader expansions and blueprints, and which set matches which expansion
entity: app/schema.sql:623
tables: [ct_sets, ct_expansions, ct_blueprints]
---

# CardTrader tables

How dexSTASH finds a card on CardTrader: its expansions, its blueprints (one per card), and which of our sets is which expansion. Tables `ct_sets` (your data), `catalog.ct_expansions`, `catalog.ct_blueprints`.

## Why this shape

The expansion and blueprint lists can be downloaded again (catalog database), but a set picked by hand or by a data fix is a choice, so `ct_sets` is in your data with `picked` saying why. Blueprints carry the TCGplayer id when CardTrader gives one, which is the surest match.

## Shape

- `ct_sets`: key `set_id`; `expansion_id`, `picked` (0 automatic, 1 by hand, 2 by a data fix), `checked_at`.
- `catalog.ct_expansions`: `id`, `code`, `name`, `fetched_at`.
- `catalog.ct_blueprints`: `blueprint_id`, `expansion_id`, `number`, `name`, `tcgplayer_id`, `fetched_at`.

Citations: `app/schema.sql:623`, `app/catalog.sql:92`, `app/catalog.sql:99`, `app/cardtrader.py:192`, `app/cardtrader.py:274`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Sets](../collection/sets.md); its quotes go to [Price quotes](price-quotes.md) with source `cardtrader`.
- **looks-like-but-is-not:** [Data fixes](../catalog-and-sources/data-fixes.md), which may set `ct_sets` rows.

## If you change this

- **Hits:** CardTrader prices (`cardtrader.py`), Data sources' set matching, data fixes, English set names (`english.py`).
- **Does not hit:** [TCGCSV tables](tcgcsv-tables.md).

## Surfaces

| Surface | Role |
|---|---|
| `cardtrader.py`, `data_fixes.py` | write |
| Data sources, `english.py`, `web.py` | read |

## See

- Source: `app/cardtrader.py`
- Spec: [data sources](../../../specs/data-sources.md)
