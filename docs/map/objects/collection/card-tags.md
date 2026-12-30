---
type: object
cluster: collection
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Tags on cards, automatic or your own, and the ones hidden
entity: app/schema.sql:467
tables: [card_tags, card_tag_hidden]
---

# Card tags

Tags shown on a card: automatic ones worked out from card data, and ones people add. A hidden tag is one a person turned off. Tables `card_tags`, `card_tag_hidden`.

## Why this shape

Both kinds share one table, told apart by `kind` (`auto` or `mine`), so search and chips read one place. Hiding an automatic tag is a separate table so the next automatic pass doesn't bring it back.

## Shape

- `card_tags`: key (`card_id`, `tag`), tag case-insensitive; `kind`, `added_by`, `added_at`.
- `card_tag_hidden`: key (`card_id`, `tag`).

Citations: `app/schema.sql:467`, `app/schema.sql:476`, `app/tags.py:118`, `app/tags.py:210`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Cards](cards.md).
- **looks-like-but-is-not:** [Pokémon tags](../chases-and-pokemon/pokemon-tags.md), the same idea for Pokémon.

## If you change this

- **Hits:** tag chips and tag search (`tags.py`).
- **Does not hit:** [Pokémon tags](../chases-and-pokemon/pokemon-tags.md).

## Surfaces

| Surface | Role |
|---|---|
| `tags.py` | writes and reads |

## See

- Source: `app/tags.py`
