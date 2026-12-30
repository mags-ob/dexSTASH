---
type: process
status: verified
verified: 2026-12-30 74afc43
description: A person adds a copy on a card page: the copy, its history line, a waiting chase pocket, then a price
consumes: [../objects/collection/cards.md, ../objects/binders/pockets.md]
produces: [../objects/collection/copies.md, ../objects/collection/copy-history.md, ../objects/collection/notes.md, ../objects/prices/prices.md]
---

# Add a copy to My Stash

Adding or removing copies of a printing from a card's page (+ and − on My Stash's card page).

## Input → Movement → Output

Input: a card id, printing, condition and a count from the card page. Movement: the copy row is set to the new count, the change is logged, and a chase pocket waiting for that printing takes the copy. Output: the copy, its history line, maybe a note or a price paid, and the card's price worked out again, with a short price run for its set when it has no price from today.

## Why this shape

Every count change goes through `inventory.set_quantity`, so the history and the chase celebration see it (the `kept_rev` triggers sit on `inventory` itself). The one exception: removing a whole set deletes its copies directly and writes no history line (`app/catalog.py:260`). The page never waits on a price site: `_store_price` works the price out from what's stored and queues a short run instead.

## Steps

1. The form posts to `/cards/{id}/adjust` (`app/routes/cards.py:315`).
2. `inventory.adjust` reads the current count and calls `set_quantity` (`app/inventory.py:74`).
3. `set_quantity` checks the printing and condition, cheers the first copy of a chase, inserts, updates or deletes the `inventory` row, and writes `inventory_log` (`app/inventory.py:89`).
4. A note or a price paid is saved when given (`app/routes/cards.py:328`, `:332`).
5. A chase pocket waiting for that printing takes the new copy: `binder_pockets.fill_chases` (`app/routes/cards.py:330`).
6. `_store_price` runs `prices.resolve` for the card, then queues a short run for its set if it isn't priced today (`app/web.py:327`).

## If you change this

- **Hits:** [Copies](../objects/collection/copies.md), [Copy history](../objects/collection/copy-history.md), [Pockets](../objects/binders/pockets.md) (chase pockets), [Prices](../objects/prices/prices.md) for that card, the short price run.
- **Does not hit:** [Binder copies](../objects/binders/binder-copies.md): a new copy starts Not in a binder unless a chase pocket takes it; [Purchases](../objects/collection/purchases.md) unless a price paid is given.

## Surfaces

| Surface | Role |
|---|---|
| Card page (`card.html`) | the form |
| `inventory.py` | the only writer of counts |
| prices short run | prices the set afterwards |

## See

- Objects: [Cards](../objects/collection/cards.md), [Pockets](../objects/binders/pockets.md), [Copies](../objects/collection/copies.md), [Copy history](../objects/collection/copy-history.md), [Notes](../objects/collection/notes.md), [Prices](../objects/prices/prices.md)
- Source: [app/routes/cards.py](../../../app/routes/cards.py)
- Spec: [my-stash.md](../../specs/my-stash.md)
