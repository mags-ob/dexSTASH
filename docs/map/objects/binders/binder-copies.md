---
type: object
cluster: binders
universe: live
status: verified
verified: 2026-12-24 74afc43
description: How many copies of each stash line sit in each binder
entity: app/schema.sql:493
tables: [binder_copies]
---

# Binder copies

How many copies of one stash line are in one binder; the rest of the line is Not in a binder. Table `binder_copies`.

## Why this shape

A count per line and binder, not a row per copy, matching how [Copies](../collection/copies.md) stores quantities. Not in a binder is never stored: it's the line's quantity minus what binders hold. `binders.tidy` drops rows for lines that are gone and trims binders that hold more than the line has, so a removed copy comes out of a binder by itself.

## Shape

- Key (`inventory_id`, `binder_id`); `qty`.

Citations: `app/schema.sql:493`, `app/binders.py:23` (`tidy`), `app/binders.py:128` (`move`), `app/inventory.py:153` (carried by `move`)

## Connected to

- **owns:** nothing.
- **owned-by:** [Binders](binders.md) and [Copies](../collection/copies.md).
- **joins:** [Pockets](pockets.md): a line can't fill more pockets than its copies here (`binder_pockets.trim`).
- **looks-like-but-is-not:** [Pockets](pockets.md), which say where on a page, not how many.

## If you change this

- **Hits:** which binder a copy is in everywhere (`binders.placement`), pockets (`trim` and Not placed yet), shared binders, `inventory.move` (which carries the rows to a new printing or condition).
- **Does not hit:** [Copies](../collection/copies.md): moving copies between binders never changes a quantity.

## Surfaces

| Surface | Role |
|---|---|
| `binders.py`, `inventory.py` | write |
| `binder_pockets.py`, shared binder | read |

## See

- Source: `app/binders.py`
- Spec: [binders](../../../specs/binders.md)
