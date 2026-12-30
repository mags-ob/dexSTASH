---
type: object
cluster: chases-and-pokemon
universe: live
status: verified
verified: 2026-12-24 74afc43
description: The Chases list: cards the household is looking for (table wants)
entity: app/schema.sql:154
tables: [wants]
---

# Chases

A card the household is chasing. Product word: Chases (once called wants); table `wants`.

## Why this shape

A chase is for the whole card, any printing: a database step merged per-printing rows and set every `variant` to `any`. The table kept its old name, so code says `wants` where the app says Chases. Chasing a card also makes `prices.resolve` keep a price for it, and the first copy added sets off the chase celebration.

## Shape

- `id`, `user_id` (the collection), `card_id`, `variant` (always `any` now), `added_by`, `created_at`; UNIQUE (`user_id`, `card_id`, `variant`).
- The old `max_price` column is listed as unused in `db.py`.

Citations: `app/schema.sql:154`, `app/db.py:1005` (merged to whole cards), `app/db.py:907` (unused columns), `app/wants.py:10`, `app/inventory.py:108` (celebration)

## Connected to

- **owns:** [Chase links](chase-links.md) and [Chase photos](chase-photos.md) by card.
- **owned-by:** a collection.
- **joins:** [Cards](../collection/cards.md), [Copies](../collection/copies.md), [Pockets](../binders/pockets.md) (a chase pocket fills when the card arrives).
- **looks-like-but-is-not:** [Followed Pokémon](followed-pokemon.md), which chase every card of a Pokémon or artist.

## If you change this

- **Hits:** the Chases pages (`chase_pages.py`, `wants.py`), the celebration (`celebrate.py`, `inventory.set_quantity`), which cards get prices and pictures (`prices.py`, `card_pictures.py`), value, search, exports, `catalog.remove_set`.
- **Does not hit:** [Chase links](chase-links.md): removing a chase doesn't delete its links by itself.

## Surfaces

| Surface | Role |
|---|---|
| `wants.py`, `catalog.py`, database steps | write |
| Chases, card page, prices, pictures, value, search, export | read |

## See

- Source: `app/wants.py`
- Spec: [chases](../../../specs/chases.md)
