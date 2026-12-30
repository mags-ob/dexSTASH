---
type: object
cluster: imports-trade-grid
universe: live
status: verified
verified: 2026-12-24 74afc43
description: One row of an imported file and its match
entity: app/schema.sql:238
tables: [import_rows]
---

# Import rows

One row of an imported file and the card it matched. Table `import_rows`.

## Why this shape

The raw row is kept for showing and fixing; `matched_by` says whether a saved match, the app or a person did it.

## Shape

- `id`, `batch_id`, `line`, `key`, `set_name`, `raw_json`, `card_id`, `variant`, `condition`, `quantity`, `cost`, `note`, `status`, `matched_by`, `reason`.

Citations: `app/schema.sql:238`, `app/importer.py:40`

## Connected to

- **owns:** nothing.
- **owned-by:** [Import batches](import-batches.md).
- **joins:** [Cards](../collection/cards.md).
- **looks-like-but-is-not:** [Import map](import-map.md), the remembered matches.

## If you change this

- **Hits:** import review and apply.
- **Does not hit:** [Import map](import-map.md).

## Surfaces

| Surface | Role |
|---|---|
| `importer.py` | writes and reads |

## See

- Source: `app/importer.py`
