---
type: object
cluster: binders
universe: live
status: verified
verified: 2026-12-30 74afc43
description: A binder: its name, page layout, order, cover, sharing and arrange state
entity: app/schema.sql:484
tables: [binders]
---

# Binders

A binder the household keeps cards in, with its layout and settings. Product word: binder; table `binders`.

## Why this shape

A binder belongs to a collection, not a person, and holds no cards itself: which copies are in it is [Binder copies](binder-copies.md), and where they sit is [Pockets](pockets.md). Deleting a binder sends its cards back to Not in a binder and never deletes a card. Arrange state (`arrange_at`, `undo_pockets`) is kept on the row so a guided arrange or an Undo survives a reload.

## Shape

- `id`, `collection_id`, `name`, `created_by`, `created_at`.
- `layout` (pockets a page: 4, 9 or 12), `sort` (the pages' order), `position` (the Binders list order).
- `first_side` (`right` by default: page 1 faces the inside cover), `spread_sections`, `arrange_at`, `undo_pockets`.
- `cover_picture` → [Picture pockets](picture-pockets.md), `colour`.
- `share_token`, `share_on`, `shared_at` for the shared link.

Citations: `app/schema.sql:484`, `app/db.py:444`, `app/db.py:819` (step 30), `app/db.py:845` (step 31), `app/db.py:970` (share columns), `app/binders.py:100` (`delete`), `app/shared.py:38`

## Connected to

- **owns:** [Binder copies](binder-copies.md), [Pockets](pockets.md), [Sections](sections.md), [Shared binder codes](shared-binder-codes.md).
- **owned-by:** a collection.
- **joins:** [Picture pockets](picture-pockets.md) via `cover_picture`.
- **looks-like-but-is-not:** a Chase pocket, which is a [Pockets](pockets.md) row with a card but no copy.

## If you change this

- **Hits:** the Binders list and pages (`binders.py`, `binder_pages.py`, `routes/binders.py`), arranging (`binder_pockets.py`), covers (`binder_pictures.py`), sharing (`shared.py`, `routes/shared.py`), scanning into a binder (`binder_scan.py`), the export. New columns need a database step. A new page setting must also go into `binder_pages.settings` and `binder_pages.save` and every caller of `save` (`app/routes/binders.py:271`, `app/routes/binders.py:480`, the My order switch), or it falls back to its default; Not in a binder keeps its layout as JSON in `app_meta` (`app/binder_pages.py:52`), which `save` rewrites whole.
- **Does not hit:** [Copies](../collection/copies.md): deleting or reordering binders never changes what's owned.

## Surfaces

| Surface | Role |
|---|---|
| `binders.py`, `binder_pages.py`, `binder_pockets.py`, `binder_pictures.py`, `shared.py` | write |
| binder pages, shared binder, scans, export, welcome | read |

## See

- Source: `app/binders.py`
- Spec: [binders](../../../specs/binders.md), [sharing](../../../specs/sharing.md)
