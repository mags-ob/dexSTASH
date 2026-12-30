---
type: object
cluster: binders
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Pictures used as binder covers or placed across pockets
entity: app/db.py:832
tables: [binder_pictures]
---

# Picture pockets

A picture a household uses on a binder: a card's own picture or a file (Pokémon art, pasted or uploaded), with who made it and where it was found. Product words: cover, picture pocket; table `binder_pictures`.

## Why this shape

Pictures belong to the collection, not one binder, so the same art can be a cover and fill pockets. `found_on` is only ever shown as a link and never fetched (no scraping); credit shows only when filled in.

## Shape

- `id`, `collection_id`, `kind` (`card` or `file`), `card_id`, `file` (in the card photos folder), `art_by`, `found_on`, `created_at`.

Citations: `app/db.py:832`, `app/binder_pictures.py:139`

## Connected to

- **owns:** nothing.
- **owned-by:** a collection.
- **joins:** [Binders](binders.md) (`cover_picture`), [Pockets](pockets.md) (`picture_id`).
- **looks-like-but-is-not:** a card photo in [Card extras](../collection/card-extras.md).

## If you change this

- **Hits:** covers and picture pockets (`binder_pictures.py`, `routes/binders.py`), pockets, shared binders, the export.
- **Does not hit:** [Cards](../collection/cards.md): a `card` picture points at a card but doesn't change it.

## Surfaces

| Surface | Role |
|---|---|
| `binder_pictures.py` | writes |
| pockets, binder pages, export | read |

## See

- Source: `app/binder_pictures.py`
- Spec: [binders](../../../specs/binders.md)
