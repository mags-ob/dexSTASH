# 173-scan-camera-first: plan for #173

The issue decides; this file explains.

**Issue:** #173 (with #32 folded in)

## Context

- Today the Scan tab is a list of batches (To review, Inactive, Completed) with Start Scan and Start Trade.
  Start Scan makes a batch and opens the camera. Each batch has its own page with the piles, its own From and
  Binder, its own note, and Add N to My Stash. Spec: [scanning](../../specs/scanning.md), items 4 to 19.
- Batches belong to the collection, so both logins in a household see the same ones.
- Earlier plans: [62](../62-scan-review-redesign.md) (piles and review), [63](../63-add-photo-straight-away.md)
  (each shot sent at once), [32](../32-scan-review-big-screens.md) (big screens, now folded in here).
- #184 (being built separately) adds a small photo preview to the Matched list and Save & next on a matched
  card. This plan keeps both and builds on the Matched list as #184 leaves it.
- #118 is decided as option B: scanning is on by default and set up in the first-time wizard; off is still
  possible.

## Design

**Scan opens the camera.** Tapping Scan in the footer opens the live camera at once. The camera's top bar has
✕, a "Scan list · N to review" chip and Upload. Done or ✕ shows the scan list. If the phone refuses the camera
(or there's none, like desktop Safari), the scan list opens with Upload and Allow camera. When scanning is
off, Scan shows the scan list with today's "scanning is off" note instead of the camera.

**One running scan list instead of batches.** The scan list is today's batch page without the batch: the
same panel (value of what's waiting, Matched, No price), Reading, and the piles To review, Matched,
Duplicates, Added today and Removed, with Add N to My Stash and the round camera button. Review, Use match,
Skip, Save & next, Compare and Find all work as today. The list is shared by the household, like batches are
now.

- A scan leaves the list when its card is added or the photo is removed (to Deleted scans, as today).
- Nothing you haven't looked at ever times out. With 80 to 1,000+ photos in one go, dropping unreviewed
  scans would lose work.
- Added today shows what was added since midnight, then empties itself. The cards stay in My Stash.
- Duplicates compares what's in the list plus what was added today.

**From and Binder move to Add.** A batch held its From and Binder. Add N to My Stash now opens a sheet with
the same choices, starting on what was picked last time, and says what stays behind ("5 still to review and
6 reading stay in the list"). Big runs still add in one tap.

**Trades stay as they are.** A trade keeps two sides, the totals, the invite link and Agree, because all of
that needs its own space. Start Trade moves to a "⇄ Trade" link on the scan list's top bar and to the ⋯ page
"Trades and earlier batches", which also lists open trades.

**Old batches.** No new batches are made. Batches that still have something to review stay on "Trades and
earlier batches" and open as today until they're finished or deleted. "Move all into my scan list" moves
their waiting photos into the list (their From and Binder are then asked at Add). Completed batches go
when Clear completed is used, as now.

**Wide screens (from #32).** From about 900 px wide, a pile opens as a grid of photo-and-match tiles in
three columns, and a tile opens its review on the right instead of a new page. At phone width nothing
changes.

**Set aside:** keeping batches but skipping the Start Scan step (smaller change, but keeps the managing
of batches the issue wants gone); a time limit on unreviewed scans (risky for big runs); a list per login
(batches are shared today, and a household scans together).

## Docs impact

- `docs/specs/scanning.md`: items 4, 7, 15, 18 and 19 rewritten for the scan list; trades note that they
  start from the scan list.
- `docs/concepts.md`: "batch" becomes "scan list" for everyday scanning; trades keep "trade".
- `docs/product.md`: Scan opens the camera.
- README: the Scan line, if it names batches.
- `CHANGELOG.md` collector notes.

## Files

- `app/db.py`: one migration, a `kind` column on `scan_batches` ('list', 'batch', 'trade') and one 'list'
  row per collection, made on first use.
- `app/scans.py`: `scan_list(conn, collection_id)` (get or make), Added today filter, duplicates window,
  move photos from an old batch.
- `app/routes/scans.py`: `/scans` shows the scan list (camera opens unless `?list=1`); Add takes From and
  Binder; `/scans/earlier` page; move route. Batch routes stay for trades and old batches.
- Templates: `scans.html` (becomes the list), new `scans_earlier.html`, Add sheet in `scan_batch.html`'s
  macros, `_scan_camera.html` top bar chip, footer Scan link.
- CSS/JS: `scans.css`, `scan-batch.js` (wide grid and side review), camera opening on load.

## Steps

1. Migration and `scan_list`, with tests.
2. Scan list page reusing the batch page's piles; Added today; Add sheet with From and Binder.
3. Camera opens on Scan; chip, Done, refused-camera and scanning-off paths.
4. Trades and earlier batches page; move into list.
5. Wide-screen grid and side review.
6. Spec, concepts, product, CHANGELOG; full test suite.

## Tests

- Opening Scan gives the camera page; `?list=1` gives the list; scanning off gives the list with the note.
- Photos from the camera land in the collection's one scan list; a second login sees the same list.
- Added scans leave the list; Added today hides after midnight (clock moved in the test).
- Unreviewed scans stay after any amount of time.
- Add with From and Binder puts every matched card in that binder and purchase; reading and to-review stay.
- 1,000 photos in the list: piles page stays under today's batch page time.
- Old batch still opens; Move all moves only waiting photos; a trade is never moved.
- Wide view: grid and side panel at 1100 px; phone width unchanged (screenshot check).

## Open questions (Maggie decides)

1. One running list instead of batches (recommended), or keep batches and only skip Start Scan?
2. Shared by the household (recommended, as batches are now), or one list per login?
3. Added today empties at midnight (recommended), or after 24 hours, or stays until cleared?
4. Old batches: keep them on the ⋯ page until done, with Move all (recommended), or move them all into the
   list when the update lands?
