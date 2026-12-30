---
type: object
cluster: arts-and-pictures
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Card illustrators someone can follow
entity: app/schema.sql:383
tables: [artists]
---

# Artists

A card illustrator, by name. Table `artists`.

## Why this shape

`norm` (the name without accents, lower case) is unique, so spellings that differ only in accents are one artist. A followed artist borrows the Pokémon machinery: its id is stored negated as a `dex_id`.

## Shape

- `id`, `norm` (unique), `name` (as TCGdex writes it).

Citations: `app/schema.sql:383`, `app/chase.py:71` (`artist_key`)

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Followed Pokémon](../chases-and-pokemon/followed-pokemon.md) under `dex_id = -id`.
- **looks-like-but-is-not:** `pokemon_cards.illustrator`, the name on each card.

## If you change this

- **Hits:** artist pages (`chase.py`, `web.py`).
- **Does not hit:** [Pokémon cards](../chases-and-pokemon/pokemon-cards.md).

## Surfaces

| Surface | Role |
|---|---|
| `chase.py` | writes and reads |

## See

- Source: `app/chase.py`
