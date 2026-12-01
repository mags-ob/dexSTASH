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
3. [Card view](../specs/wireframes/scan-batch-review/3-card-view.png): now, proposed, after tapping Search, after tapping a result.
4. [Camera](../specs/wireframes/scan-batch-review/4-camera.png): now and proposed (the camera is dark in both modes).

## Design

### Batch screen (#62)

- Top: the name, the started line and From · Binder stay. The count line and Set for all go (AC5).
- **Batch value** box under From · Binder: the matched cards' prices times quantity, "N cards matched",
  "N no price yet" and "prices still coming in" while tile prices load. Same sum as a trade side
  (`_trade_totals`), so a regular batch and a trade agree (AC6).
- **Groups**, each a heading with its count, in this order (AC7, AC8):
  1. **Needs attention**: no match, or the photo couldn't be read. Tile says what's wrong and "Tap to find it".
  2. **Needs review**: matched, not saved yet. Unsure matches (Possible, Long shot) first, with the word on the
     tile (AC2).
  3. **Being read**: waiting or being read, in the order taken.
  4. **Reviewed**: saved (✓). Folded by default.
  5. Added and Deleted scans stay as today, folded at the bottom.
- Saving a card moves its tile to Reviewed at once; Save & next opens the next one in Needs attention, then
  Needs review.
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
  the row with their results, plus "Not there? Enhanced Search · Read again · By hand". Tapping a result makes
  it the match ("Picked by you") and the view goes back to printing to paid. Cancel still undoes everything
  since the view opened.
- A photo with no match opens on the search, as today.

### Camera (#63)

- Each shot is sent the moment it's taken (the same send queue as today: kept on the phone until the server
  has it, sent again on a weak connection). No "Add to batch" step.
- The strip shows this session's shots, each with a small mark: sending (spinner) or in the batch (✓).
- ✕ on the newest shot takes it out of the batch (to Deleted scans, so Put back works). Older ones are removed
  from the batch screen.
- The line under the strip: "N in this batch · N sending". The right button becomes **Done**, which closes the
  camera; anything still sending carries on, with today's leave warning.
- Closing with ✕ no longer asks "Discard N photos?": nothing is waiting to be discarded.
- On a trade, the side switch works as today; each shot goes to the side it was taken for.

## Files

- `app/templates/scan_batch.html`: value box, groups, camera strip and Done; count line and Set for all sheet out.
- `app/templates/_scan_item.html`: group per tile (`data-section`), unsure word, "Couldn't read it".
- `app/templates/_scan_details.html`: other matches row with Search tile under the links; Change match out.
- `app/static/js/scan-batch.js`: place tiles by group, counts per group, send on snap, strip marks.
- `app/static/css/scan-batch.css`, and `scan-details` CSS where the card view lives.
- `app/scans.py`: `group_of(scan)`, `counts()` per group, `next_open()` in group order; `set_all` removed.
- `app/routes/scans.py`: batch value for any batch; `/set-all` route removed; changes feed returns group counts.
- `docs/specs/scanning.md`: items 4 to 6, 15 to 18 and 24; `docs/concepts.md`: the group names and Batch value.

## Steps

1. #63 first (camera only), so it can be tried on the NAS test copy early.
2. Groups and counts on the batch screen, then Batch value, then the count line and Set for all out.
3. Card view reorder.
4. Spec, concepts, CHANGELOG.

## Tests

- AC per issue: a test each in `tests/test_scan_review.py` (new, next to the other scan tests): groups and their
  order, unsure first, Save moves to Reviewed, counts in the changes feed, value total matches the trade sum,
  no count line or Set for all, card view shows other matches and the Search tile above the fold, a photo
  sent from the camera is in the batch with no Add step, ✕ on the newest moves it to Deleted scans.
- A 500-photo batch renders under a time limit, with every tile.
- The full suite and ruff before push.

## Open questions

Asked on the issues; answers go here.

- 1 Dec: prices and links stay at the top, no section or heading of their own.
- 1 Dec: no "Show N more" in big batches; the foldable groups are enough (question 4).
