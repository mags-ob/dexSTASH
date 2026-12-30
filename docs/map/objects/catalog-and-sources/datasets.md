---
type: object
cluster: catalog-and-sources
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Downloaded data sets (mainland Chinese cards and their twins) and their terms
entity: app/schema.sql:312
tables: [datasets]
---

# Datasets

A downloaded data set shown on Data sources: today the mainland Chinese card lists and their English twins. Table `datasets`.

## Why this shape

Each keeps its source, terms and version (ETag or md5) so the app can check for updates and show where the data came from. The data itself is personal-use and is never committed.

## Shape

- Key `id` (`chs:CSV7C`, `twins:CSV7C`); `kind`, `name`, `source`, `terms`, `rows`, `bytes`, `version`, `loaded_at`, `checked_at`.

Citations: `app/schema.sql:312`, `app/chinese.py:294`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Cards](../collection/cards.md) with `source = chs`.
- **looks-like-but-is-not:** [Find catalog sets](find-catalog-sets.md).

## If you change this

- **Hits:** mainland Chinese cards (`chinese.py`), Data sources.
- **Does not hit:** [Cards](../collection/cards.md) directly.

## Surfaces

| Surface | Role |
|---|---|
| `chinese.py` | writes |
| `chinese.py`, Data sources | read |

## See

- Source: `app/chinese.py`
- Spec: [data sources](../../../specs/data-sources.md)
