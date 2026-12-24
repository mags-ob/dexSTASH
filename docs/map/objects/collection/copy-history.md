---
type: object
cluster: collection
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Every change to a copy's quantity: by whom, how and when
entity: app/schema.sql:193
tables: [inventory_log]
---

# Copy history

One row per change to a line's quantity, with who made it and how (manual, pull, import, scan). Product word: the card page's history; table `inventory_log`.

## Why this shape

Kept apart from [Copies](copies.md) so a line can be deleted at 0 and its history stays. `user_id` here is the person, while `collection_id` is the household, which is how "who added what" survives a shared collection.

## Shape

- `collection_id`, `card_id`, `variant`, `condition`, `delta` (+ or −), `user_id` (the person), `source`, `origin`, `note`, `at` (UTC).

Citations: `app/schema.sql:193`, `app/inventory.py:128`

## Connected to

- **owns:** nothing.
- **owned-by:** written only alongside [Copies](copies.md) changes.
- **joins:** [Logins](../accounts-and-settings/logins.md) by `user_id`.
- **looks-like-but-is-not:** [Copies](copies.md); summing `delta` is not guaranteed to equal today's quantity (the first rows were back-filled by a database step).

## If you change this

- **Hits:** the card page history and "how you got it" counts (`inventory.history`, `inventory.methods`), Home's recent activity, Spending, the export.
- **Does not hit:** [Copies](copies.md): writing history never changes a quantity.

## Surfaces

| Surface | Role |
|---|---|
| `inventory.set_quantity` | writes |
| card page, Home, Spending, export | read |

## See

- Source: `app/inventory.py`
- Spec: [My Stash](../../../specs/my-stash.md)
