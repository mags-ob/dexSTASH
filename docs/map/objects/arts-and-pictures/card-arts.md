---
type: object
cluster: arts-and-pictures
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Art grouping for every Pokémon, from the Enhanced Search fingerprints
entity: app/catalog.sql:182
tables: [card_arts]
---

# Card arts

Which cards of any Pokémon share an illustration. Table `catalog.card_arts`.

## Why this shape

Built for every Pokémon (not only followed ones) from the Enhanced Search fingerprints and rebuilt after they change, so it lives in the catalog database. Only cards that share art with another card are stored. Followed Pokémon keep their own [Arts](arts.md), which come first.

## Shape

- Key `card_id`; `dex_id`, `art` (the cover card id), `secret` (a rainbow or gold version).

Citations: `app/catalog.sql:182`, `app/arts.py:1` (module docstring), `app/arts.py:89`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Find catalog cards](../catalog-and-sources/find-catalog-cards.md), [Art fixes](art-fixes.md).
- **looks-like-but-is-not:** [Arts](arts.md).

## If you change this

- **Hits:** Find's one-tile-per-art results and art lookups (`arts.py`).
- **Does not hit:** [Arts](arts.md).

## Surfaces

| Surface | Role |
|---|---|
| `art_report.py` | reads (the card page's "Why these are one art" sheet, #131; `flagged` for the data fix workbench, #167) |
| `arts.py` | writes and reads |

## See

- Source: `app/arts.py`
