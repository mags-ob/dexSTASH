---
type: object
cluster: collection
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Per-card links, a typed price and your own photo
entity: app/schema.sql:332
tables: [card_extras]
---

# Card extras

Things a person attached to a card: a TCGplayer or PriceCharting link, their own photo, and a picture found for it. Table `card_extras`.

## Why this shape

One row per card, shared by the household, kept apart from [Cards](cards.md) because `cards` can be downloaded again and these can't. `catalog.remove_set` keeps a set's card data while any card has extras, so a link or photo is never lost with a set.

## Shape

- Key `card_id`; `tcgplayer_url`, `pricecharting_url`, `other_url`, `manual_price` (USD), `photo` (under `/card-photos/`), `pc_image`, `updated_by`, `updated_at`.
- `manual_price` is leftover: `extras.save` no longer writes it; a typed price goes to [Typed prices](../prices/typed-prices.md).

Citations: `app/schema.sql:332`, `app/catalog.py:275`, `app/extras.py:116`

## Connected to

- **owns:** nothing.
- **owned-by:** none (one per card).
- **joins:** [Cards](cards.md).
- **looks-like-but-is-not:** [Typed prices](../prices/typed-prices.md), where a price typed by hand is kept per printing.

## If you change this

- **Hits:** the card page's links and photo (`extras.py`), whether `remove_set` may delete a set, shared binders (which show the photo), Chinese card matching (`chinese.py`).
- **Does not hit:** [Prices](../prices/prices.md): a link alone doesn't price anything.

## Surfaces

| Surface | Role |
|---|---|
| `extras.py` | writes and reads |
| card page, shared binder, Data sources | read |

## See

- Source: `app/extras.py`
