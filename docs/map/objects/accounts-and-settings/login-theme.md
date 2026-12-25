---
type: object
cluster: accounts-and-settings
universe: live
status: verified
verified: 2026-12-24 74afc43
description: A login's theme choice: a fixed Pokémon or the daily one
entity: app/schema.sql:344
tables: [user_theme]
---

# Login theme

Which Pokémon theme a login uses: a fixed one, or the daily one. Table `user_theme`.

## Why this shape

No row means Bulbasaur, so a new login needs nothing written. Dark or light mode is on [Logins](logins.md), not here.

## Shape

- Key `user_id`; `mode` (`fixed` or `daily`), `species_id`.

Citations: `app/schema.sql:344`, `app/themes.py:307`

## Connected to

- **owns:** nothing.
- **owned-by:** [Logins](logins.md).
- **joins:** [Daily Pokémon](../chases-and-pokemon/daily-pokemon.md), [Pokémon palette](../chases-and-pokemon/pokemon-palette.md).
- **looks-like-but-is-not:** [Theme settings](theme-settings.md), shared by everyone.

## If you change this

- **Hits:** the theme on every page (`themes.py`), welcome.
- **Does not hit:** [Theme settings](theme-settings.md).

## Surfaces

| Surface | Role |
|---|---|
| `themes.py`, `auth.py` | write |
| `themes.py`, `welcome.py` | read |

## See

- Source: `app/themes.py`
