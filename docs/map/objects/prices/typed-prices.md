---
type: object
cluster: prices
universe: live
status: verified
verified: 2026-12-24 74afc43
description: A price a person typed for a printing, in the currency they typed it in
entity: app/schema.sql:123
tables: [typed_prices]
---

# Typed prices

A price typed in by hand for one printing: your own price, or a PriceCharting price read from your link. Table `typed_prices`.

## Why this shape

Kept apart from [Price quotes](price-quotes.md) because it's your data (backed up), not downloadable. `resolve` reads typed prices first, so one you type wins over the same source's downloaded quote.

## Shape

- Key (`card_id`, `variant`, `kind`); `kind` is `manual` or `pricecharting`; `price`, `currency`, `typed_at`, `typed_by`.
- `was_read` marks a PriceCharting price read from a link before 0.15.1 (leftover).

Citations: `app/schema.sql:123`, `app/extras.py:127` (`set_typed`), `app/prices.py:418`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Cards](../collection/cards.md); read by [Prices](prices.md).
- **looks-like-but-is-not:** `card_extras.manual_price` on [Card extras](../collection/card-extras.md), which is no longer written.

## If you change this

- **Hits:** `prices.resolve`, the card page's price box (`extras.py`), Home, scans, Data sources.
- **Does not hit:** [Price quotes](price-quotes.md).

## Surfaces

| Surface | Role |
|---|---|
| `extras.py` | writes |
| `prices.resolve`, Home, scans, Data sources | read |

## See

- Source: `app/extras.py`
- Spec: [prices](../../../specs/prices.md)
