---
type: object
cluster: chases-and-pokemon
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Every card of a followed Pokémon or artist, in every language
entity: app/schema.sql:391
tables: [pokemon_cards]
---

# Pokémon cards

Each card of a followed Pokémon or artist, with enough detail to show it. Table `pokemon_cards`.

## Why this shape

Kept apart from [Cards](../collection/cards.md), which hold whole sets, so a set page never shows a part-loaded set. A card not in `cards` keeps its TCGplayer prices here (`prices_json`); one in `cards` uses [Prices](../prices/prices.md). `how` keeps hand changes (`manual`, `removed`) through every refresh.

## Shape

- Key (`dex_id`, `card_id`); `lang`, `set_id`, `set_name`, `set_code`, `release_date`, `number`, `name`, `illustrator`, `rarity`, `image_url`.
- `variants` (JSON), `prices_json`, `how` (`auto`, `manual`, `removed`), `added_by`, `updated_at`.

Citations: `app/schema.sql:391`, `app/chase.py:248` (`save_cards`)

## Connected to

- **owns:** nothing.
- **owned-by:** [Followed Pokémon](followed-pokemon.md).
- **joins:** [Cards](../collection/cards.md) by id when the set is stored; [Art cards](../arts-and-pictures/art-cards.md).
- **looks-like-but-is-not:** [Cards](../collection/cards.md).

## If you change this

- **Hits:** Pokémon and artist pages, prices for followed cards (`prices.py`), pictures, art grouping, upgrades.
- **Does not hit:** [Cards](../collection/cards.md): nothing here creates a `cards` row.

## Surfaces

| Surface | Role |
|---|---|
| `chase.py`, `catalog.py`, `routes/pokemon.py`, database steps | write |
| Pokémon pages, prices, pictures, arts | read |

## See

- Source: `app/chase.py`
- Spec: [chases](../../../specs/chases.md)
