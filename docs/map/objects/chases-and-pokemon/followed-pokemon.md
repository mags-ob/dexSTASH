---
type: object
cluster: chases-and-pokemon
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Pokémon and artists the household follows, whose every card is collected
entity: app/schema.sql:371
tables: [followed_pokemon]
---

# Followed Pokémon

A Pokémon or artist the household follows, so all its cards in every language are collected for its page. Table `followed_pokemon`.

## Why this shape

Only followed ones are processed, which keeps the work small. A followed artist sits here too, under `dex_id = -artists.id`, so updates, prices and art grouping cover artists with the same code.

## Shape

- Key (`collection_id`, `dex_id`); `name` (English), `added_by`, `added_at`, `checked_at` (last follow job or Check for updates).

Citations: `app/schema.sql:371`, `app/schema.sql:383` (artists' negative ids), `app/chase.py:139` (`follow`)

## Connected to

- **owns:** [Pokémon cards](pokemon-cards.md) and [Arts](../arts-and-pictures/arts.md) by `dex_id`.
- **owned-by:** a collection.
- **joins:** [Artists](../arts-and-pictures/artists.md) (negative ids).
- **looks-like-but-is-not:** [Chases](chases-wants.md), single cards.

## If you change this

- **Hits:** Pokémon and artist pages (`routes/pokemon.py`, `chase.py`), prices and pictures for their cards (`prices.py`, `card_pictures.py`), art grouping (`arts.py`), Data sources.
- **Does not hit:** [Chases](chases-wants.md): following a Pokémon adds no chases.

## Surfaces

| Surface | Role |
|---|---|
| `chase.py` | writes |
| Pokémon pages, prices, pictures, arts, Data sources | read |

## See

- Source: `app/chase.py`
- Spec: [chases](../../../specs/chases.md)
