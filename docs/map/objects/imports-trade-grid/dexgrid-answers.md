---
type: object
cluster: imports-trade-grid
universe: live
status: verified
verified: 2026-12-24 74afc43
description: The Pokémon a player put in each square, with points
entity: app/db.py:747
tables: [grid_answers]
---

# dexGRID answers

The Pokémon a login put in one square of a day's grid, and its points. Table `grid_answers`.

## Why this shape

`new` marks the first time this login used that Pokémon. Points come from how many cards each Pokémon has in the local card catalog.

## Shape

- Key (`user_id`, `day`, `square`); `dex_id`, `points`, `new`, `at`.

Citations: `app/db.py:747`, `app/grid.py:235`

## Connected to

- **owns:** nothing.
- **owned-by:** [dexGRID plays](dexgrid-plays.md).
- **joins:** [Find catalog cards](../catalog-and-sources/find-catalog-cards.md) for points.
- **looks-like-but-is-not:** [Pokémon cards](../chases-and-pokemon/pokemon-cards.md).

## If you change this

- **Hits:** the grid page and Remove answer (`grid.py`).
- **Does not hit:** [Copies](../collection/copies.md).

## Surfaces

| Surface | Role |
|---|---|
| `grid.py` | writes and reads |

## See

- Source: `app/grid.py`
- Spec: [dexGRID](../../../specs/dexgrid.md)
