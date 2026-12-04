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
list; the old `text_tabs` and `batch_tabs` were removed in review (4 Dec).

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

## Amendment (3 Dec): review redesign

Testing feedback, a design review and several rounds of mockups replaced the 3 Dec amendment (criteria 15 to 21)
with the design below. The issue's criteria need rewriting to match, and the whole amendment needs a go before
code. Wireframes 6 to 12 are drawn mockups at 320 px, light mode, in the app's font, colours and demo cards; the new
screens don't exist yet, so they aren't captures of the running app. Dark mode isn't drawn.

### Scan tab (wireframe 6)

- Start Scan (with a camera icon) and ⇄ Start Trade, then two groups: **To review** (being read or something
  left to review) and **Completed**.
- Each line: the note as its title (the date when there's no note), then the date and photo count; the value at
  the right with "5 to review" in amber, or nothing more once completed. A trade line shows "Misty $30.10 · Brock
  $28.40" on its own line. A spinner while photos are being read, an amber ring while something is left to review,
  a green check when completed.
- Delete batch moves into the batch's ⋯ menu. The Korean hint stays on Data sources only.

### Batch screen (wireframe 7)

- Top bar "Batch" with ⋯. The note is the title, editable in place (pencil); the date, time and who under it.
  `scan_batches.name` (60 characters) is the note: no database step.
- One panel: **Batch value · Matched · No price** side by side, with From · Binder as its last row. From · Binder
  opens the same sheet as today (where they came from, which binder, Done), without the help line.
- The cards as piles, each the same row: a stack sized by its count, the name, the count, and a value or a button:
  **To review** (no match or an unsure match; Review), **Matched** (sure matches; its value; opens the list of
  matched cards with printing, condition and price, each opening the review screen), **Duplicates** (Compare).
- **Reading** is its own panel under the piles while photos are read: a spinner, "15 of 21" and a bar. It goes
  when all are read.
- **Duplicates only appears once every photo in the batch is read**, so what it shows is final.
- Footer: **Add N to My Stash** (filled) and a round dark-teal camera button to its right. Add adds every card
  with a match straight away, unsure ones as their best guess, as today; review is optional. Photos with no match
  stay in the batch.

### Review (wireframe 8; search is wireframe 9)

- One page, opened by Review on the batch screen or by a card in Matched. Top bar: back (the previous photo),
  "Review · To review · 3 of 5", ✕; a progress bar under it.
- Your photo and the match side by side, centred and large, on a grey mat, with "Your photo" and the match word
  ("Possible match") under them. Then the card: name, set, number, printing and condition, the price at the right.
- Then the price panel: the source and its range, and the TCGplayer, PriceCharting, CardTrader and eBay sold links.
  Prices come before anything that changes the card.
- Further down the same page: printing (each with its price), condition (NM, LP, MP, HP, DMG as text), quantity,
  paid each, "Not this card? Other matches" (at most 4 plus Search), Remove photo from batch. No Details step.
- Tapping another match puts it in the match's place ("Picked by you"); only **Use match** answers and moves to
  the next photo. Search opens the Find this card sheet (wireframe 9, as polished earlier on 3 Dec).
- Footer: **Skip** (leaves it in To review and moves on) and **Use match**. After each answer an Undo bar shows
  for 5 seconds; the back arrow returns to the previous photo.

### Duplicates (wireframe 10)

- A duplicate set is every photo in this batch matched to the same card (name, set, number, printing), however
  many. **A photo whose card was already added from this batch counts too**, marked "Added".
- Compare shows one set at a time ("1 of 2 cards"): the match and every photo. ✕ on a photo drops it as a repeat
  snap (undo on the same spot). **Keep N** keeps the rest as that quantity, counting any already added.
  **Not this card** sends a wrongly matched photo to To review.

### Trades (wireframes 11 and 12)

- Top bar "Trade" with the other person's name and the note, and a QR button (Invite).
- A totals bar on top for both people: each name and total (with "1 no price" under a total when a card has no
  price), a bar split in each person's colour with a centre line, and who's ahead in names ("Misty +$1.70"). No
  "you give / you get" anywhere.
- A switch with both names and card counts ("Misty 6 | Brock 6") replaces Your cards / Brock's cards. The side
  shown has the same rows as a batch: **To review**, **Matched**, **No price** (Add price, a typed price that
  counts in the total), **Duplicates** once all are read, and **Reading**.
- The camera adds to the side shown, in that person's colour. On the other person's side the camera only shows
  while they aren't connected to add their own (below); when they disconnect, it comes back.
- **Review and agree** stays off while anything on either side is being read or left to review; the button says
  what it's waiting for ("2 cards still reading", "1 to review").
- Agree and finish: both sides with their totals and who's ahead, each person's Agreed mark, then for your stash
  where the other person's cards go, which of yours leave (as today) and how many have no price. Finish trade
  unlocks once both have agreed. Agreement is cleared when any card changes. Without a live link both agree on the
  one phone.

### Live link for the other person (wireframes 11 and 12; joined to this amendment, not its own issue)

- Invite (QR button): a QR code, a 4-digit code, a "<name> can add to his side" switch (on by default), Copy
  link. The link ends when the trade is finished or deleted.
- The other person opens it on their own phone with no login: the same trade screen, live, headed "Trade with
  <owner>", "shared by <owner>". They can scan only to their own side and review their own cards; they see both
  sides and every price and price link, and agree on their phone.
- Built on binder sharing's link-plus-code pass (`app/shared.py`, the `Lockout` limit on wrong codes): a pass for
  one trade only, nothing from the stash beyond the trade's cards.
- Needs decisions before building: how many photos a guest may send and how fast (they use the server's reader);
  where a guest's photos go when the trade is deleted; that the server must be reachable from where the trade
  happens. This likely needs a database step (the trade's link, code, switch and each side's agreement), so the
  pull request will say so at the top.

#### Live link: architecture and security review (4 Dec)

Wireframe 13 ([guest screens](../specs/wireframes/scan-batch-review/13-trade-link-guest.png)): the Invite sheet with
the 6-character code, connected and the switch; the guest's Enter the code page; the pages when an invite can't be
used. The QR code drawn is a stand-in.

The review (https://claude.ai/artifact/KPhLjooFV6PhPLGP1SB4Gr) changes the plan above. The designer agreed to
it on 4 Dec, with two changes: the guest sees the photos taken, and an invite lasts at most 4 hours. Building it
still needs a go.

- `/t/<token>`: a 128-bit random link and a 6-character code (binder alphabet, stored hashed). The invite stops
  after 10 wrong codes in total; the owner makes a new one.
- The pass is a signed cookie for that path only, bound to the first device. Every request checks that the
  trade exists, isn't finished and the invite still stands. It lasts 4 hours at most.
- A separate module (`app/trade_link.py`, `app/routes/trade_link.py`) that never calls `current_user`. The
  guest can see the trade, upload to their side, review their side's photos (Use match, Skip, Remove, Find) and
  agree. The side is fixed on the server.
- The guest sees both sides' cards, printings, conditions, prices, price links and the photos taken. Never
  binders, notes, paid prices, who added a card, other batches or the details of the owner's copies.
- Guest uploads: 300 per trade, 30 a minute, 20 MB each; photos the server can't re-save are refused. The owner's
  uploads stay unlimited. The reader takes turns between the owner's and the guest's photos.
- Agreement is stored per side with the trade's rev, and counts only while the rev matches. Finish checks it and
  changes the stash in one transaction.
- When the trade is deleted, the guest's photos are deleted with it.
- A database step: one table for the invite (trade, token, code hash, device, created, ended) and both
  agreements, plus marking a guest's photo.
- Connected: the guest's screen asks for the piles every 3 seconds, as the batch screen does; each ask notes the
  time on the invite. The guest counts as connected while that time is under 15 seconds old, so the owner's camera
  on the guest's side hides then and comes back when they leave.
- Undo and back for the guest live in a second signed cookie for `/t/<token>` only (the photo's earlier state and
  the last 20 photos), never in the app's session. It stays under 4 KB, as the owner's does.
- "<name> can add to their side": every guest upload and review action checks the switch on the server. Turned
  off, the guest's camera hides on their next ask (within 3 seconds) and any upload after that is refused.
- Activity log: each guest action is logged for the owner (invite opened, photo added or removed, match changed,
  agreed), with the trade and the time only: no internet address, device or name.
- The wrong-code count is kept on the invite in the database, so a restart doesn't reset it.
- Reaching the server: the guest's phone must reach the app over the internet. The setup guide gets a section
  saying so, and showing how to let only `/t/` and the files it needs through the proxy for a host who wants
  the rest of the app kept to their home network.
- Tests: wrong codes stop the invite, also after a restart; a second device is refused; logged-in routes refuse
  the guest pass; a guest can't touch the owner's side; the switch off refuses an upload; Finish fails on a change
  at the same moment; connected goes after 15 seconds; guest actions are logged without an address; the invite
  stops after 4 hours, Finish and Delete.

### Decisions this reverses (each needs the maintainer's go)

- 1 Dec: no Keep both on duplicates. Now Keep N.
- 2 Dec: only unsaved photos in this batch are duplicates. Now added ones count.
- 1 and 2 Dec: groups as headings Needs attention, Possible duplicates, Needs review, Being read, Reviewed. Now
  rows To review, Matched, Duplicates, Reading; `concepts.md` names change.
- 1 Dec: prices and links at the top of the card view, a separate card view. Now the review page, prices first.
- 3 Dec: a note box and a date title on the batch screen; the Save / Save & next footer; Find this card picked
  with Use only. Now the note as title, Skip / Use match.
- Trade spec 21 to 25: Your cards / <name>'s cards tabs, the difference worded from your side, Finish only on
  your phone. Now named sides, a totals bar, agreement by both.

### Answers and go (3 Dec, 11 PM)

Go on this amendment without the live link: Invite shows greyed out until the live link has its own architecture
review. All decisions in this section stand; condition chips are text (NM, LP, MP, HP, DMG).

- **Added** is a pile under Matched (count, value, opens the list of added cards). **Removed** is a row at the bottom
  with Put back, shown only when something was removed. Empty piles are hidden everywhere, trades too.
- A batch is **Completed** when every photo is added or removed (today's "Finished").
- The review page's footer is Skip / Use match when opened from To review, and one Save when opened from Matched or
  Added.
- **Add price** saves a typed price for that printing (`typed_prices`, the store the card page uses). It counts in
  the trade total and the card's value; it isn't the price paid. No database step.
- Text names people ("Brock scans their own cards" style, or just the name), never he/his.
- PR #138 was closed; the build lands in a new draft pull request.

### As built (4 Dec)

- Piles come from `scans.pile_of` and `pile_rows`; the batch screen asks `/scans/{id}/piles?since=rev` every 3
  seconds and redraws `_batch_live.html` and `_batch_foot.html` only when a photo changed. The grid, its tiles and
  `/changes` are gone.
- The review page is `/scans/item/{id}/details?pile=`; Use match, Skip, back and ✕ are plain form posts. Undo
  keeps the photo's state from when the page opened in the session (no database step).
- Agreement is two ticks on the Agree page; Finish checks both and the batch's rev, so any change since the page
  opened clears it. No database step.
- Empty batches count as Completed, as Clear completed batches already treated them.
- The photo's language tag moved from the tile to the photo on the review page.
- Find from the search page (Use for this photo) returns to the photo's review page, not the batch.

### As built: the live link (4 Dec)

- Database step 21: `trade_invites` (token, code hash, device, switch, wrong codes, seen, ends, why it ended),
  `trade_agreed` (side, rev) and `scans.by_guest`.
- `app/trade_link.py` holds the invite, pass and agreement; `app/routes/trade_link.py` the owner's invite routes
  and the guest's `/t/<token>` pages, which never call `current_user`.
- The QR code is drawn on the server as SVG with `segno` (pure Python, no dependencies).
- The guest's screen is the trade screen (wireframe 11, "Brock's phone"): the same totals bar, sides, piles and
  footer (`_batch_live.html`, `_batch_foot.html` with a `guest` mode), a Live dot, and the owner's live camera with
  the card outline (`_scan_camera.html`, `scan-batch.js` sending to `/t/<token>/photos`). Each shot carries the
  phone's id, so a repeat is ignored and ✕ takes it back out. A pile opens a list on `/t/<token>/pile/<pile>`.
- The code is typed into six boxes with a dash, like the owner's sheet; the dash is only looks.

### Trade price (designer's decisions, 4 Dec)

- Add price on either phone keeps a trade price on that photo (`scans.trade_price`, database step 22, US dollars
  per copy), never a typed price for the printing. The tile uses it only while no source has a price; a source's
  price then takes over. The other person can add one for their own side only.
- Finish writes each card's price in the trade into its history line ("Traded to Brock at $4.20", "Added from a
  trade with Brock at $3.10 (trade price)").
- After Finish (designer, 4 Dec): a card received at a trade price keeps it as a stand-in, a typed price of kind
  `trade` in dollars that `prices.resolve` drops as soon as anything else prices the printing.
- A background price update bumps the trade's rev too, so it clears an agreement like any other change.
- The guest's Find allows 30 searches a minute per invite.

### Found while drawing

- `.bt-name` in `base.css` styles both the tile's name label (position absolute) and the batch name form, so the
  name field doesn't show on the batch screen today. The note uses that field, so the build fixes it.
- The card view once showed Lapras twice among the other matches, likely the same card as a text guess and an
  Enhanced Search match. Not reproduced with demo data; the build checks the row has no repeats.

### Tests

- Scan tab groups To review and Completed; a trade line shows both names and totals.
- Batch: the three figures match the piles; Duplicates is absent while any photo is being read; Add adds every
  matched card, unsure ones as their best guess, and leaves photos with no match.
- Review: Use match answers and moves on; tapping another match doesn't answer; Skip keeps the photo in To review;
  Undo puts the last answer back; back returns to the previous photo.
- Duplicates: a set of three photos; ✕ then Keep 2 gives quantity 2; an added card's new photo joins a set; Not
  this card moves a photo to To review.
- Trade: Review and agree is off while reading or to review; No price with a typed price joins the total; Finish
  needs both agreements and clears them when a card changes; the camera hides on the other side only while they're
  connected with adding on.
- Live link: a wrong code is limited like binder codes; the pass reaches only this trade; a guest can add only to
  their side; the link stops working after Finish.
- The full suite and ruff before push.

## Amendment (4 Dec, afternoon): testing feedback

Waiting for a go. Wireframes 14 (review page), 15 (Scan tab and delete) and 16 (live link View).

- **Review page** (yours and the other person's): ✕ top left closes the review; footer Back / Skip / Use match
  (Back / Save from Matched or Added). Other matches sit right under the price links, then "Not there?" with
  Enhanced Search, Read again and Add by hand (also still in Find this card). Remove photo is a red outlined button.
  Price links, other matches and Not there buttons look like buttons and press in when tapped.
- **Scan tab:** no status circle; a trash button on each batch with a confirm popup; **Inactive batches**: not
  Completed and not changed for 24 hours. Any change (a match, the note, a photo, Add) brings it back to To review.
- **Batch screen:** the ⋯ menu goes (Delete was its only item); a trash icon beside the pencil, with a confirm popup.
- **Live link:** the other person's footer is the logo and "dexSTASH". Tapping your cards on their phone opens a
  **View** page: photo and match, price, sources and links, printing, condition and quantity as text, Back / Next.
  While their screen is open (the Live dot), your phone shows their cards the same way (View, with a note); when
  it isn't, you can change both sides as before.
- **Back** (fixed): Back on a pile, Compare or Agree goes to the batch, not the page before it.
