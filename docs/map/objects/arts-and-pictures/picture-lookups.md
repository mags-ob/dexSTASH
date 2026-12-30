---
type: object
cluster: arts-and-pictures
universe: live
status: verified
verified: 2026-12-24 74afc43
description: A picture looked up once for a card that has none
entity: app/schema.sql:558
tables: [picture_lookups]
---

# Picture lookups

A one-time search for a picture for a card that has none. Table `picture_lookups`.

## Why this shape

Asked once and remembered, so a missing picture isn't looked up on every page; a miss is tried again after 14 days. `looked_at` NULL means it's waiting in the queue.

## Shape

- Key `card_id`; `url`, `source`, `looked_at`, `found`, `asked_at`.

Citations: `app/schema.sql:558`, `app/card_pictures.py:220`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Cards](../collection/cards.md).
- **looks-like-but-is-not:** [Followed pictures](followed-pictures.md), saved copies.

## If you change this

- **Hits:** card pictures (`card_pictures.py`, `routes/pictures.py`). Lookups reach other sites, so they go through [Outside sites](../catalog-and-sources/outside-sites.md).
- **Does not hit:** [Cards](../collection/cards.md).

## Surfaces

| Surface | Role |
|---|---|
| `card_pictures.py`, database steps | write |
| `card_pictures.py`, `routes/pictures.py` | read |

## See

- Source: `app/card_pictures.py`
