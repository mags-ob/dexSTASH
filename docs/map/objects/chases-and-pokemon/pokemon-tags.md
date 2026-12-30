---
type: object
cluster: chases-and-pokemon
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Words added to a Pokémon for Describe search, and automatic ones hidden
entity: app/schema.sql:502
tables: [pokemon_tags, pokemon_tag_hidden]
---

# Pokémon tags

A Pokémon's own words, added with "+ word" and searched by Describe ("Don't know the name?"), plus the automatic words someone hid. Tables `pokemon_tags`, `pokemon_tag_hidden`.

## Why this shape

Shared by the collection. Hiding is its own table so the automatic words don't come back on the next build.

## Shape

- `pokemon_tags`: key (`dex`, `tag`), case-insensitive; `source` (default `mine`), `added_by`, `added_at`.
- `pokemon_tag_hidden`: key (`dex`, `tag`).

Citations: `app/schema.sql:502`, `app/pokemon_words.py:45`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** a Pokémon by dex number.
- **looks-like-but-is-not:** [Card tags](../collection/card-tags.md).

## If you change this

- **Hits:** Describe search and the Pokémon's tag chips (`pokemon_words.py`, `web.py`), Data sources.
- **Does not hit:** [Card tags](../collection/card-tags.md).

## Surfaces

| Surface | Role |
|---|---|
| `pokemon_words.py`, `tags.py` | write |
| Describe search, Data sources | read |

## See

- Source: `app/pokemon_words.py`
- Spec: [sets and search](../../../specs/sets-and-search.md)
