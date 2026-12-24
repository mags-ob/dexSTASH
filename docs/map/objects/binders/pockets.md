---
type: object
cluster: binders
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Which copy, chase or picture fills each pocket of an arranged binder
entity: app/db.py:795
tables: [binder_pockets]
---

# Pockets

One pocket of an arranged binder and what fills it: a copy, a saved chase, or part of a picture. Product words: pocket, chase pocket, picture pocket; table `binder_pockets`.

## Why this shape

Created by database step 30, so a binder only has rows once someone arranges it; gaps are simply missing pocket numbers, like a real binder. A chase pocket stores `card_id` and `variant` with no copy, and fills itself when that card is added (`fill_chases`). A picture covers a block: its top-left pocket stores `picture_id` with `cols` and `rows`.

## Shape

- Key (`binder_id`, `pocket`); `inventory_id` (a copy), or `card_id` + `variant` (a chase), or `picture_id` + `cols` + `rows`.
- Pocket numbers run across pages; page and side are worked out from the binder's `layout` and `first_side`.

Citations: `app/db.py:795`, `app/db.py:845` (picture columns), `app/binder_pockets.py:136` (`trim`), `app/binder_pockets.py:572` (`fill_chases`)

## Connected to

- **owns:** nothing.
- **owned-by:** [Binders](binders.md).
- **joins:** [Copies](../collection/copies.md) by `inventory_id`, [Picture pockets](picture-pockets.md) by `picture_id`, [Chases](../chases-and-pokemon/chases-wants.md).
- **looks-like-but-is-not:** [Binder copies](binder-copies.md), the counts.

## If you change this

- **Hits:** arranging, Lay out pockets, Place all and Undo (`binder_pockets.py`), the binder Map, picture pockets, `inventory.move`, the export. `binders.tidy` calls `trim` after any count change.
- **Does not hit:** [Sections](sections.md): moving a pocket doesn't move a section's range unless the section move does it.

## Surfaces

| Surface | Role |
|---|---|
| `binder_pockets.py`, `binders.py`, `inventory.py` | write |
| `binder_pictures.py`, export | read |

## See

- Source: `app/binder_pockets.py`
- Spec: [binders](../../../specs/binders.md)
