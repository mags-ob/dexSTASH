---
type: process
status: verified
verified: 2026-12-30 74afc43
description: The full price run (Update prices, nightly) and the short run after an add, through prices.resolve
consumes: [../objects/collection/copies.md, ../objects/chases-and-pokemon/chases-wants.md, ../objects/catalog-and-sources/outside-sites.md, ../objects/prices/exchange-rates.md]
produces: [../objects/prices/price-quotes.md, ../objects/prices/prices.md, ../objects/prices/price-snapshots.md, ../objects/prices/price-runs.md]
---

# Price update

Updating prices: the full run (Update prices, and every night) and the short run for the sets of cards just added.

## Input → Movement → Output

Input: every kept card (owned, chased, followed, opened, or matched on a scan). Movement: each source's prices are downloaded into quotes, then each card's price is worked out again by `prices.resolve`. Output: `prices` rows (the average of sources), history snapshots, a `price_runs` summary, and unkept cards' prices pruned.

## Why this shape

Downloads and working out are kept apart: sources only write `price_quotes`, and `prices.resolve` is the only thing that works out `prices` (other writers only re-save the local currency or delete rows; see [Prices](../objects/prices/prices.md)). A new source therefore only has to bring quotes. Both runs are jobs with one runner, so they never overlap; adds queue their sets so ten quick adds make one short run.

## Steps

1. Update prices or the nightly scheduler starts the `prices` job (`app/sync.py:307`, `app/sync.py:501`).
2. `refresh_all`: the day's exchange rates first, then each source in `prices.SOURCES` (TCGCSV, TCGdex, CardTrader, PriceCharting) (`app/sync.py:79`).
3. Followed Pokémon's cards and Find's catalog are refreshed in the same run (`app/sync.py:102`, `:105`).
4. `prices.apply_all`, `localize_all`, then `prune` drops prices of cards nobody keeps (`app/sync.py:108`).
5. The run is recorded in `price_runs` (`app/sync.py:136`).
6. A short run: `start_sets` queues sets (`app/sync.py:320`); `refresh_sets` reads TCGCSV, CardTrader and PriceCharting for them, then resolves each kept card (`app/sync.py:179`).
7. `prices.resolve` merges typed prices and quotes per printing, averages them (leaving out a source far from the rest), converts currency, deletes and rewrites the card's `prices` rows and its history (`app/prices.py:394`).

## If you change this

- **Hits:** [Price quotes](../objects/prices/price-quotes.md), [Prices](../objects/prices/prices.md), [Price snapshots](../objects/prices/price-snapshots.md), [Price runs](../objects/prices/price-runs.md), every page that shows a value. What counts as kept is `prices.KEPT_SQL`.
- **Does not hit:** [Typed prices](../objects/prices/typed-prices.md): a run never changes what a person typed; [Card extras](../objects/collection/card-extras.md) links are never read.

## Surfaces

| Surface | Role |
|---|---|
| Data sources › Update prices | starts the full run |
| Nightly scheduler | starts it at the set time |
| Card page, scan add, import | queue short runs |

## See

- Objects: [Copies](../objects/collection/copies.md), [Chases wants](../objects/chases-and-pokemon/chases-wants.md), [Outside sites](../objects/catalog-and-sources/outside-sites.md), [Exchange rates](../objects/prices/exchange-rates.md), [Price quotes](../objects/prices/price-quotes.md), [Prices](../objects/prices/prices.md), [Price snapshots](../objects/prices/price-snapshots.md), [Price runs](../objects/prices/price-runs.md)
- Source: [app/sync.py](../../../app/sync.py)
- Spec: [prices.md](../../specs/prices.md)
