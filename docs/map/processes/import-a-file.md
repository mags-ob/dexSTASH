---
type: process
status: verified
verified: 2026-12-30 74afc43
description: A Collectr CSV is read, matched in the background, reviewed, then applied to My Stash
consumes: [../objects/imports-trade-grid/import-map.md, ../objects/collection/cards.md, ../objects/collection/sets.md]
produces: [../objects/imports-trade-grid/import-batches.md, ../objects/imports-trade-grid/import-rows.md, ../objects/collection/copies.md, ../objects/collection/copy-history.md, ../objects/collection/purchases.md, ../objects/collection/pulls.md]
---

# Import a file

Importing a whole collection from a Collectr CSV export.

## Input → Movement → Output

Input: the CSV file. Movement: rows are stored, matched to cards on a background thread (remembered matches first), the person fixes what didn't match, then apply sets each count to the file's. Output: copies and history with source `import`, one purchase for the file's prices, notes, and every match remembered in `import_map`.

## Why this shape

Apply sets quantities to the file's rather than adding, so importing the same file twice changes nothing. Matches are remembered, so next month's export of the same collection lines up without fixing.

## Steps

1. `create_batch` checks the size, parses the file and stores the rows (`app/importer.py:27`).
2. The matcher thread runs `match_batch`, which may load sets from TCGdex (`app/importer.py:95`, `:127`).
3. Review: rows that didn't match are fixed by hand, a whole set mapped, or ignored (`app/importer.py:265`, `:294`).
4. `apply` sets each count through `inventory.set_quantity` with source `import`, adds notes, makes one purchase with its pulls, remembers matches and marks the batch applied (`app/importer.py:382`).
5. Waiting chase pockets take new copies, and a short price run is queued for the sets (`app/importer.py:439`, `app/routes/imports.py:158`).

## If you change this

- **Hits:** [Import batches](../objects/imports-trade-grid/import-batches.md), [Import rows](../objects/imports-trade-grid/import-rows.md), [Import map](../objects/imports-trade-grid/import-map.md), [Copies](../objects/collection/copies.md), [Purchases](../objects/collection/purchases.md), [Pulls](../objects/collection/pulls.md).
- **Does not hit:** [Scan batches](../objects/scanning/scan-batches.md); [Binder copies](../objects/binders/binder-copies.md): imported copies start Not in a binder.

## Surfaces

| Surface | Role |
|---|---|
| Import pages | upload, review, apply |
| `collectr.py` | reads the file |

## See

- Objects: [Import map](../objects/imports-trade-grid/import-map.md), [Cards](../objects/collection/cards.md), [Sets](../objects/collection/sets.md), [Import batches](../objects/imports-trade-grid/import-batches.md), [Import rows](../objects/imports-trade-grid/import-rows.md), [Copies](../objects/collection/copies.md), [Copy history](../objects/collection/copy-history.md), [Purchases](../objects/collection/purchases.md), [Pulls](../objects/collection/pulls.md)
- Source: [app/importer.py](../../../app/importer.py)
- Spec: [my-stash.md](../../specs/my-stash.md)
