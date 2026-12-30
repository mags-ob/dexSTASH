---
type: object
cluster: imports-trade-grid
universe: live
status: verified
verified: 2026-12-24 74afc43
description: One imported Collectr CSV file and where it stands
entity: app/schema.sql:223
tables: [import_batches]
---

# Import batches

One uploaded CSV file (a Collectr export) on its way into the collection. Table `import_batches`.

## Why this shape

Rows are matched in the background, reviewed, then applied, so `status` tracks each stage. The file is kept so it can be imported again.

## Shape

- `id`, `collection_id`, `created_by`, `filename`, `source` (`collectr`), `lang`, `file_text`, `status`, `message`, `purchase_id`, `created_at`, `applied_at`.

Citations: `app/schema.sql:223`, `app/importer.py:1` (module docstring), `app/importer.py:35`

## Connected to

- **owns:** [Import rows](import-rows.md).
- **owned-by:** a collection.
- **joins:** [Purchases](../collection/purchases.md) (one made from the file's prices).
- **looks-like-but-is-not:** [Scan batches](../scanning/scan-batches.md).

## If you change this

- **Hits:** the Import pages (`importer.py`, `routes/imports.py`).
- **Does not hit:** [Copies](../collection/copies.md) until applied.

## Surfaces

| Surface | Role |
|---|---|
| `importer.py` | writes and reads |

## See

- Source: `app/importer.py`
- Spec: [My Stash](../../../specs/my-stash.md)
