---
type: object
cluster: collection
universe: live
status: verified
verified: 2026-12-24 74afc43
description: A set of cards in one language, with its printed and full totals
entity: app/schema.sql:14
tables: [sets]
---

# Sets

A set in one language: `sv03` and `fr:sv03` are two rows. Product word: set; table `sets`.

## Why this shape

Language is part of the set, not of the card, because TCGdex publishes each language as its own set list with its own totals. `printed_total` (the "/197" on the card) and `total` (including secret rares) are both kept, because completion and "main set" depend on the first.

## Shape

- Key `set_id`; `language` (default `en`); `name`, `series`, `release_date`.
- `printed_total`, `total`; `logo_url`, `symbol_url`; `english_name` for Japanese and Chinese sets.

Citations: `app/schema.sql:14`

## Connected to

- **owns:** [Cards](cards.md) (`cards.set_id`).
- **owned-by:** none.
- **joins:** [Purchases](purchases.md) (`set_id`), [CardTrader tables](../prices/cardtrader-tables.md) (`ct_sets`).
- **looks-like-but-is-not:** [Find catalog sets](../catalog-and-sources/find-catalog-sets.md), every set Find knows about, loaded or not.

## If you change this

- **Hits:** set pages and completion, the language a price is worked out in (`prices.resolve` reads `sets.language`), CardTrader set matching, English names for Asian sets (`english.py`).
- **Does not hit:** [Cards](cards.md): changing a set's totals doesn't renumber its cards.

## Surfaces

| Surface | Role |
|---|---|
| `catalog.py`, `catalog_load.py`, `chinese.py`, `english.py`, `handmade.py`, `data_fixes.py` | write |
| set pages, search, prices, binders, exports | read |

## See

- Source: `app/schema.sql`
- Spec: [sets and search](../../../specs/sets-and-search.md)
