---
type: object
cluster: arts-and-pictures
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Hand fixes to art grouping, kept through every regroup
entity: app/schema.sql:431
tables: [art_fixes]
---

# Art fixes

A person's fix to how cards are grouped into arts: join this card to that art, or take it out alone. Table `art_fixes`.

## Why this shape

Arts are rebuilt from fingerprints, so a fix has to live apart and be applied every time. `left_card_id` remembers the art a card left, for "Not this art" and Undo.

## Shape

- Key (`dex_id`, `card_id`); `join_card_id` (put it in that card's art) or NULL (on its own), `left_card_id`, `by`, `at`.

Citations: `app/schema.sql:431`, `app/chase.py:553` (`fixes_of`), `app/chase.py:604`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Arts](arts.md) and [Card arts](card-arts.md) (both apply them).
- **looks-like-but-is-not:** [Data fixes](../catalog-and-sources/data-fixes.md), which ship with releases.

## If you change this

- **Hits:** art grouping for followed and all Pokémon (`chase.regroup`, `arts.py`), data fixes, upgrades.
- **Does not hit:** [Art cards](art-cards.md) directly: they change at the next regroup.

## Surfaces

| Surface | Role |
|---|---|
| `chase.py`, upgrades | write |
| `chase.py`, `data_fixes.py` | read |

## See

- Source: `app/chase.py`
