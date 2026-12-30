---
type: object
cluster: chases-and-pokemon
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Colours worked out from each Pokémon's sprite for themes
entity: app/catalog.sql:8
tables: [pokemon_palette]
---

# Pokémon palette

The colours of each Pokémon's sprite, for light and dark themes. Table `catalog.pokemon_palette`.

## Why this shape

Worked out once per sprite with Pillow and kept in the catalog database, because it can be rebuilt from the sprites and isn't the household's data.

## Shape

- Key (`species_id`, `shiny`); `swatches`, `light`, `dark` (JSON tokens), `extracted_at`.

Citations: `app/catalog.sql:8`, `app/themes.py:241`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Daily Pokémon](daily-pokemon.md), [Login theme](../accounts-and-settings/login-theme.md).
- **looks-like-but-is-not:** [Theme settings](../accounts-and-settings/theme-settings.md).

## If you change this

- **Hits:** themes everywhere (`themes.py`, `web.py`), the daily pick's pool.
- **Does not hit:** [Login theme](../accounts-and-settings/login-theme.md).

## Surfaces

| Surface | Role |
|---|---|
| `themes.py` | writes |
| `themes.py`, `web.py` | read |

## See

- Source: `app/themes.py`
