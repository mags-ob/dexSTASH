---
type: object
cluster: catalog-and-sources
universe: live
status: verified
verified: 2026-12-24 74afc43
description: This install's state of each standing correction to downloaded card data
entity: app/db.py:773
tables: [data_fixes]
---

# Data fixes

One data fix and how it stands on this install: on or off, applied, and what the source had before. Product word: Data fixes; table `data_fixes`.

## Why this shape

Fixes are JSON files in `data-fixes/`, never code; the table only keeps each install's state. They're applied after the backup at start-up, after Check for updates and after the nightly update, because a download can bring a mistake back. `before` keeps what the source had, so turning a fix off puts it back. A hand edit always wins.

## Shape

- Key `id` (the file name); `source` (`release` or `github`), `body`, `first_seen` (a GitHub fix waits a day), `wanted`, `seen`, `status`, `before`, `applied_at`.

Citations: `app/db.py:773`, `app/data_fixes.py:1` (module docstring), `app/data_fixes.py:172`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** whatever a fix touches: [Sets](../collection/sets.md), [Cards](../collection/cards.md), [CardTrader tables](../prices/cardtrader-tables.md), TCGCSV set matches.
- **looks-like-but-is-not:** [Art fixes](../arts-and-pictures/art-fixes.md), a person's own fixes.

## If you change this

- **Hits:** the Data fixes page, start-up, Check for updates and the nightly update (`data_fixes.py`). A new fix type touches `data_fixes.TYPES`.
- **Does not hit:** [Copies](../collection/copies.md): a fix never changes what someone owns.

## Surfaces

| Surface | Role |
|---|---|
| `data_fixes.py` | writes and reads |

## See

- Source: `app/data_fixes.py`, `data-fixes/`
- Spec: [data sources](../../../specs/data-sources.md)
