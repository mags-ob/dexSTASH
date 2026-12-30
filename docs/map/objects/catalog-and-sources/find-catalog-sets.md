---
type: object
cluster: catalog-and-sources
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Every TCGdex set in a language, downloaded for Find and search
entity: app/catalog.sql:146
tables: [index_sets]
---

# Find catalog sets

One TCGdex set in the local card catalog, with its details. Table `catalog.index_sets`.

## Why this shape

Find and search answer from a local copy rather than asking TCGdex each time; a language is downloaded the first time someone searches in it, in the background. The set's own details are kept too, so it can be copied into [Sets](../collection/sets.md) without another download (`catalog.copy_set`).

## Shape

- Key (`lang`, `set_id`); `cards` (kept), `listed` (what TCGdex said), `fetched_at`; `name`, `series`, `release_date`, `printed_total`, `total`, `logo`, `symbol`.

Citations: `app/catalog.sql:146`, `app/card_index.py:1` (module docstring), `app/card_index.py:161`

## Connected to

- **owns:** [Find catalog cards](find-catalog-cards.md).
- **owned-by:** none.
- **joins:** none by key.
- **looks-like-but-is-not:** [Sets](../collection/sets.md), the sets actually loaded.

## If you change this

- **Hits:** Find, search, loading a set (`catalog.py`, `catalog_load.py`), binders' set lists, the nightly refetch.
- **Does not hit:** [Sets](../collection/sets.md).

## Surfaces

| Surface | Role |
|---|---|
| `card_index.py`, Data sources | write |
| Find, catalog, binders | read |

## See

- Source: `app/card_index.py`
- Spec: [sets and search](../../../specs/sets-and-search.md)
