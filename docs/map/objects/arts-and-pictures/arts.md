---
type: object
cluster: arts-and-pictures
universe: live
status: verified
verified: 2026-12-24 74afc43
description: One illustration shared by printings across languages, for a followed Pokémon
entity: app/schema.sql:413
tables: [arts]
---

# Arts

One illustration of a followed Pokémon or artist, which several cards in several languages share. Product word: art; table `arts`.

## Why this shape

Grouping by illustration lets a page show one tile per art. These rows are rebuilt by `chase.regroup` from picture fingerprints, and [Art fixes](art-fixes.md) are applied on top every time, so hand fixes survive.

## Shape

- `id`, `dex_id`, `cover_card_id`.

Citations: `app/schema.sql:413`, `app/chase.py:557` (`regroup`)

## Connected to

- **owns:** [Art cards](art-cards.md).
- **owned-by:** [Followed Pokémon](../chases-and-pokemon/followed-pokemon.md).
- **joins:** [Art fixes](art-fixes.md).
- **looks-like-but-is-not:** [Card arts](card-arts.md), the same idea for every Pokémon.

## If you change this

- **Hits:** Pokémon pages and art tiles (`chase_pages.py`), `arts.py` lookups.
- **Does not hit:** [Card arts](card-arts.md).

## Surfaces

| Surface | Role |
|---|---|
| `art_report.py` | reads (the card page's "Why these are one art" sheet, #131; `flagged` for the data fix workbench, #167) |
| `chase.py` | writes |
| `arts.py`, `chase_pages.py` | read |

## See

- Source: `app/chase.py`
- Spec: [chases](../../../specs/chases.md)
