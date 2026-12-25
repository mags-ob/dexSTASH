---
type: object
cluster: chases-and-pokemon
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Links (a listing, a video) someone saved on a chased card
entity: app/schema.sql:443
tables: [chase_links]
---

# Chase links

A link saved in a chased card's ★ Chase box: a listing, a video, anywhere. Table `chase_links`.

## Why this shape

Links are stored as typed and only ever shown as links, never fetched. The Chase box's short note is an ordinary card note in [Notes](../collection/notes.md), so its author is kept.

## Shape

- `id`, `collection_id`, `card_id`, `url`, `label`, `added_by`, `added_at`.

Citations: `app/schema.sql:443`, `app/chase_box.py:41`

## Connected to

- **owns:** nothing.
- **owned-by:** a collection, per card.
- **joins:** [Chases](chases-wants.md) by card.
- **looks-like-but-is-not:** [Card extras](../collection/card-extras.md)' TCGplayer and PriceCharting links, which can feed prices.

## If you change this

- **Hits:** the Chase box (`chase_box.py`), the export, `catalog.remove_set`.
- **Does not hit:** [Prices](../prices/prices.md): a chase link never prices anything.

## Surfaces

| Surface | Role |
|---|---|
| `chase_box.py`, `catalog.py` | write |
| Chase box, export | read |

## See

- Source: `app/chase_box.py`
- Spec: [chases](../../../specs/chases.md)
