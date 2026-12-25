---
type: object
cluster: accounts-and-settings
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Cards someone opened that nobody keeps, priced for a day
entity: app/schema.sql:605
tables: [opened_cards]
---

# Opened cards

A card someone opened that nobody keeps, kept for a day so a CardTrader read can price it. Table `opened_cards`.

## Why this shape

Lets an unkept card show a CardTrader price without keeping prices for every card ever viewed. `checked_at` is set once its set's background read has run.

## Shape

- Key `card_id`; `opened_at`, `checked_at`.

Citations: `app/schema.sql:605`, `app/web.py:384`, `app/prices.py:143`

## Connected to

- **owns:** nothing.
- **owned-by:** none.
- **joins:** [Cards](../collection/cards.md).
- **looks-like-but-is-not:** [Recently viewed](recently-viewed.md), per login.

## If you change this

- **Hits:** which cards get priced (`prices.py`), the nightly sync, card pages.
- **Does not hit:** [Copies](../collection/copies.md).

## Surfaces

| Surface | Role |
|---|---|
| `web.py`, `sync.py`, `prices.py` | write |
| `web.py`, `prices.py` | read |

## See

- Source: `app/web.py`, `app/prices.py`
