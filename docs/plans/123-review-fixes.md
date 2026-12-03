# Fix speed, outside-site and safety issues from the app review

- **Issue:** [#123](https://github.com/mags-ob/dexSTASH/issues/123), grouped with
  [#121](https://github.com/mags-ob/dexSTASH/issues/121) (TCG Pocket cards on Pokémon pages) and
  [#58](https://github.com/mags-ob/dexSTASH/issues/58) (outdated notes). Added 25 Nov 2026:
  [#124](https://github.com/mags-ob/dexSTASH/issues/124) (screens, wording, accessibility) joins the same branch;
  its part is planned separately once its mockups have a go.
- **Branch:** `fix/review-fixes`, one pull request.
- **Context:** the whole-app review of 21 Nov 2026. The site queue is from #77 (`app/sites.py`, `jobs.pool`).
  Tile prices on scans are from #81 (trade scanning).

## Design

### Outside sites

- **E1. Find's filtered searches.** `jobs.pool` passes the page's quick-try setting (`tcgdex.page_wait`) to its
  threads, so each lookup gets the page timeout (8 s, no retry) and skips TCGdex for a minute once it has timed
  out. `search.MAX_DETAILS` drops from 400 to 96: at most 96 cards are looked up on TCGdex per search. Cards whose
  details are stored here (or in the local catalog) don't count, since they cost no request.
  When the limit cut some cards off, scrolling to the end of the results checks the next 96 by itself (htmx
  `revealed`, `deeper=2`, `3`…, at most 4 steps, so 384 cards) and adds what it finds, showing "Checking more
  cards…" meanwhile. If a step fails, the line becomes a "Try again" link. Her choice, 26 Nov 2026, instead of
  a Look further button. The cards already looked up come from the saved replies, so each step sends at
  most about 96 new requests. The link is a screen change, so it is in #124's mockups.
- **E2. One way to start a background thread.** A new `jobs.thread(target, name)` starts a thread that is marked
  as background first, so its requests wait for pages and take turns per site. Every thread in `app/` that can
  reach another site uses it: the scan reader and Enhanced Search workers, tile prices, followed-picture checks,
  after-start tasks, TCGdex's set list refresh, the nightly schedule, set values and Pokédex facts. A test reads
  every `threading.Thread(` in `app/` and fails on any outside a short allow-list (the job runner, which marks
  itself; the picture model's unload timer and the scanner process watcher, which send no requests).
- **SC3. Tile prices.** Run on a `jobs.thread`, so they queue. After 3 failed lookups in a row the thread stops and
  no new lookups start for 60 seconds.
- **PR1. Plain errors.** Find, a set from Find, and a card from Find say "Couldn't reach TCGdex. Try again in a
  minute." The detail goes to the Activity log.
- **F2.** A Pokémon page treats any failed TCGdex request (403, 500…) as "couldn't reach TCGdex", not as "no
  cards".

### Scan prices

- **P8.** `TilePrices` drops entries older than `FRESH` whenever it keeps a new one.
- **T1.** `TilePrices.forget(card)` runs whenever a price is typed, a PriceCharting price is typed, or a card goes
  back to what TCGdex has. The tile and the batch or trade total use the new price at the next page load.
- **T2.** `prices.resolve` places a price for the whole card (CardTrader's) on the printing a waiting scan of that
  card shows, when nobody has or chases a printing of it. A scan with no printing picked uses the card's first
  base printing, as its tile does.

### Safety

- **M1.** "Clear the collection" and an import with "Remove … cards that aren't in the file" first make a backup
  (`…-clear.db`, `…-import.db`, shown on Account as "Before clearing" and "Before an import"). Both confirmations
  say a backup is made first. Only admins see and can use "Remove".
- **P4.** A wrong current password on Account counts towards the same lockout as a wrong sign-in, for that user and
  address.
- **P5.** One request carrying more than 50 photos is refused with a plain message. The app sends each photo in its own request, so a batch (a whole binder, 1,000+ photos) has no limit; a test covers that.
- **M2.** The card extras redirect escapes the card id.
- **SC1.** "Add to a Pokémon set" saves once at the end: the helpers it calls take `commit=False`.

### Speed and tidy-up

- **P7.** `deploy/entrypoint.sh` only changes the data folder's owner when its owner isn't PUID:PGID already.
- **SH2.** A shared binder page builds the binder's rows once per request, and works out every card's pictures
  from one query for the cards and one for their extras.
- **SH5.** A shared tile offers the sprite only when the sprite file is there.
- **P1.** Unused helpers are deleted, with tests that only covered them.
- **P2.** The Dockerfile no longer repeats the version in its label (the release tools label the image). The test
  that compared the two now checks the Dockerfile has no version of its own.

### #121 TCG Pocket cards

- `chase.list_briefs` leaves Pocket cards out, as the name search beside it already does.
- Upgrade task 13 runs the existing Pocket clean-up again (`catalog.drop_pocket`): Pocket cards already saved in
  Pokémon sets are removed and their arts grouped again. A Pocket card someone owns is kept and logged, as task 1
  did. This answers the issue's question the same way 0.29 did, so nothing new is decided.

### #58 Outdated notes

The five notes listed on the issue are brought in line with the specs.

## Tests

| Criterion | Test |
| --- | --- |
| 1. Page timeout, about 96 lookups | `jobs.pool` threads see `in_page()`; a filtered search with 300 unstored cards asks for 96; `deeper=2` asks for the next 96 |
| 2. Every thread queues | the thread allow-list test; `jobs.thread` marks its thread |
| 3. Backup first, admins remove | clear and import each leave a backup; a member's "remove missing" is refused |
| 4. T1 | a typed price shows on a scan tile straight after it's saved |
| 5. T2 | a Chinese card with one CardTrader price for two printings gets it on the scan's printing |
| 6. The rest | P4 lockout, P5 cap, M2 escaping, SC1 rollback, SC3 stop after failures, P8 pruning, F2, PR1, SH2 query count, SH5, #121 filter and upgrade task |

## Notes

- `tools/` is a process file, so P2 doesn't change `tools/release_image.py`.

## Added 25 Nov 2026: #124 screens, wording and accessibility

Mockups at 320 px, now and proposed, light and dark, in
[docs/specs/wireframes/review-screens/](../specs/wireframes/review-screens/). They are made from the running app
with the change applied in the browser, so colours and spacing are the real ones.

| Item | Mockup | Change |
| --- | --- | --- |
| U1, PR4 | every sheet (grey text, tabs) | grey text darker in light mode (#5c5c61) and lighter in dark (#ababb2); teal text on a teal tint darker in light (#256b6b), lighter in dark (#7fd0d0). Worked out from the theme, so other themes pass too |
| U2 | `card-taps.png` | chart range chips at least 32 × 44 px, the ✕ on tags at least 24 px |
| U3, U4, U5, F5 | none (not visible) | import file box gets a label; binder pages scroller shows the accent focus ring; the Light/Dark switch uses real radio buttons; Find pictures get empty alt text when the name is under them |
| M3, M7 | `value.png`, `add-by-hand.png` | one line "History starts … and fills in each night."; titles "Value" and "Add by hand" |
| M4 | `import.png` | the shorter intro |
| M5 | none (not visible) | the Pokémon picker loads when its sheet opens |
| M6 | `spending.png` | amount, date and Save on their own rows below 360 px |
| F3, F4 | `set-page.png` | the set code once; the sort switch on its own row below 360 px |
| SH3, SH4 | `shared-binder.png`, `shared-card.png` | shared pages follow the visitor's light or dark setting; teal buttons with white text use #2e7d7d; a shared card opened on its own gets the full page |
| SC2 | `scan.png` | the shorter scanning-off notice |
| PR2 | `data-sources.png` | each About is two short sentences and a link to the README |
| P9 | `activity-log.png` | "uvicorn.error" shows as "Web server" |
| E1 (#123) | `find-more-on-scroll.png` | at the end of a capped search, scrolling down checks the next 96 by itself, with "Checking more cards…" while it works and "Try again" if it fails |

### Built (30 Nov 2026)

Go given 30 Nov 2026 (load-on-scroll instead of Look further, her choice 26 Nov). Differences from the mockups:

- U1: accent text is worked out per theme in `themes.ink_on_tint` (5:1 on the strongest tint in light, 6:1 in dark),
  which gives #286868 and #83cfcf for the default theme (the mockups used #256b6b and #7fd0d0). It applies to all
  accent text, not only chips, since links on the tinted page background also missed 4.5:1. Light mode's green
  (`--ok`) is darker (#147333) for the same reason.
- SH4: a shared card opened on its own shows "‹ Back to the binder" instead of the pop-up's ‹ ✕ › buttons, which
  need the binder around them.
- PR2: the README is kept short, so the rest of each About moved to a new guide, `docs/data-sources.md`, linked
  from the README's Guides.
- M5: the sheet's search box says "Search Pokémon by name or number" (the count came from the list).
- The automatic check (axe-core 4.10, WCAG 2.2 AA) at 320 px, light and dark, on Home, Find, My Stash, sets,
  binders, Value, Spending, a set, a card, Add by hand, Scan, Import, Account, Data sources, Activity log,
  Chases, a Pokémon page and a shared binder and card: no problems left (before: 57 contrast, 4 target-size
  and 2 label problems, and no title or language on a shared card opened on its own).

### Validate checks (1 Dec 2026, on the maintainer's Mac)

Scan: no leaks in this branch's commits (the one gitleaks hit is a fake token in `tests/test_price_fixes.py`, already
on main); private words not checked (no `rules/private-words.txt` on that Mac). ruff and pip-audit clean. Tests: all
pass apart from two Linux-only tests that fail on main there too, and five skipped for `onnxruntime` on Python 3.14.

Fixed from the reviews:
- A failed tile price lookup is kept as "no price" for a while again, so it isn't asked on every poll.
- Upgrade task 13 keeps the art joins of Pocket cards someone owns.
- The entrypoint changes the owner of anything in the data folder that isn't PUID:PGID (one `find`), not only
  the top folder.
- A Find scroll step prices only the new cards; a shared binder's grid with no search or filter reuses the rows
  already built.
- The Pokémon picker clears its load error after a later load, and draws once when opened twice quickly.

Left, for the maintainer to decide:
- `prices.scanned_printing` reads `scan_matches` without an index on `card_id`; an index needs a database step (decided 1 Dec: goes with #120).
- A shared binder's grid still reads each card's extra pictures (`card_pictures.more`) one card at a time.
- The 96-lookup limit is per language and spelling; `deeper` is capped at 4.
- The 50-photo cap applies once the upload has arrived; the reverse proxy's body limit is what stops a huge one.
- "Lower quantities" on import removes copies without a backup (decided 1 Dec: fixed here, see below).

## Added 1 Dec 2026: G1, TCGdex's GraphQL refuses rarity

Found while testing the pull request on the test copy. TCGdex's GraphQL now fails a whole set when rarity is asked
for ("Cannot return null for non-nullable field Card.rarity" on every card, checked on Base Set from the
maintainer's Mac); the same request without rarity works, and the card's REST page has its rarity. Refreshing a
stored set then asked TCGdex card by card, about 100 requests a set, and TCGdex answered 503.

- `tcgdex.graphql_set` asks for a set's cards; when the errors name `Card.<field>` (never id, localId or name), it
  asks once more without those fields and leaves them out of every set request for a day (`REFUSED_FOR`).
  `TCGdex.set_cards` and `card_index._fetch_set` both use it.
- `catalog.cache_set`: a card that came without rarity keeps the rarity stored for it; only cards with none
  stored (and kept cards, as before) are asked one by one.
- Find's catalog: cards that came without a refused field are stored as "no details yet" (illustrator NULL), so
  `store_set` keeps their earlier details and `fill_details` asks for new cards later in the background.
- `search.find_cards`: a catalog card with no rarity kept is asked when searching by rarity, instead of being
  treated as having none.
- Tests (`tests/test_review_fixes.py`): a stored set refreshes in two requests and keeps its rarities, and the
  next set goes straight to the request that works; Find's catalog keeps its rarities; a card with no rarity is
  asked when finding by rarity. `tests/conftest.py` clears the remembered fields before each test.

## Added 1 Dec 2026: M1 also covers "Lower quantities"

The maintainer's choice, 1 Dec 2026: an import with "Lower quantities to the file's" ticked makes a "Before an import"
backup first when it would lower any quantity (`importer.review`'s `fewer` list), as removing missing cards does. An
import that only adds makes none. The tick's note says "A backup is made first." when the file lowers something.
Test: `test_an_import_that_lowers_quantities_makes_a_backup_first`.

Left for #120 (the maintainer's choice): an index on `scan_matches (card_id)` for `prices.scanned_printing`, in #120's
database step, so one step covers both.

## Added 3 Dec 2026: one GraphQL request for a set GraphQL hasn't got

The maintainer's ask, from the test copy's log: Find's catalog asked GraphQL twice for each Japanese set (full
fields, then basic fields), though GraphQL has no Japanese or Taiwan sets. `tcgdex.graphql_set` now returns
(None, None) when GraphQL answers with no set and no errors, and `card_index._fetch_set` then goes straight to the
set's list. Test: `test_a_set_graphql_hasnt_got_is_asked_once_then_read_from_its_list`.
