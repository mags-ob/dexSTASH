# Data model: what dexSTASH stores, where, and how the database changes

## Purpose

Everything dexSTASH keeps lives in two SQLite files and a few folders in `data/`. This spec says which data
goes where, how the files are kept safe, and how a new version changes the database, so a change can be
planned against it.

## Behaviour

1. Two files hold the data. The **main file** (`data/dexstash.db`) holds what the household made: accounts,
   copies, binders, chases, purchases, notes, scans, prices worked out for kept cards, and settings. The
   **catalog** (`data/dexstash-catalog.db`) holds what can be downloaded again: card and set lists, TCGCSV and
   CardTrader data, price quotes from each source, TCGdex answers and the Pokémon colours.
2. Every connection attaches the catalog as `catalog`, so a query finds a catalog table by name.
3. Backups copy the main file only. Losing the catalog loses nothing that can't be downloaded again; Data
   sources › Rebuild downloaded data empties it on purpose (the Pokémon colours stay).
4. A set is copied from the catalog into the main file when one of its cards is opened or added. Each night,
   sets nobody keeps a card from leave the main file again, unless a card in them was pulled from a pack, has a
   note, was added by hand or from the mainland Chinese list, or a purchase names the set.
5. One install holds one collection. `users.collection_id` is the collection an account belongs to (the first
   account's own id). The `user_id` in `inventory`, `wants`, `purchases` and most collection tables is that
   collection id, not the person; who did something is kept in `added_by`, `created_by` or `by` columns.
6. Each copy of a card is one row in `inventory`: card, variant, condition, quantity, and when, where from and
   for how much it was got. Every change to a copy's quantity is also written to `inventory_log`.
7. A card's id is TCGdex's id, with the language in front for every language but English (`sv03-125`,
   `fr:sv03-125`, `ja:SV1a-001`). Sets work the same way. Mainland Chinese cards and cards added by hand get ids
   of their own and carry `cards.source` or `cards.hand_added_by`.
8. Each price source writes its quotes to `catalog.price_quotes`. `prices.resolve` works out the shown price
   for kept cards into `prices` (the average of a printing's sources, each condition in `by_condition`), and
   each night's numbers go to `price_snapshots` for the charts. Prices typed by hand are in `typed_prices`.
9. Files that aren't data rows stay outside the database: `data/secret_key`, `data/api_keys.json` (encrypted
   with the secret key, never in a backup), `data/backups/`, `data/logs/`, saved card pictures, binder
   pictures and scan photos (kept only until the card is added).

## Rules and limits

- **Database steps.** The database's `user_version` is its step number. Each change is a new `_step_N` in
  `app/db.py` that raises `LATEST`; an existing step is never changed. Steps run in order at start, each in
  its own transaction, after `schema.sql` and `catalog.sql` create any table that's missing.
- **No going back.** A database at a higher step than the code knows refuses to start (`NewerDatabase`), with
  a message to reinstall that version or restore a backup made before it. Every upgrade backs the main file up
  first, so a backup is the way back.
- **Backups.** Before an upgrade, by hand from Account, before a restore, and each night after the price
  update (the last 7 nightly copies are kept). They're made with SQLite's backup, so they're consistent while
  the app runs.
- **Two processes, one file.** The web app and the scanner container share the files. Connections commit each
  statement as it runs, use WAL, and wait up to 20 seconds for a writer. Statements that must land together go
  in `with db.transaction(conn):`. The web app commits each request's writes when it ends and undoes them if it
  fails.
- **Columns and tables nothing reads** are dropped in a step (`UNUSED_COLUMNS`, `DEAD_TABLES`), never left to
  drift.
- The catalog's tables are listed in `CATALOG_TABLES`; a table only moves between the files in a step.

## Interfaces

Main file tables, by area:

| Area | Tables |
|---|---|
| Accounts and settings | `users`, `user_prefs`, `user_theme`, `theme_settings`, `app_meta` |
| Cards and sets kept here | `sets`, `cards`, `card_extras`, `opened_cards`, `followed_pictures`, `picture_lookups` |
| Collection | `inventory`, `inventory_log`, `notes`, `card_tags`, `card_tag_hidden`, `card_views` |
| Prices | `prices`, `price_snapshots`, `price_runs`, `typed_prices`, `fx_rates`, `ct_sets` |
| Chases and Pokémon | `wants`, `chase_links`, `chase_photos`, `followed_pokemon`, `pokemon_cards`, `pokemon_tags`, `pokemon_tag_hidden`, `daily_pokemon` |
| Arts and artists | `arts`, `art_cards`, `art_fixes`, `artists` |
| Binders | `binders`, `binder_copies`, `binder_pockets`, `binder_sections`, `binder_pictures`, `binder_codes`, `binder_code_log` |
| Spending | `purchases`, `pulls` |
| Scanning and trades | `scan_batches`, `scans`, `scan_matches`, `picture_scores`, `picture_learned`, `trade_invites`, `trade_agreed` |
| Imports | `import_batches`, `import_rows`, `import_map` |
| dexGRID | `grid_days`, `grid_plays`, `grid_answers` |
| Jobs and data | `jobs`, `datasets`, `data_fixes` |

Catalog tables: `index_sets`, `index_cards` and `index_names` (the whole card catalog), `card_arts`,
`price_quotes`, `tcgcsv_groups`, `tcgcsv_sets`, `tcgcsv_cards`, `tcgcsv_products`, `tcgcsv_product_prices`,
`tcgcsv_group_reads`, `tcgcsv_prices`, `ct_expansions`, `ct_blueprints`, `pc_matches`, `tcgdex_cache`,
`pokemon_palette`.

- Code: `app/schema.sql`, `app/catalog.sql`, `app/db.py` (connections, steps, `init`, `rebuild_catalog`),
  `app/backup.py`, `app/catalog_load.py` (`drop_unkept_sets`), `app/catalog.py` (`local_id`).
- Settings: `DEXSTASH_DB` (the main file's path; the catalog sits beside it).
- Relies on: [architecture.md](architecture.md), [deploy.md](deploy.md) (backups and updating),
  [prices.md](prices.md), [data-sources.md](data-sources.md).

## Open questions

- None yet.
