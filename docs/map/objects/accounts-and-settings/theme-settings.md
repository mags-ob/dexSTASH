---
type: object
cluster: accounts-and-settings
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Install-wide theme options: only owned Pokémon, sometimes shiny
entity: app/schema.sql:354
tables: [theme_settings]
---

# Theme settings

The theme options shared by every login: pick the daily Pokémon only from owned cards, and sometimes shiny. Table `theme_settings`.

## Why this shape

One row (id 1) shared by everyone.

## Shape

- `id` (1), `only_owned`, `shiny_sometimes`, `updated_by`, `updated_at`.

Citations: `app/schema.sql:354`, `app/themes.py:326`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Daily Pokémon](../chases-and-pokemon/daily-pokemon.md).
- **looks-like-but-is-not:** [Login theme](login-theme.md).

## If you change this

- **Hits:** the daily pick (`themes.daily_pick`).
- **Does not hit:** [Login theme](login-theme.md).

## Surfaces

| Surface | Role |
|---|---|
| `themes.py` | writes and reads |

## See

- Source: `app/themes.py`
