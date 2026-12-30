---
type: object
cluster: arts-and-pictures
universe: live
status: verified
verified: 2026-12-24 74afc43
description: Which cards belong to which art, and how sure the match is
entity: app/schema.sql:420
tables: [art_cards]
---

# Art cards

The cards in each [art](arts.md), with how each got there. Table `art_cards`.

## Why this shape

`how` says whether a card is the cover, matched automatically, or added by hand, and `score` keeps the picture likeness so a doubtful match can be shown or checked.

## Shape

- Key (`art_id`, `card_id`); `how` (`auto`, `cover`, `manual`), `score` (0 to 1). Rows go when their art is deleted.

Citations: `app/schema.sql:420`, `app/chase.py:155`

## Connected to

- **owns:** nothing.
- **owned-by:** [Arts](arts.md).
- **joins:** [Pokémon cards](../chases-and-pokemon/pokemon-cards.md).
- **looks-like-but-is-not:** [Art fixes](art-fixes.md), the hand fixes that outlive regrouping.

## If you change this

- **Hits:** Pokémon pages, `arts.py`.
- **Does not hit:** [Art fixes](art-fixes.md).

## Surfaces

| Surface | Role |
|---|---|
| `chase.py` | writes |
| `arts.py`, `chase_pages.py` | read |

## See

- Source: `app/chase.py`
