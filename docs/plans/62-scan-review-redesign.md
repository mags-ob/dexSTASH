# 62 + 63: Redesign the scan batch review

**Issues:** [#62](https://github.com/mags-ob/dexSTASH/issues/62) (review layout) and
[#63](https://github.com/mags-ob/dexSTASH/issues/63) (photo added as soon as it's taken). Both change the
batch screen, so they're planned and built together. The issues decide; this file explains.

## Context

- Spec: [scanning](../specs/scanning.md), items 4 to 6 (camera, sending) and 15 to 19 (review and Add).
- Today the batch is one grid in the order photos were taken, with a count line ("15 photos · 5 checked · 5 need
  a match") and Set for all. A photo is waiting, being read, ready, no match or failed; a ready one can be
  checked (✓) by Save in its card view. Added cards and Deleted scans fold below.
- The camera keeps photos on the phone until "Add N to batch".
- Trade scans (#81, PR #122) already have a per-side total and no count line or Set for all. This reuses that.
- Real batches are big: a whole binder, 80 to 1000+ photos in one go. Nothing here caps a batch.
- Earlier designs: the one-batch-screen grid (round 8) and the card view; see the scan specs and #81's plan.

## Wireframes

At 320 px, light and dark, made on the real screens with demo data
([folder](../specs/wireframes/scan-batch-review/)):

1. [Batch screen](../specs/wireframes/scan-batch-review/1-batch.png): now and proposed.
2. [A 300-photo batch](../specs/wireframes/scan-batch-review/2-big-batch.png): counts on each group, every tile shown.
3. [Card view](../specs/wireframes/scan-batch-review/3-card-view.png): now, proposed, after tapping Search, typing a set, after tapping a result.
4. [Camera](../specs/wireframes/scan-batch-review/4-camera.png): now and proposed (the camera is dark in both modes).

## Design

### Batch screen (#62)

- Top: the name, the started line and From · Binder stay. The count line and Set for all go (AC5).
- **Batch value** box under From · Binder: the matched cards' prices times quantity, with "Cards matched: N"
  and "No pricing: N" (no "prices still coming in" line, decided 1 Dec). Same sum as a trade side
  (`_trade_totals`), so a regular batch and a trade agree (AC6).
- **Groups**, each a heading with its count and nothing else (no description line, decided 1 Dec), in this
  order (AC7, AC8):
  1. **Needs attention**: no match, or the photo couldn't be read. Tile says what's wrong and "Tap to find it".
  2. **Possible duplicates** (added 1 Dec): two or more photos in this batch matched to the same card, not
     saved yet. Tiles look like any other: name, set · number, printing · condition · quantity; no "Scanned twice?" or
     time taken (decided 1 Dec). Nothing else under the group: no Keep
     both button or note (decided 1 Dec). Saving one moves it to Reviewed; removing one moves the other on to
     Needs review.
  3. **Needs review**: matched, not saved yet. Unsure matches (Possible, Long shot) first, with the word on the
     tile (AC2).
  4. **Being read**: waiting or being read, in the order taken.
  5. **Reviewed**: saved (✓). Folded by default.
  6. Added and Deleted scans stay as today, folded at the bottom.
- Saving a card moves its tile to Reviewed at once; Save & next opens the next one in Needs attention, then
  Possible duplicates, then Needs review. On a trade it stays on the same side first (decided 1 Dec).
- Big batches: each group shows all its tiles; folding a group is how you put it out of the way. No "Show N
  more" (decided 1 Dec). Pictures load as they scroll into view, so a 1000-photo batch still opens quickly.
- Add N to My Stash works as today: every matched card, asking first when some aren't reviewed.

### Card view (#62, AC1 and AC3)

- The top stays as today: the photo beside the best match, its name, set, number and price, then the price
  sources and the TCGplayer, PriceCharting, CardTrader and eBay links. No new heading or fold (decided 1 Dec).
- Straight under the links: "Not this card? Other likely matches", a row of the other guesses and Enhanced
  Search matches, ending in a **Search** tile. Change match goes.
- Printing, condition, quantity and paid follow.
- Tapping another match makes it the match at once (as today), and the view redraws with it on top.
- Tapping **Search** highlights the tile, hides printing to paid, and opens the name, number and set boxes under
  the row with their results. Tapping a result makes it the match ("Picked by you") and the view goes back to
  printing to paid. Cancel still undoes everything since the view opened.
- Results (added 1 Dec): one list, no "Name + Number / Name + Set / Set + Number" tabs. Every combination of
  the filled boxes counts: cards matching all of them first, then two, then one.
- Set box (added 1 Dec): typing shows a list of sets whose name or code matches ("base" gives Base Set, Base
  Set 2, Expansion Pack...), each with its code, language and year. Picking one fills the box.
- Not there? (added 1 Dec): three buttons, **Enhanced Search**, **Read again** and **Add by hand**.
  Enhanced Search and Read again close the card view and go back to the batch, where the tile shows in Being
  read until it's done (today the card view stays open).
- A photo with no match opens on the search, as today.

### Camera (#63)

- Each shot is sent the moment it's taken (the same send queue as today: kept on the phone until the server
  has it, sent again on a weak connection). No "Add to batch" step.
- The strip shows this session's shots, each with a small mark: sending (spinner) or sent (an upload arrow).
  Not a ✓, which would read as finished. The camera shows nothing about reading (decided 1 Dec).
- ✕ on any shot in the strip takes it out of the batch (to Deleted scans, so Put back works); one still sending
  is simply not sent (decided 1 Dec).
- Photos are read one at a time, in the order taken, as today. No "read X at a time" setting (decided 1 Dec).
- The line under the strip: "N in this batch · N sending" and "✕ removes it from the batch".
- The right button becomes **Done**, which closes the
  camera; anything still sending carries on, with today's leave warning.
- Closing with ✕ no longer asks "Discard N photos?": nothing is waiting to be discarded.
- On a trade, the side switch works as today; each shot goes to the side it was taken for.

## Files

As built (3 Dec): also `_batch_value.html` (the value box, swapped in by the changes feed), `_scan_sets.html`
and `GET /scans/item/{id}/sets` (set suggestions, from the set lists the search already uses), and
`POST /scans/{batch}/photos/remove` (✕ by the phone's id). `scans.ranked_cards` / `batch_results` give the one
list; `text_tabs` stays for its tests and nothing else.

- `app/templates/scan_batch.html`: value box, groups, camera strip and Done; count line and Set for all sheet out.
- `app/templates/_scan_item.html`: group per tile (`data-section`), unsure word, "Couldn't read it".
- `app/templates/_scan_details.html`: other matches row with Search tile under the links; Change match out;
  Not there buttons; set suggestions under the Set box.
- `app/templates/_scan_found.html` and the found route: one ranked list instead of tabs; a sets lookup for the
  Set box (local sets table, no outside request).
- `app/static/js/scan-batch.js`: place tiles by group, counts per group, send on snap, strip marks.
- `app/static/css/scan-batch.css`, and `scan-details` CSS where the card view lives.
- `app/scans.py`: duplicates (same matched card twice, not saved, not kept), `group_of(scan)`, `counts()` per group, `next_open()` in group order; `set_all` removed.
- `app/routes/scans.py`: Enhanced Search and Read again send back to the batch; batch value for any batch; `/set-all` route removed; changes feed returns group counts.
- `docs/specs/scanning.md`: items 4 to 6, 15 to 18 and 24; `docs/concepts.md`: the group names and Batch value.

## Steps

1. #63 first (camera only), so it can be tried on the NAS test copy early.
2. Groups and counts on the batch screen, then Batch value, then the count line and Set for all out.
3. Possible duplicates.
4. Card view: reorder, Not there buttons, one results list, set suggestions.
5. Spec, concepts, CHANGELOG.

## Tests

- AC per issue: a test each in `tests/test_scan_review.py` (new, next to the other scan tests): groups and their
  order, unsure first, Save moves to Reviewed, counts in the changes feed, value total matches the trade sum,
  no count line or Set for all, card view shows other matches and the Search tile above the fold, a photo
  sent from the camera is in the batch with no Add step, ✕ on the newest moves it to Deleted scans, same card twice lands in Possible duplicates and saving
  or removing one moves them on, results rank all-boxes matches first, "base" suggests Base Set, Enhanced Search sends back
  to the batch.
- A 500-photo batch renders under a time limit, with every tile.
- The full suite and ruff before push.

## Technical review (1 Dec)

Checked against the scan code, routes and worker. Gaps the build must cover:

1. **Duplicates move with their sibling.** A tile's group depends on another tile, but the changes feed only
   re-renders rows whose `rev` changed. Built: the feed sends the list of duplicate ids on every poll, and the
   page moves every matched tile by it (a tile is drawn with its own group; the page makes it a duplicate).
2. **Counts stay cheap.** `counts()` runs on every 3 s poll and loads every open scan with its details. Group
   counts become SQL `COUNT`s (duplicates by `GROUP BY` the matched card), so a 1000-photo batch polls quickly.
3. **Photos load lazily.** Not done: round 26 made the raw photo `<img>` load eagerly on purpose (a photo
   redrawn while loading showed only its top), and a test keeps it so. Matched tiles use `card_picture`, which
   is lazy, so in a big batch only tiles being read or without a match load their photo at once.
4. **✕ after sending needs the scan id.** The upload answers with tile HTML, not the id. The camera keeps each
   shot's `client_id`; ✕ calls a remove-by-`client_id` route for the batch (moves it to Deleted scans). A shot
   still in the queue is dropped from it; one mid-upload is removed as soon as the upload lands.
5. **Enhanced Search and Read again go back to the batch.** Today the picture-search route redirects with
   `open=...&change=1`, which reopens the card view. It returns to the batch instead (no `open`). Both already
   clear the snapshot (`undo_json`), so Cancel can't undo them.
6. **Batch value prices added cards too.** Added scans clear `guesses_json` but keep card, printing and
   condition, so the value prices from those, through `resolve` like `_trade_totals`, not from the guesses.
   Chinese (and other) cards often have no price until they're in the stash and the price update has run
   (CardTrader is only asked about stash cards; a match not yet added only gets TCGdex's price). They count
   under "No pricing" until then, and the value reads stored prices, so it fills in after the price update.
7. **Save & next and "5 of 15"** (`next_open()`, `position()`) today go by photo order only, so on a trade they
   jump between sides. They go by side first (the side of the card you're on), then group order, then photo
   order; "5 of 15" counts within that side. Fixed here (her ask, 1 Dec).
8. **Set for all out cleanly:** the `/set-all` route, its tests and its line in `tests/routes.txt` go.
9. **Trades:** groups sit inside each side; the side filter (`data-side`) works within groups as today.
   Save & next stays on the side (item 7).
10. **Set suggestions** come from the local sets table only (no outside request), matched on name and code.
11. **Prices before Add:** see the 2 Dec note under Open questions (rev bump after the background price job,
    Chinese matches kept and priced, a test with a zh-cn match priced by CardTrader before Add).
12. **After PR #130:** it changes `TilePrices` and the upload limit in the same files; merge main in first.

Worker order is already oldest first, so "read in the order taken" needs no change.

## Open questions

Asked on the issues; answers go here.

- 1 Dec: prices and links stay at the top, no section or heading of their own.
- 1 Dec: no "Show N more" in big batches; the foldable groups are enough (question 4).
- 1 Dec: #62 and #63 stay two issues, one branch and one PR.
- 1 Dec: no "read X at a time" setting; camera shows sent, not read; ✕ on any shot removes it from the batch.
- 1 Dec: no Keep both button or note on Possible duplicates; group headings have no description.
- 1 Dec: added Possible duplicates, Not there buttons, set suggestions and one results list (see Design).
- 2 Dec: unsure first in Needs review; a Being read group; Batch value counts matched cards incl. added ones;
  Add as today; trades get the groups per side, totals unchanged; only unsaved photos in this batch can be
  duplicates; a duplicate = same name, set, number and printing (same card id and variant).
- 2 Dec: no banners at the top of the batch screen ("Added to your cards." and "Trade finished." go).
- 2 Dec: prices come BEFORE Add, Chinese cards especially, so Batch value and trade totals include them.
  The app already prices a batch's matches in the background before Add (`_price_matches_later`: TCGCSV,
  CardTrader, PriceCharting for their sets), but when that job ends it doesn't bump the scans' `rev`, so tiles
  and totals only change on a reload (Add reloads, which is why prices seem to come after adding). Fix: bump
  the rev of the batch's matched scans when the job ends; check that a Chinese (zh-cn/zh-tw) match whose card
  isn't in `cards` yet still gets kept and priced; run the job again when a match changes. No price check on Add.
- 2 Dec: the Add to My Stash sheet warns when cards still have no price ("N cards have no price yet"). The
  trade's Finish sheet keeps its "N cards have no price" warning.

## Amendment (3 Dec): testing feedback

Criteria 15 to 18 on the issue. Needs a go before code.

- **Duplicates (15).** `scans.duplicates` stops filtering on `checked = 0`; a key with two or more photos is a duplicate set while any photo in it is unchecked. All checked: the set goes to Reviewed. Saved tiles keep `data-checked` and the ✓. `next_open` still skips checked photos. Saving or picking a match bumps the rev of the set's other photos so their tiles move without a reload.
- **Batch list (16, 17).** `scans.html`: the New batch panel becomes two buttons, Start Scan and ⇄ Start Trade (same forms). Each line: weekday and date on top, value at the right (`_batch_value`, or the trade's two sides on their own line), note under it, then time, photos and who. The value for many batches needs one query per list, not one per batch.
- **Note (18).** The existing `scan_batches.name` (60 characters) becomes the note: no database step. The batch screen shows the date as its title and a note box under "Started"; the list shows the note under the date. Trades keep "⇄ Trade with <name>" on the note line.
- Mockups: wireframes 5, 6 and 7 (320 px).
- Tests: a saved duplicate stays in the group; a new photo of a reviewed card pulls it in; all saved leaves the group; the list shows the weekday, value and note; Start Scan and Start Trade start the right kind.
- **Card view (19, 20, 21), added the same evening.** Other likely matches: at most 4 plus Search, a 5-column grid with no scroller. Condition chips show an icon each (new LP, MP and HP icons in app/icons.py: a card with 1, 2 and 3 wear marks) and no text, in one 5-column row (full name as the chip's title and aria-label, and after the "Condition" label once picked). Search becomes a full-screen sheet over the card view, built like the filter panel: header "Find this card" with ✕, the three boxes, set suggestions, results, Not there?, and a pinned "Use <card>" button: tapping a result only selects it. No photo in the sheet: the compare button on each result already shows it. Mockups 8 and 9.
