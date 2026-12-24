---
type: object
cluster: binders
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Named runs of pockets in a binder, like "Kanto starters"
entity: app/db.py:804
tables: [binder_sections]
---

# Sections

A named run of pages in a binder, which moves with its pages. Product word: section; table `binder_sections`.

## Why this shape

Stored as a first pocket and a length, so a section stays put when cards inside it move, and moving a section shifts its pockets as a block (`move_section`, `_make_room`).

## Shape

- `id`, `binder_id`, `position`, `name`, `first_pocket`, `pockets`.

Citations: `app/db.py:804`, `app/binder_pockets.py:466` (`add_section`), `app/binder_pockets.py:524` (`move_section`)

## Connected to

- **owns:** nothing.
- **owned-by:** [Binders](binders.md).
- **joins:** [Pockets](pockets.md) by range.
- **looks-like-but-is-not:** a spread, which is worked out from page sides and never stored.

## If you change this

- **Hits:** section editing and arrows, Lay out pockets with one section, the Map.
- **Does not hit:** [Binder copies](binder-copies.md).

## Surfaces

| Surface | Role |
|---|---|
| `binder_pockets.py`, `binders.py` (delete) | write |

## See

- Source: `app/binder_pockets.py`
- Spec: [binders](../../../specs/binders.md)
