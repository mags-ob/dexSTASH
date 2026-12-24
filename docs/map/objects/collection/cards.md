---
type: object
cluster: collection
universe: live
status: verified
verified: 2026-12-24 74afc43
description: A printing's card in the catalog: one card from one set in one language
entity: app/schema.sql:28
tables: [cards]
---

# Cards

A row is one card from one set in one language (a "printing" in the app is a card plus a variant such as reverse holo). Product word: card; table `cards`.

## Why this shape

The id is TCGdex's own (`sv03-125`, `fr:sv03-125` for other languages), so a card downloaded again lands on the same row and everything that points at it (copies, chases, notes, prices) keeps working. Which printings exist is a set of `has_*` flags rather than child rows, because TCGdex sends them as one `variants` object. Hand-added and mainland Chinese cards share the table, told apart by `hand_added_by` and `source`.

## Shape

- Key `id`; `set_id` → [Sets](sets.md).
- `number` as printed, `sort_number` for ordering, `is_main_set` for secret rares.
- Printing flags `has_normal`, `has_reverse`, `has_holo`, `has_first_ed`, `has_star`, `has_star2`.
- `source` NULL for TCGdex, `chs` for PTCG-CHS-Datasets; `twin_*` the English version of a Chinese card.
- Picture columns (`saved_picture`, `found_image` and others) are added by database steps, not in `schema.sql`.

Citations: `app/schema.sql:28`, `app/db.py:930` (columns added later), `app/catalog.py:255` (`remove_set`)

## Connected to

- **owns:** nothing by key; many tables point at `cards.id` without a foreign key.
- **owned-by:** [Sets](sets.md).
- **joins:** [Copies](copies.md), [Chases](../chases-and-pokemon/chases-wants.md), [Notes](notes.md), [Prices](../prices/prices.md), [Price quotes](../prices/price-quotes.md), [Card extras](card-extras.md).
- **looks-like-but-is-not:** [Find catalog cards](../catalog-and-sources/find-catalog-cards.md), the downloaded index Find searches; a card only gets a `cards` row once its set is loaded.

## If you change this

- **Hits:** every page that shows a card (about 45 modules read it), price matching (`prices.resolve`, `cardtrader.py`, `tcgcsv.py`), picture saving (`card_pictures.py`), exports, and `remove_set`, which deletes a set's cards once nobody keeps any.
- **Does not hit:** [Copies](copies.md): the quantity, condition and printing a person owns live there, not here.

## Surfaces

| Surface | Role |
|---|---|
| `catalog.py`, `catalog_load.py`, `chinese.py`, `handmade.py`, `data_fixes.py` | write (load, hand-add, fix) |
| pages, prices, scans, imports, exports | read |

## See

- Source: `app/schema.sql`, `app/catalog.py`
- Spec: [sets and search](../../../specs/sets-and-search.md)
