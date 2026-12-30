---
type: object
cluster: imports-trade-grid
universe: live
status: verified
verified: 2026-12-24 74afc43
description: One login's play of a day: guesses, points, solved
entity: app/db.py:756
tables: [grid_plays]
---

# dexGRID plays

One login's play of one day's grid. Table `grid_plays`.

## Why this shape

Per login, not per collection: each person plays alone.

## Shape

- Key (`user_id`, `day`); `guesses`, `points`, `solved_at`.

Citations: `app/db.py:756`, `app/grid.py:221`

## Connected to

- **owns:** nothing.
- **owned-by:** [Logins](../accounts-and-settings/logins.md), [dexGRID days](dexgrid-days.md).
- **joins:** [dexGRID answers](dexgrid-answers.md).
- **looks-like-but-is-not:** a streak, worked out from plays.

## If you change this

- **Hits:** scores and streaks (`grid.py`).
- **Does not hit:** [dexGRID days](dexgrid-days.md).

## Surfaces

| Surface | Role |
|---|---|
| `grid.py` | writes and reads |

## See

- Source: `app/grid.py`
- Spec: [dexGRID](../../../specs/dexgrid.md)
