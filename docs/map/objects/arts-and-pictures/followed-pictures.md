---
type: object
cluster: arts-and-pictures
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Saved picture copies for followed cards that aren't in cards
entity: app/schema.sql:612
tables: [followed_pictures]
---

# Followed pictures

Where the saved picture of a followed card lives, for cards on Pokémon and artist pages that aren't stored in [Cards](../collection/cards.md). Table `followed_pictures`.

## Why this shape

Cards in `cards` keep their saved picture on the row; followed cards outside it need their own place.

## Shape

- Key `card_id`; `saved_picture`, `saved_from`, `saved_src`, `checked_at`.

Citations: `app/schema.sql:612`, `app/card_pictures.py:542`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Pokémon cards](../chases-and-pokemon/pokemon-cards.md).
- **looks-like-but-is-not:** the `saved_picture` columns on [Cards](../collection/cards.md).

## If you change this

- **Hits:** the picture saver (`card_pictures.py`).
- **Does not hit:** [Cards](../collection/cards.md).

## Surfaces

| Surface | Role |
|---|---|
| `card_pictures.py` | writes and reads |

## See

- Source: `app/card_pictures.py`
