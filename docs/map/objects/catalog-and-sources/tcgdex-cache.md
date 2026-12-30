---
type: object
cluster: catalog-and-sources
universe: live
status: verified
verified: 2026-12-24 74afc43
description: TCGdex replies saved for 7 days, for browsing
entity: app/catalog.sql:19
tables: [tcgdex_cache]
---

# TCGdex cache

A saved TCGdex reply, by URL. Table `catalog.tcgdex_cache`.

## Why this shape

Kept for 7 days so previews, Find and set pages don't ask TCGdex again. Prices never come from here: the price update and Check for updates always ask TCGdex.

## Shape

- Key `url`; `body`, `fetched_at`.

Citations: `app/catalog.sql:19`, `app/tcgdex.py:146`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** none.
- **looks-like-but-is-not:** [Find catalog cards](find-catalog-cards.md), the full local catalog.

## If you change this

- **Hits:** browsing pages that read TCGdex (`tcgdex.py`).
- **Does not hit:** [Price quotes](../prices/price-quotes.md).

## Surfaces

| Surface | Role |
|---|---|
| `tcgdex.py` | writes and reads |

## See

- Source: `app/tcgdex.py`
