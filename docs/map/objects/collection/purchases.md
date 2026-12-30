---
type: object
cluster: collection
universe: live
status: verified
verified: 2026-12-24 74afc43
description: What was paid for packs, boxes and other buys (Spending)
entity: app/schema.sql:165
tables: [purchases]
---

# Purchases

A purchase such as three packs or a box, with its total cost. Product word: Spending; table `purchases`.

## Why this shape

The cost sits on the purchase and is shared across the cards pulled from it ([Pulls](pulls.md)), so a pack's price spreads over what came out. A single bought card instead keeps its price on the copy line (`inventory.acquired_price`). `kind = before` is the "spent before we started tracking" lump sum.

## Shape

- `user_id` (the collection), `label`, `set_id`, `packs`, `cost` (total, in its currency), `purchased_on`, `kind`, `created_by`, `created_at`.

Citations: `app/schema.sql:165`, `app/spending.py:1` (module docstring), `app/spending.py:31`

## Connected to

- **owns:** [Pulls](pulls.md) (`pulls.purchase_id`).
- **owned-by:** a collection.
- **joins:** [Sets](sets.md) (`set_id`, set to NULL when the set is removed).
- **looks-like-but-is-not:** a copy's paid price on [Copies](copies.md).

## If you change this

- **Hits:** Spending totals and pages (`spending.py`), imports (`importer.py`), `catalog.remove_set`.
- **Does not hit:** [Copies](copies.md): removing a purchase doesn't remove the cards.

## Surfaces

| Surface | Role |
|---|---|
| `spending.py` | writes and reads |
| `catalog.remove_set` | writes |
| imports, Data sources | read |

## See

- Source: `app/spending.py`
- Spec: [My Stash](../../../specs/my-stash.md)
