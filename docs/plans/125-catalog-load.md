# #125 amendment: the whole card catalog (12 Dec 2026)

Her ask (12 Dec, after the PR #149 architecture review): a full load of cards and sets, then only prices and
updates; backups shouldn't hold re-downloadable data. Go given 12 Dec on the plan and wireframe, built in PR #149.

## Decisions

- Languages: English plus the languages you use (sets stored here, languages searched). Mainland Chinese keeps
  its own list (chinese.py). Her pick over "every language".
- Where it lives: the catalog file. The main file keeps a copy of only the sets someone keeps a card from (her
  OK: moving every card out would mean rebuilding inventory, wants, pulls and prices, which point at main.cards).
- Home: #125, in PR #149.

## How it works

- Find's card catalog (card_index) was already downloading every set of a searched language. It now keeps each set
  whole: index_sets has the set's name, series, release date, counts, logo and symbol; index_cards.detail has the
  card's printings and what its tags come from (DETAIL_KEYS). Database step 27 adds those columns (catalog file).
- GraphQL brings English sets in 2 requests each. Japanese and Taiwan have no GraphQL, so each card is asked once
  (fill_details, 500 a turn, then the job waits behind the others). At the 5-a-second background pace that's a
  few hours for those languages, once.
- catalog.copy_set stores a set from the catalog (no download except kept cards' full details, for prices);
  catalog.load_set tries it before cache_set. Used by _ensure_card, the scan pricing job, Find previews (a card in
  the catalog opens as its page) and the card page (a removed set comes back).
- Each night (sync.refresh_all) catalog_load.drop_unkept_sets removes main-file sets nobody keeps a card from
  (prices.KEPT_SQL or pulls), unless added by hand, from the Chinese list, named by a purchase, or not in the
  catalog. Then start_all picks up any new language.
- Data sources › Card sets as in the wireframe; Pause / Carry on (app_meta catalog_paused); ⋯ Load again.
- Review fix folded in: a preview set that failed to load is tried again after 10 minutes, not only after a restart.

## Wireframe

[catalog-load-wireframe.png](../specs/wireframes/catalog-load/catalog-load-wireframe.png). Built differences:
"Your own sets loaded first" dropped (your sets are already in the main file); Pause sits under the table.

## Tests

tests/test_catalog_load.py: copy with no download, kept cards' details, card page and preview from the catalog,
nightly removal, languages, pause and Data sources, whole language, details kept, step 27.
