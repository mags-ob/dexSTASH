---
type: object
cluster: collection
universe: live
status: verified
verified: 2026-12-24 74afc43
description: My Stash: one line per card, printing and condition, with a quantity
entity: app/schema.sql:59
tables: [inventory]
---

# Copies

A line in My Stash: one card in one printing and one condition, with how many are owned. Product words: My Stash, a copy; table `inventory`.

## Why this shape

One row per card + printing + condition (the UNIQUE key), with a quantity, rather than one row per physical card, so a binder of duplicates stays small and a change of condition moves a whole line. `user_id` is the collection, not the person: a household shares one collection (`users.collection_id`), and who did what goes to [Copy history](copy-history.md).

## Shape

- Key `id`; UNIQUE (`user_id`, `card_id`, `variant`, `condition`); `quantity > 0` (the row is deleted at 0).
- `acquired_price` and `acquired_currency` (paid per copy), `acquired_date`, `origin` (pack, single, trade, gift, other), `note`.
- `storage_location` is only carried along by `move`; nothing shows or sets it.
- Triggers count up `kept_rev` in `app_meta` on each change, which wakes the picture saver.

Citations: `app/schema.sql:59`, `app/schema.sql:630` (triggers), `app/inventory.py:89` (`set_quantity`), `app/inventory.py:135` (`move`)

## Connected to

- **owns:** [Binder copies](../binders/binder-copies.md) and [Pockets](../binders/pockets.md) point at `inventory.id`.
- **owned-by:** a collection (`users.collection_id`).
- **joins:** [Cards](cards.md), [Copy history](copy-history.md), [Notes](notes.md), [Pulls](pulls.md), [Chases](../chases-and-pokemon/chases-wants.md) (the first copy of a chase is celebrated).
- **looks-like-but-is-not:** [Pulls](pulls.md), which say a copy came from a purchase; removing a copy doesn't remove its pull.

## If you change this

- **Hits:** `inventory.set_quantity` and `move` (always the way to change a line: they log history, carry binders and pockets, and move notes and pulls), value and totals (`value.py`, `home.py`), which printings get priced (`prices.resolve` reads owned variants), binders (`binders.tidy` trims binder copies to the line's quantity), exports and the picture saver.
- **Does not hit:** [Cards](cards.md): deleting a copy never deletes the card; `catalog.remove_set` decides that.

## Surfaces

| Surface | Role |
|---|---|
| `inventory.py` | writes (every add, remove and move) |
| `catalog.py` (`remove_set`), `spending.py`, database steps | write |
| My Stash, card page, Home, value, binders, scans, imports, exports | read |

## See

- Source: `app/inventory.py`
- Spec: [My Stash](../../../specs/my-stash.md)
