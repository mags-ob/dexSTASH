---
type: object
cluster: imports-trade-grid
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Remembered import matches, so the next import lines up
entity: app/schema.sql:260
tables: [import_map]
---

# Import map

A remembered match from a file row (or a whole file set) to a card or set. Table `import_map`.

## Why this shape

Saved when an import is applied so the next import of the same file needs no fixing. `card_id` NULL means "ignore this row"; a `set:<name>` key maps a whole set.

## Shape

- Key (`collection_id`, `source`, `key`); `card_id`, `set_id`, `lang`, `variant`, `updated_at`.

Citations: `app/schema.sql:260`, `app/importer.py:257`

## Connected to

- **owns:** nothing.
- **owned-by:** a collection.
- **joins:** [Cards](../collection/cards.md), [Sets](../collection/sets.md).
- **looks-like-but-is-not:** [Import rows](import-rows.md).

## If you change this

- **Hits:** matching the next import.
- **Does not hit:** [Import rows](import-rows.md).

## Surfaces

| Surface | Role |
|---|---|
| `importer.py` | writes and reads |

## See

- Source: `app/importer.py`
