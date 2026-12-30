---
type: object
cluster: chases-and-pokemon
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Photos someone added to a chased card's Chase box
entity: app/schema.sql:454
tables: [chase_photos]
---

# Chase photos

A photo added to a chased card's ★ Chase box. Table `chase_photos`.

## Why this shape

The row holds only the file's path under `/card-photos/`; `catalog.remove_set` reads the paths before deleting rows so the files can go too.

## Shape

- `id`, `collection_id`, `card_id`, `photo`, `added_by`, `added_at`.

Citations: `app/schema.sql:454`, `app/chase_box.py:55`, `app/catalog.py:264`

## Connected to

- **owns:** nothing.
- **owned-by:** a collection, per card.
- **joins:** [Chases](chases-wants.md) by card.
- **looks-like-but-is-not:** a card's own photo in [Card extras](../collection/card-extras.md).

## If you change this

- **Hits:** the Chase box, `catalog.remove_set`.
- **Does not hit:** [Card extras](../collection/card-extras.md).

## Surfaces

| Surface | Role |
|---|---|
| `chase_box.py`, `catalog.py` | write and read |

## See

- Source: `app/chase_box.py`
