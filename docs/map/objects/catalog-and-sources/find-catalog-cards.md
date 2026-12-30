---
type: object
cluster: catalog-and-sources
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Every card of every downloaded TCGdex set, for Find and search
entity: app/catalog.sql:162
tables: [index_cards]
---

# Find catalog cards

One card in the local card catalog. Table `catalog.index_cards`.

## Why this shape

Names are stored folded (`folded`) and in a full-text index (`index_names`, FTS5 trigrams when SQLite has it) so any part of a name matches. Nothing here has prices. `detail` keeps TCGdex's details so a set can be copied in without a download.

## Shape

- Key (`lang`, `id`); `set_id`, `local_id`, `name`, `folded`, `image`, `rarity`, `illustrator`, `kind`, `dex_ids` (JSON), `detail` (JSON).

Citations: `app/catalog.sql:162`, `app/card_index.py:154`

## Connected to

- **owns:** nothing.
- **owned-by:** [Find catalog sets](find-catalog-sets.md).
- **joins:** [Card arts](../arts-and-pictures/card-arts.md).
- **looks-like-but-is-not:** [Cards](../collection/cards.md).

## If you change this

- **Hits:** Find and search (`web.py`, `find_arts.py`), dexGRID points (`grid.py`), art grouping (`arts.py`), data fixes, binders.
- **Does not hit:** [Cards](../collection/cards.md).

## Surfaces

| Surface | Role |
|---|---|
| `card_index.py` | writes |
| Find, dexGRID, arts, data fixes, binders | read |

## See

- Source: `app/card_index.py`
- Spec: [sets and search](../../../specs/sets-and-search.md)
