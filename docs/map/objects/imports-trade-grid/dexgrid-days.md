---
type: object
cluster: imports-trade-grid
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Each day's dexGRID puzzle rules
entity: app/db.py:743
tables: [grid_days]
---

# dexGRID days

The rules of each day's dexGRID: three row rules and three column rules. Table `grid_days`.

## Why this shape

Everyone on the server gets the same grid on the same day (the app's time zone), so it's made once and stored. Rules come from PokéAPI species files already downloaded; nothing here reaches another site.

## Shape

- Key `day`; `rules` (JSON), `made_at`.

Citations: `app/db.py:743`, `app/grid.py:1` (module docstring), `app/grid.py:156`

## Connected to

- **owns:** [dexGRID answers](dexgrid-answers.md) and [dexGRID plays](dexgrid-plays.md) by day.
- **owned-by:** none.
- **joins:** none.
- **looks-like-but-is-not:** [Daily Pokémon](../chases-and-pokemon/daily-pokemon.md).

## If you change this

- **Hits:** the dexGRID tab (`grid.py`).
- **Does not hit:** [Daily Pokémon](../chases-and-pokemon/daily-pokemon.md).

## Surfaces

| Surface | Role |
|---|---|
| `grid.py` | writes and reads |

## See

- Source: `app/grid.py`
- Spec: [dexGRID](../../../specs/dexgrid.md)
