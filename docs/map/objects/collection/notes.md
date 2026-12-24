---
type: object
cluster: collection
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Notes someone wrote on a card, for the whole household
entity: app/schema.sql:209
tables: [notes]
---

# Notes

A note on a card, shown to everyone in the collection with its author. Table `notes`.

## Why this shape

Notes are about the whole card, not one copy: a database step moved the old per-line `inventory.note` here and cleared `variant` and `condition`. The per-line copy note (`inventory.note`, 200 characters) still exists separately for things like "PSA 9".

## Shape

- `collection_id`, `card_id`, `author_id`, `text`, `created_at`; `variant` and `condition` are kept but cleared.

Citations: `app/schema.sql:209`, `app/db.py:998` (the move from `inventory.note`), `app/notes.py:15`

## Connected to

- **owns:** nothing.
- **owned-by:** a collection.
- **joins:** [Cards](cards.md).
- **looks-like-but-is-not:** the copy note `inventory.note` on [Copies](copies.md), set by `inventory.set_note`.

## If you change this

- **Hits:** the card page's notes (`notes.py`), `catalog.remove_set` (a set's notes go with it), and `inventory.move` (which still rewrites a note's variant and condition).
- **Does not hit:** [Copies](copies.md): their per-line note is a different field.

## Surfaces

| Surface | Role |
|---|---|
| `notes.py` | writes and reads |
| `catalog.remove_set`, `inventory.move` | write |

## See

- Source: `app/notes.py`
- Spec: [My Stash](../../../specs/my-stash.md)
