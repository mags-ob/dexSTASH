---
type: object
cluster: collection
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Cards pulled from a purchase, each with its share of the cost
entity: app/schema.sql:180
tables: [pulls]
---

# Pulls

A card that came out of a [purchase](purchases.md), with its quantity. Table `pulls`.

## Why this shape

It records where copies came from and splits the purchase's cost, separately from [Copies](copies.md), so adding or moving copies doesn't rewrite what was spent. `inventory.move` carries pulls to the new printing or condition and merges them.

## Shape

- UNIQUE (`purchase_id`, `card_id`, `variant`, `condition`); `quantity > 0`; `cost_each` (optional).

Citations: `app/schema.sql:180`, `app/inventory.py:177` (moves with a line)

## Connected to

- **owns:** nothing.
- **owned-by:** [Purchases](purchases.md).
- **joins:** [Cards](cards.md).
- **looks-like-but-is-not:** [Copies](copies.md); a pull is history of where a copy came from.

## If you change this

- **Hits:** Spending's cost per card, `inventory.move`, imports, `catalog.remove_set`.
- **Does not hit:** [Copies](copies.md).

## Surfaces

| Surface | Role |
|---|---|
| `spending.py`, `inventory.py`, `importer.py` | write |
| Spending, Data sources | read |

## See

- Source: `app/spending.py`
