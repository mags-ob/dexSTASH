---
type: object
cluster: chases-and-pokemon
universe: live
status: verified
verified: 2026-12-24 74afc43
description: The shared theme Pokémon picked for each day
entity: app/schema.sql:349
tables: [daily_pokemon]
---

# Daily Pokémon

The theme Pokémon of the day, shared by everyone on the install. Table `daily_pokemon`.

## Why this shape

Picked on the first request of the day and stored, so every login sees the same one and it never changes mid-day. The pick avoids yesterday's Pokémon and comes only from Pokémon with a worked-out palette.

## Shape

- Key `day`; `species_id`, `shiny`.

Citations: `app/schema.sql:349`, `app/themes.py:349` (`daily_pick`)

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Pokémon palette](pokemon-palette.md) (the pool).
- **looks-like-but-is-not:** [Login theme](../accounts-and-settings/login-theme.md), a login's own choice.

## If you change this

- **Hits:** the themed header and Home (`themes.py`).
- **Does not hit:** [Login theme](../accounts-and-settings/login-theme.md).

## Surfaces

| Surface | Role |
|---|---|
| `themes.py` | writes and reads |

## See

- Source: `app/themes.py`
