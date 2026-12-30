# If you change X, open these cards

A catalog, not a copy: each row names the cards to open before a change. The cards hold the **Hits** and
**Does not hit**; if this page and a card disagree, the card is fixed and this page follows. Paths are from
`docs/map/`.

## Inside the code

| If you are changing | Open first | Then check |
|---|---|---|
| A table in your own data (`app/schema.sql`) | [database steps](../objects/jobs-and-startup/database-steps.md), the table's card | [start and upgrade](../processes/start-and-upgrade.md), [startup](../objects/jobs-and-startup/startup.md) |
| A table in the catalog database (`app/catalog.sql`) | [database steps](../objects/jobs-and-startup/database-steps.md), [datasets](../objects/catalog-and-sources/datasets.md) | the table's card; backups skip the catalog |
| How a price is worked out | [prices](../objects/prices/prices.md), [price quotes](../objects/prices/price-quotes.md) | [typed prices](../objects/prices/typed-prices.md), [exchange rates](../objects/prices/exchange-rates.md), [price snapshots](../objects/prices/price-snapshots.md), [price update](../processes/price-update.md) |
| A price source (add, drop, change) | [price quotes](../objects/prices/price-quotes.md), [outside sites](../objects/catalog-and-sources/outside-sites.md) | [price runs](../objects/prices/price-runs.md), [price update](../processes/price-update.md), the source's own tables ([TCGCSV](../objects/prices/tcgcsv-tables.md), [CardTrader](../objects/prices/cardtrader-tables.md), [PriceCharting](../objects/prices/pricecharting-matches.md)) |
| How many copies someone has | [copies](../objects/collection/copies.md), [add a copy](../processes/add-a-copy.md) | [copy history](../objects/collection/copy-history.md), [binder copies](../objects/binders/binder-copies.md), [chases](../objects/chases-and-pokemon/chases-wants.md), [import a file](../processes/import-a-file.md), [scan a batch](../processes/scan-a-batch.md) |
| Removing a set or a card | [sets](../objects/collection/sets.md), [cards](../objects/collection/cards.md) | [copies](../objects/collection/copies.md) (removal skips `set_quantity`), [prices](../objects/prices/prices.md), [notes](../objects/collection/notes.md), [pulls](../objects/collection/pulls.md) |
| Scanning | [scans](../objects/scanning/scans.md), [scan batches](../objects/scanning/scan-batches.md), [scan a batch](../processes/scan-a-batch.md) | [scanner](../objects/scanning/scanner.md), [scan matches](../objects/scanning/scan-matches.md), [learned pictures](../objects/arts-and-pictures/learned-pictures.md), [picture scores](../objects/arts-and-pictures/picture-scores.md) |
| A binder's pages, order or settings | [binders](../objects/binders/binders.md), [pockets](../objects/binders/pockets.md) | [sections](../objects/binders/sections.md), [picture pockets](../objects/binders/picture-pockets.md), [binder copies](../objects/binders/binder-copies.md), [share a binder](../processes/share-a-binder.md) |
| What a visitor to a shared binder sees | [share a binder](../processes/share-a-binder.md), [shared binder codes](../objects/binders/shared-binder-codes.md) | [binders](../objects/binders/binders.md), [prices](../objects/prices/prices.md) (only public sources show) |
| Logins and what each login keeps | [logins](../objects/accounts-and-settings/logins.md) | [login preferences](../objects/accounts-and-settings/login-preferences.md), [login theme](../objects/accounts-and-settings/login-theme.md), [recently viewed](../objects/accounts-and-settings/recently-viewed.md), [opened cards](../objects/accounts-and-settings/opened-cards.md) |
| Chases, followed Pokémon, the daily Pokémon | [chases](../objects/chases-and-pokemon/chases-wants.md), [followed Pokémon](../objects/chases-and-pokemon/followed-pokemon.md) | [chase links](../objects/chases-and-pokemon/chase-links.md), [chase photos](../objects/chases-and-pokemon/chase-photos.md), [daily Pokémon](../objects/chases-and-pokemon/daily-pokemon.md), [theme settings](../objects/accounts-and-settings/theme-settings.md) |
| Which cards share art | [arts](../objects/arts-and-pictures/arts.md), [art cards](../objects/arts-and-pictures/art-cards.md) | [card arts](../objects/arts-and-pictures/card-arts.md), [art fixes](../objects/arts-and-pictures/art-fixes.md), [artists](../objects/arts-and-pictures/artists.md) |
| Find's catalog or card data from TCGdex | [Find catalog sets](../objects/catalog-and-sources/find-catalog-sets.md), [Find catalog cards](../objects/catalog-and-sources/find-catalog-cards.md) | [TCGdex cache](../objects/catalog-and-sources/tcgdex-cache.md), [data fixes](../objects/catalog-and-sources/data-fixes.md), [cards](../objects/collection/cards.md) |
| Any call to an outside site | [outside sites](../objects/catalog-and-sources/outside-sites.md) | `sites.client()` is the only route: switched-off sites are refused, background work takes turns per site, pages never wait (`app/sites.py:1`) |
| Night-time or background work | [jobs](../objects/jobs-and-startup/jobs.md), [nightly run](../processes/nightly-run.md) | [price runs](../objects/prices/price-runs.md), [upgrade tasks](../objects/jobs-and-startup/upgrade-tasks.md) |
| Importing a file, trades | [import a file](../processes/import-a-file.md), [import batches](../objects/imports-trade-grid/import-batches.md) | [import rows](../objects/imports-trade-grid/import-rows.md), [import map](../objects/imports-trade-grid/import-map.md), [trade agreements](../objects/imports-trade-grid/trade-agreements.md), [trade invites](../objects/imports-trade-grid/trade-invites.md) |
| dexGRID | [dexGRID days](../objects/imports-trade-grid/dexgrid-days.md) | [dexGRID plays](../objects/imports-trade-grid/dexgrid-plays.md), [dexGRID answers](../objects/imports-trade-grid/dexgrid-answers.md) |

## Outside the code: what points in

Nothing in the tree names these, so a change can break them silently.

| Points in | At | Breaks if you |
|---|---|---|
| Every installed copy of the app | `docs/data-sources.md` and `docs/how-prices-work.md` on `main` (links set in `app/web.py:755`) | move or rename either file |
| Installs that update themselves from the published image | the database, through [database steps](../objects/jobs-and-startup/database-steps.md) | add a step: it runs unattended on the next update, and an older image can't open the newer database |
| The separate scanner container | the same SQLite database as the app ([scanner](../objects/scanning/scanner.md)) | change what a scan row holds without both sides updating together |
| The test copy built from a pull request with the `test` label | the PR's code and a copy of live data, refreshed only when the PR changes | renumber a database step on a PR already under test (reset its data first) |
| CI (`.github/workflows/`) | `app/__init__.py` (version, `image.yml:42`); the paths no test reads (`tests.yml:42`) | move the version line (a path not on that list only makes CI run every test) |
| Issue bodies and plans | wireframe folders under `docs/specs/wireframes/` and `docs/plans/` | move a wireframe folder |
