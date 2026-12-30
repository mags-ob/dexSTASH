# 59: Rearrange binders

**Issue:** [#59](https://github.com/mags-ob/dexSTASH/issues/59). The issue decides; this file explains.

Not ready for the go yet: #59's issue body still needs the definition, criteria and a link to this file.
Nothing here is built until the maintainer's go.

## Added 15 Dec

#59 started as "Write the binders spec". The maintainer asked for binder rearranging in the next release
(1.2.0), folded into #59 rather than a new issue, and picked all four parts: your own order, reordering the binder
list, moving cards between binders, and a guided arrange mode. The spec (`docs/specs/binders.md`) is still
written first, from the current code.

## Added 16 Dec: the design

Worked out with the maintainer on a phone-width canvas (Screens, below). Everything in Decisions was settled
there. Three ideas that came up are bigger than #59 and are drafted as new issues (Split out, below).

## Added 16 Dec: review fixes and pictures

A review of the 16 Dec plan found one design problem and some gaps; all are fixed below in place. The maintainer also
asked to bring covers and picture pockets (art found online, pasted into pockets or used as a binder cover) into
this work, so they are now pull request 5 instead of a split-out issue (her call, 16 Dec).

What changed in this file:

- **Chase fill** no longer runs inside `inventory.set_quantity` (Rules in code). Scan review adds a copy and then
  puts it in the chosen binder, and changing a copy's condition sets a line to 0 and adds it back; both would have
  let a chase pocket grab the copy.
- **Push the rest along** with no empty pocket after: the last card goes to a new pocket after the last one (decision 9).
- **Lay out** order names say what they sort by (decision 18).
- **Undo** keeps the pockets before and a fingerprint of after, so it can tell when something changed since, and
  covers sections (decision 12, Rules in code).
- **Sections** are stored by pocket, not page, so changing pockets a page doesn't point them at the wrong cards (Data).
- **Guided arrange** says when taking a card leaves a gap in another arranged binder (decision 21).
- **Wording**: the Arrange hint uses the menu's words ("move, swap, remove or fill").
- The private canvas link is gone; the phone images in the repo are the wireframes.
- **Pictures** (decisions 24 to 31, pull request 5): one "Choose a picture" sheet, pictures that span pockets on
  one page. "Paste a link" from the first picture draft is dropped: it would break rules/core.md rule 3.

## Context

What binders do today (`app/binders.py`, `app/binder_pages.py`, `app/routes/binders.py`):

- A binder has a name, pockets a page (`binder_pages.LAYOUTS`: 4, 9 or 12) and an order that is always worked out
  (`binder_pages.SORTS`: set and number, Pokédex number, newest added, price, name). No card can be placed by hand.
- `binder_copies (inventory_id, binder_id, qty)` says how many copies of a stash line are in each binder; the rest
  of the line is Not in a binder. So each copy is already in exactly one binder, and two copies of one card can
  be in two binders. This stays.
- Pockets aren't stored: each copy takes the next pocket in the sorted list (`binder_pages.pockets`, `pages`).
- The binder list is sorted by name (`binders.all_for`).
- Moving between binders already works from the grid view's Select, the card page's copy lines and scan review
  (`binders.move`, `move_all`, `put_some`).
- Shared binders (`public_binder_pages.html`, `docs/specs/sharing.md`) show the owner's pages and order.
- Every copy added to the stash goes through `inventory.set_quantity`.
- The database is at step 28 (`app/db.py`, `LATEST = 28`).
- #80 (binder title and type) touches the same table and stays separate.

## Decisions

The model:

1. **Tap to pick, no dragging.** Drag and drop on a phone fights the sideways swipe that turns pages and needs a
   non-drag way anyway (WCAG 2.5.7). Set aside for good, on computers too.
2. **A pocket is empty, a card, a chase or a picture** (pictures in pull request 5). Pictures and chases stay
   where they are put; cards move around them.
3. **Being in a binder and having a pocket are two facts.** A card in a binder without a pocket is **Not placed
   yet**. It counts toward the binder's cards and value.
4. **Remove from pocket** empties the pocket: a card goes to Not placed yet, a chase pocket just empties. Taking a
   card out of the binder stays where it is today (card page, grid Select).
5. **A card that joins an arranged binder later** (scan review, bulk move, card page) goes to Not placed yet, never
   into a pocket by itself, so an arranged page never changes on its own.
6. **Each copy is in one binder.** Not in a binder counts as one, managed by the app. It gets no pockets and no
   Arrange; it stays a plain list with the grid view.
7. **Gaps stay.** Empty pockets in the middle are kept, like a real binder.

Arranging:

8. **Arrange** is a mode, switched on in the binder's header. Outside it a tap opens the card, as now. In it:
   - Tap a card pocket: Move or swap, Remove from pocket, Open card.
   - Tap a chase pocket: Move or swap, Remove from pocket.
   - Tap an empty pocket: Choose a card (Not placed yet first, then the rest of the stash), Scan a card (only
     with scanning on), Save it for a chase.
   - Holding a card, tap an empty pocket to place it, or a full one to choose **Swap them** or **Push the rest
     along**. You can turn pages while holding a card.
9. **Push the rest along** moves each later card one pocket, stopping at the next empty pocket. It skips over
   chase and picture pockets. With no empty pocket after, the last card goes to a new pocket after the last one
   (a new page if needed).
10. **Not placed yet** sits along the bottom of the screen while arranging (the tab bar hides). Tap one to pick it
    up. **Place all**: Fill the empty pockets (from page 1, around chases), Add after the last card, or Lay out.
11. **The first Arrange** of a binder asks: **Keep today's order** (every card takes the pocket it shows in now) or
    **Start with empty pages** (every card goes to Not placed yet). Either way the binder switches to **My order**.
12. **Undo**: one step for each move, remove, Place all, Lay out and section move, using the existing undo bar.
13. **Leaving My order** for an automatic order keeps the pockets saved. The binder settings say "Your arrangement
    is kept. Choose My order to see it again."
14. **Changing pockets a page** (9 to 12) keeps each pocket's number, so pages reflow. The settings warn first.

Pages and spreads:

15. **Page 1 is on the right** (most binders) or the left: one setting per binder, default right. Pages say which
    side they are and which sheet and spread ("Page 3 · right side · sheet 2 · spread 2 of 3"), with ring dots on
    the spine edge.
16. **Views:** Pages (one page at a time on a phone; two side by side from 820 px, as now), **Map** (every spread
    in small colour blocks, sections named, the middle of the binder marked) and Grid (Select lives there).
17. **Sections** are named page ranges in a binder. Up and down arrows move a section and its pages. A section's
    own order comes from Lay out, not a stored sort. "Start each section on a new spread" is off by default.

Lay out and chases:

18. **Lay out** fills pockets once, in an order: set and number, name, value (high first), oldest set first,
    newest set first (both by release date), Pokédex number, or date added (newest first, as today's "Newest added"). For the whole binder, only Not placed yet, or one section. Chase
    pockets stay put unless unticked. After that it's My order.
19. **A chase pocket** is grey with the app's star (`icon("star-on")`, `--chase`) and waits for one exact printing.
    Adding that printing to the stash Not in a binder fills it, skipping Not placed yet. A copy added straight into
    another binder leaves the chase pocket as it is. Saving a chase pocket also puts the card on the
    Chases list, once (changed 17 Dec, F3); they count toward neither cards nor value. The binder list shows "29 cards · 2 chases".

The binder list:

20. **Reorder** on the Binders list shows up and down arrows, then Done. New binders go to the end; existing ones
    keep today's name order. Not in a binder is always last.

Guided arrange (kept from the first draft):

21. From Arrange, **Arrange pocket by pocket** shows a small page with the current pocket ringed ("Row 1, right")
    and a search: Not placed yet first, then this binder's other pockets ("moves here"), then Not in a binder,
    then other binders. Picking places one copy and moves to the next pocket. Leave empty and Back. Where it
    stopped is saved per binder. A result from another arranged binder says "leaves a gap in Misty's binder".

Sharing and the household:

22. **Visitors** see the pages as laid out, chase pockets included (not tappable, so no card outside the binder can
    be opened), the spread sides, then "Also in this binder" for Not placed yet. The Chases list stays private.
23. **Both logins** see the same arrangement, sections and list order, like binders today.

Covers and picture pockets (pull request 5):

24. **One "Choose a picture" sheet**, opened from the binder settings' **Cover** and from an empty pocket's menu in
    Arrange, **Put a picture here**. Three tabs, the last used remembered per login:
    - **Cards** (default): search the stash, then the catalog. Uses the card picture the app already has; stored as
      a card reference, not a file.
    - **Pokémon art**: a Pokémon's sprite, shiny sprite or official artwork, from the PokéAPI sprites the themes
      already use. Fetched once through `sites.client()` and kept as a file, so it works offline.
    - **Your picture**: **Paste picture** (the clipboard; iPhone shows its own Paste bubble) or **Upload from
      Photos**. Both reach the server as an ordinary upload from the phone. There is no "Paste a link": the server
      would have to fetch a picture from a site that isn't a listed source (rules/core.md, rule 3).
25. **Find art on another site**: plain links that open in the browser, then "press and hold, Copy, come back,
    Paste picture". With a Pokémon chosen: PokéOS art search `https://www.pokeos.com/archive/art/search?q=<NAME>`
    and Pokémon Database `https://pokemondb.net/artwork/<name>`. Other sites get their home page only, no search.
    The app never reads these pages.
26. **Check before saving**: preview, crop to the cover or pocket shape, optional **Art by** and **Found on**.
    Found on is the link to where the art was found: filled in from the site link opened in the sheet, or pasted
    by hand. It is only stored and shown as a link, never fetched, and "Only use art you're allowed to share".
27. **A picture can span any block of pockets on one page**: 1 pocket, 2 wide, 2 tall, 2x2, a row or the whole
    page, never across the spine. Choose the size by tapping the block's far corner; cards inside go to Not placed
    yet (with Undo); chase pockets and other pictures stop the block. **Change size** later from the picture's menu.
28. **Changing pockets a page** turns any spanning picture back into one pocket, after a warning (a 2-wide block
    can't survive the reflow).
29. **Covers**: the Binders list shows each binder's cover (its picture, or a colour with the name); with no cover
    it stays as today (the most valuable card). Binder colour moves here from #80.
30. **Remove** a picture pocket or cover deletes its file when nothing else uses it.
31. **Visitors** see covers and picture pockets, each with its credit (Art by, and Found on as a link to where it
    was found) when filled in; nothing shows when both are empty. The share sheet's "never your photos" becomes
    "never your photos of your cards", with a note that pasted art shows with where it was found.
32. **Found on and Art by are kept with the picture** (its details), shown under it in the app and in exports.

## Screens

Phone width, 390 px. Frames for #59:

- **A · Pages and Arrange** (tappable): spread-aware page, Arrange, pocket menus, Not placed yet with Place all,
  chase pockets, first-Arrange choice, Undo. The Tweaks panel switches 4, 9 and 12 pockets and the page 1 side.
- **B · Whole binder map**: the Map view.
- **C · Guided arrange** (tappable).
- **D · Sections and setup**: the binder settings with page 1 side, sections and their arrows.
- **E · Lay out an existing binder** (tappable).

- **F · Choose a picture**: `f-picker.png` (the sheet, Your picture with the links, Check before saving).

Frames G to I belong to the split-out issues. Picture pockets spanning pockets still need a phone frame.

Phone images of frames A to E, in [docs/specs/wireframes/rearrange-binders/](../specs/wireframes/rearrange-binders/):

- `a-pages.png`: pages outside Arrange, with Not placed yet under them.
- `a-first-arrange.png`: the first Arrange's choice.
- `a-arrange.png`: Arrange, with Not placed yet along the bottom.
- `a-card-menu.png`, `a-chase-menu.png`, `a-empty-menu.png`: the pocket menus.
- `a-holding.png`, `a-swap-or-push.png`: holding a card, and placing it on a full pocket.
- `a-place-all.png`: Place all.
- `b-map.png`, `c-guided-arrange.png`, `d-sections.png`, `e-lay-out.png`: the other screens.

## Acceptance criteria

1. `docs/specs/binders.md` describes binders as they are before this work, then is updated with it.
2. A binder's first Arrange offers Keep today's order and Start with empty pages; both keep every card in the binder.
3. In Arrange, a card can be moved to an empty pocket, swapped with another card, or pushed along (stopping at the
   next empty pocket, skipping chases), on the same page or another one.
4. Remove from pocket puts a card under Not placed yet and empties a chase pocket.
5. A card added to an arranged binder later appears under Not placed yet, and no pocket changes.
6. Place all fills empty pockets from page 1 or adds after the last card.
7. Lay out fills pockets once in the chosen order, for the binder, Not placed yet or one section, leaving chase
   pockets where they are.
8. A chase pocket shows grey with a star and fills when its printing is added Not in a binder.
9. Undo reverses the last move, remove, Place all, Lay out or section move, and refuses if something changed since.
10. Pages show their side, sheet and spread, following the page 1 setting.
11. The Map view shows every spread, section names and the middle of the binder.
12. Sections can be added, renamed, removed and moved up or down with their pages.
13. The Binders list can be reordered; new binders go last; Not in a binder stays last.
14. Guided arrange places a copy per pocket, can leave a pocket empty or go back, and resumes where it stopped.
15. A shared binder shows the laid-out pages with chase pockets, and Not placed yet cards under them.
16. Switching to an automatic order and back to My order brings the arrangement back unchanged.
17. A binder's cover can be a card, Pokémon art, a pasted or uploaded picture; with none it shows as today.
18. A picture can fill a block of pockets on one page; cards in the way go to Not placed yet; it can be resized.
19. A pasted or uploaded picture is saved within the size limit; the server never fetches from the site it came from.
20. Removing a cover or picture pocket deletes the file when nothing else uses it; pictures are in Account's
    photo download, like card photos (nightly backups copy only the database; the maintainer's call, 17 Dec, F5).
21. A shared binder shows covers and picture pockets, with Art by and a Found on link when filled in, and no
    credit line when both are empty.

## Design for the build

### Data (database step 30 after #110 took 29, raises `LATEST`; the pull request gets a `Host:` line)

- `binders` gains `position INTEGER` (list order), `first_side TEXT NOT NULL DEFAULT 'right'`,
  `spread_sections INTEGER NOT NULL DEFAULT 0`, `arrange_at INTEGER` (guided arrange's next pocket) and
  `undo_pockets TEXT` (the pocket and section rows before the last change, plus a fingerprint of the rows after, JSON). The step fills `position` in today's name order.
- `binder_pockets (binder_id, pocket, inventory_id, card_id, variant)`, primary key `(binder_id, pocket)`. A card
  pocket has `inventory_id`; a chase pocket has `card_id` and `variant` and no `inventory_id`. `pocket` counts from 0
  across the binder (page = pocket // layout). One stash line with 2 copies in the binder can fill 2 pockets.
  Picture pockets are added in pull request 5.
- `binder_sections (id, binder_id, position, name, first_pocket, pockets)`: by pocket, so a change of pockets a
  page keeps each section on the same cards (pages are worked out from the layout).
- `sort = 'mine'` is My order. A binder with no pocket rows keeps working as now.
- `docs/concepts.md` gains Pocket, My order, Not placed yet, Chase pocket, Section, Spread.

### Rules in code

- **Not placed yet** = each line's `binder_copies.qty` minus its card pockets in that binder. Nothing is stored for it.
- `binders.tidy` and every copy that leaves a binder (`move`, `move_all`, deletes, the inventory trigger) drop
  pockets beyond the copies left, the latest pocket first. An arranged page then shows the gap.
- Moves, swaps, push along, remove, Place all and Lay out each run in one transaction and save `undo_pockets`
  first. Undo restores the snapshot only if the current rows still match the saved fingerprint.
- Chase fill is its own call, `binder_pockets.fill_chases(conn, collection_id, line_id, new_copies)`, made at the
  end of an add that leaves new copies Not in a binder (Find, the card page, import). Scan review calls it only
  for copies it didn't put in a binder. Changing a copy's condition or printing never calls it. With several
  waiting, the first binder on the list wins, then its first pocket (the maintainer's call, 17 Dec, F3).
- Moving a section renumbers the pockets of the pages involved in one transaction.
- Shared pages read the same rows; chase pockets render without a link.

### Routes (all `POST` under `/collection/binders/{id}`, htmx where the page already uses it)

`/arrange/start` (keep or empty), `/pockets/move` (from a pocket or a stash line, to a pocket; swap or push),
`/pockets/remove`, `/pockets/chase`, `/pockets/fill` (gaps or end), `/layout` (order, scope), `/undo`,
`/sections` and `/sections/{sid}/{rename|delete|up|down}`, `/arrange/next` (guided). The list: `POST
/collection/binders/{id}/up|down`.

## Pull requests

Four, in order, each with its spec and changelog lines. Each can ship alone.

1. **The spec.** `docs/specs/binders.md` from the current code. Docs only.
2. **Pockets and Arrange** (criteria 2 to 6, 9, 10, 15, 16): step 29, My order, Arrange with tap to pick, pocket
   menus, Not placed yet, Place all, push along, Undo, page sides, shared view.
3. **Lay out, sections, Map and list order** (criteria 7, 11 to 13).
4. **Chase pockets and guided arrange** (criteria 8, 14).
5. **Covers and picture pockets** (criteria 17 to 21), one pull request: its own database step, the picture sheet,
   spanning pockets, covers on the list and shared view.

If 1.2.0 can't wait for all five, 1 and 2 are a useful release alone.

### Pictures in the build (pull request 5)

- Database step after 29: `binder_pictures (id, collection_id, kind, card_id, file, art_by, found_on, created_at)`,
  kind `card` or `file`; `binders.cover_picture` (null = automatic) and `binders.colour`; `binder_pockets` gains
  `picture_id`, `cols` and `rows` (the block's size from its top-left pocket). Covered pockets are skipped by
  push along, Place all and Lay out.
- Files saved with the existing `handmade.save_photo` (size cap, re-saved as JPEG, never stored as sent) in the
  photos folder, so backups and photo export include them.
- New `app/binder_pictures.py`, routes under `/collection/binders/{id}/pictures`, the sheet as its own template,
  CSS and JS (`navigator.clipboard.read()` with a paste-event fallback). No new package.
- Tests: each source (card, Pokémon art, upload, paste), not an image and too big refused, span rules (one page, blocked by chase or picture, cards moved out, Undo), reflow warning, file
  deleted when unused, shared view credit.
- To check on phones: iPhone Home Screen app Paste bubble, Android clipboard permission, the picker still open
  after coming back from the browser.

## Files

- `app/schema.sql`, `app/db.py`: step 29.
- `app/binders.py`: list position, keeping pockets in step when copies leave.
- `app/binder_pages.py`: My order, pages from stored pockets with gaps, Not placed yet, sides and spreads.
- New `app/binder_pockets.py`: move, swap, push, remove, fill, lay out, undo, chase fill, sections.
- New `app/binder_arrange.py`: guided arrange's search and progress.
- `app/inventory.py`, `app/scans.py` and the add routes: call `binder_pockets.fill_chases` at the end of an add (not from `set_quantity`).
- `app/routes/binders.py`: the routes above. `app/routes/shared.py`: chase pockets and Also in this binder.
- Templates, each with its own CSS and JS file through `asset()`: `binder_pages.html`, `_binder_pages.html`,
  `_binder_head.html` (gear: page 1 side, sections, warnings), `collection_binders.html` (Reorder, chase count),
  new `binder_map.html`, new `binder_layout.html`, new `binder_arrange.html`, `public_binder_pages.html`.
- `app/static/js/binder-pages.js`: Arrange's taps, the sheets and the Not placed yet strip. No new package.
- `docs/specs/binders.md`, `docs/specs/sharing.md` (what visitors see), `docs/concepts.md`, `CHANGELOG.md`.
- New `tests/test_binder_pockets.py`, `tests/test_binder_arrange.py`; shared-view checks next to the sharing tests.

## Tests

No network, as always. One or more per criterion:

- Pockets: keep-order and empty starts; move to empty; swap; push stopping at a gap and skipping a chase; remove
  card and remove chase; Place all both ways; Lay out in each order and scope; Undo after each, and Undo refused
  after another change.
- Copies: a copy leaving the binder frees its pocket (latest first); a copy joining goes to Not placed yet;
  `tidy` keeps pockets within the copies held; one line with 2 copies fills 2 pockets.
- Chase: adding the printing Not in a binder fills the pocket; adding it into another binder doesn't; a chase
  pocket doesn't count toward cards or value.
- Sides: page 1 right and left give the right side, sheet and spread for pages 1 to 8.
- Sections: add, rename, delete, move up and down renumbers pockets; new-spread setting leaves the right page empty.
- List order: new binder last; up and down; Not in a binder last.
- Sort: automatic order and back keeps pockets; 9 to 12 keeps pocket numbers.
- Shared: chase pockets show without a link; a chase card's id isn't found; Not placed yet listed under the pages.
- Guided: places and advances, Leave empty, Back, resumes at `arrange_at`.
- Step 29 on a copy of a step 28 database: positions in name order, no pocket rows, every binder unchanged.

## Split out (new issues, drafted here for the maintainer to open)

- **Quick build a binder** (frames G, G2): a new binder from a choice (every card of one Pokémon, a whole set, one
  of each Pokémon, an artist, or empty), an order, and "cards I have" or "every card" (missing ones become chase
  pockets). A preview before it's made; copies in other binders: bring them or leave them; "Follow Pikachu on
  Chases" adds one Pokémon or artist chase, not one per card. Needs #59's pockets and chase pockets.
- **Scan into a binder** (frame H): scanning places each card in the next pocket, with Skip pocket. A copy already
  in this binder moves into the scanned pocket, its old pocket emptying (the maintainer's call, 17 Dec, F4); one Not in a binder moves without asking; when the only other copies are in other
  binders it asks "That copy" or "A new copy"; a card not in the stash is added. With copies in different
  conditions it takes the first and shows its condition with Change. A new copy is added the way scan review adds
  one. Needs #59's pockets; scanning must be on.

## Answered 16 Dec

1. Covers and picture pockets stay in #59 (pull request 5).
2. Covers and picture pockets are one pull request.
3. Shared binders show pasted pictures, with a note of where each was found (the Found on link, kept in the
   picture's details).
4. The credit shows only when filled in.

## Set aside

- Drag and drop (decision 1).
- Pictures across the spine: a block stays on one page (the maintainer, 16 Dec).
- Reading other sites for art, and "Paste a link" (a server fetch from an unlisted site): link-outs only.
- A stacked view of both pages on a phone: too tall to read a spread.
- Free grid sizes such as 4×4: the maintainer kept 4, 9 and 12.
- One binder per card for all its copies: per copy is what's wanted, and is how it works today.

## Notes

PR 2 (pockets and Arrange), built 16 Dec on `feature/binder-pockets`:

- Arrange is server-rendered: holding a card is `?hold=p<pocket>` or `l<line>` in the address, so every pocket
  is a submit button and Back works; one small script fills in the pocket menu. A full pocket comes back with
  `&ask=<pocket>` for Swap them or Push the rest along.
- Choose a card on an empty pocket searches the stash on the server (`collection.name_matches`), so other
  languages' names work as in Find.
- Two facing pages on a wide screen still pair pages 1 and 2 whichever side page 1 is on; the page labels are
  right. Left for PR 3 with the Map view, which needs the same spread maths.
- `tests/test_home_redesign.py` pinned `LATEST == 28` (#153 added no step); it now checks step 28 is still
  dexGRID's and lets later steps through.
- Phone screenshots of the built screens: `built-pages.png`, `built-pocket-menu.png`, `built-swap-or-push.png`
  in [docs/specs/wireframes/rearrange-binders/](../specs/wireframes/rearrange-binders/).

PR 3 (Lay out, sections, Map, list order), built 16 Dec on `feature/binder-layout`:

- Lay out has six orders, not seven: "newest set first" is what "Set and number" already does, so it's one choice.
- Sections are kept by pocket as planned; moving one swaps its block with the neighbour's and keeps the pages
  between them in place. Undo of a section move puts the sections back too.
- "Start each section on a new spread" (decision 17) isn't built: nothing in the criteria needs it. Ask before adding.
- Wide screens: with page 1 on the right, an "Inside cover" slot shows beside it from 820 px, so spreads pair 2-3, 4-5.
- `tests/test_app.py`'s reset now clears `binder_pockets` and `binder_sections` between tests.
- Phone screenshots: `built-map.png`, `built-layout.png`, `built-sections.png`; wide: `built-wide-spread.png`.

PR 4 (chase pockets, Arrange pocket by pocket), built 16 Dec on `feature/binder-chases`:

- Save it for a chase searches the cards the app already knows (local `cards`: stash, Chases, cards opened in
  Find), not the whole TCGdex catalog, so no new outside calls. A card never seen needs one visit in Find first;
  the sheet says so. Ask if the whole catalog is wanted.
- `fill_chases(conn, collection_id, card_id, variant)` is called after the card page's add, Find's add and a scan
  line left Not in a binder. Several pockets waiting: first binder on the list, then the first pocket (not
  "oldest chase", since pockets keep no date).
- Pocket by pocket on a full pocket swaps (the card there goes where the new one came from, or Not placed yet).
- Scan a card from an empty pocket (decision 8) isn't built: the scanner has no "put it in this pocket" hook yet.
- Visitors' chase pockets show the card's name and only web pictures (never a saved picture route for a card
  that isn't in the binder).
- Phone screenshots: `built-chase.png`, `built-guide.png`.

PR 5 (covers and picture pockets), built 16 Dec on `feature/binder-covers`:

- Database step 31 (renumbered from 30 when #110 took 29): `binder_pictures`, `binders.cover_picture` and `colour`, `binder_pockets.picture_id`, `cols`,
  `rows`. A picture's other pockets are stored too (with 0 and 0), so push along, Place all and Lay out step
  around them with no new rules.
- Size is picked from a list (one pocket, two wide, two tall, two by two, the row, the page), not by tapping the
  block's far corner: one form, no drag, works with a screen reader. Ask if the corner tap is still wanted.
- No crop step: a picture fills its block (cover-fit). Check before saving is a preview.
- Files go in the card photos folder (`handmade.FOLDER`), re-saved at most 1600 px; see-through art stays PNG.
  They're deleted once no pocket, cover or Undo uses them.
- Pokémon art comes from the same PokeAPI sprites repository the themes use (`sites.get`, so the queue applies);
  the sheet's previews load straight from GitHub in the browser.
- Binder colour (from #80) is nine colours or none, shown as a stripe on the Binders list. #80 itself isn't closed
  by this; check with the maintainer what's left there.
- Not in exports: Art by and Found on show in the app and on the shared link, but the CSV export is still copies
  only (decision 32 said exports too). Ask before adding columns.
- Phone screenshots: `built-picture-sheet.png`, `built-picture-pocket.png`.

Testing feedback, 17 Dec (the maintainer: "lots missing"; "Build all"), on `feature/binder-covers`:

- Paste picture: Safari often puts only a link on the clipboard for a picture copied from a web page. Paste now
  tries every type on the clipboard (and an `<img>` in copied page bits, decoded by hand since the page's
  `connect-src 'self'` blocks fetching `data:` and `blob:`); with only a link it opens the paste box and says to
  Save to Photos and upload. A link is never fetched (core rule 3).
- Binders tab redrawn as frame F: book covers two to a row, New binder tile, Not in a binder row below.
- Built what the notes above set aside: "Start each section on a new spread" (per binder, `spread_sections`,
  for sections added from then on: they start on the next left page), size by the far corner (any `CxR` block;
  Change size is its own page, `/pictures/size`), crop (drag and zoom in Check before saving; the server cuts to
  `crop=x,y,w,h` parts), Pictures and credits as its own CSV (the cards CSV stays cards only so it imports
  anywhere), chase search over the whole catalog (`index_cards`; the set is copied in on save, no download), and
  Scan a card (frame H) as `/collection/binders/{id}/scan`: its own scan batch, the state in `app_meta`
  (`binder_scan:<id>`), no database step.
- Also from the mockups: Place all > Lay out the whole binder; section rows with Edit and Add a section; Map
  summary, spread labels, grey cover and back, Sections and Lay out buttons; Lay out summary and "Lay out N
  cards"; pocket by pocket counter, note and where-tags; chase note in the menu; ring dots on the spine edge and
  the section's name on each page.
- Quick build (frames G and G2) stays split out, as planned.
- Screenshots: `built-overview.png`, `built-crop.png`, `built-map-2.png`, `built-scan.png`.

## Audit, 17 Dec

Audit of the whole pull request: https://claude.ai/artifact/XBC3nidcZTHb1Z2nPZphUA (23 items). The maintainer's calls:
- F3: chase pockets fill in Binders list order, then pocket order; saving a chase pocket also puts the card on
  Chases (once, `wants.add`); removing the pocket leaves it on Chases.
- F4: a scanned copy already in this binder moves into the scanned pocket (as built).
- F5: pictures stay out of nightly backups; criterion 20 reworded.
- "Build fixes and changes": B1-B7, F1, F2, R2-R5 and T1-T3, on this pull request.

## Round 2, 17 Dec

The maintainer reviewed the build against the plan and the round 2 wireframes. The findings and every call are in
[wireframes/rearrange-binders/round-2/findings.html](../specs/wireframes/rearrange-binders/round-2/findings.html);
the frames are the `.dc.html` files beside it (Claude design canvas files; `canvas.json` lays them out). Rows 1-11
are gaps against this plan; rows 12-30 change it. Plan changes, needing a go:

- Screens never scroll up and down; pockets shrink to fit (#23). One row of controls, Arrange in the header (#3).
- Edge arrows over the binder, no Page X of Y, Jump to section at the bottom (#17); section name as the headline,
  "Page 1" with a left or right icon (#18).
- Always one empty spread after the last card, arranging and browsing (#27, also fixes #19).
- Phone: One page | Spread switch, Spread side by side, remembered for each binder; sideways shows the spread
  (#29). 12 pockets are 4 across, 3 down (#24).
- One card picker (#14, #15, #16): art-first tiles (name and number, then set and quantity), English names, groups
  Not placed yet, Already in a pocket here, Not in a binder, In other binders. A card already in a pocket offers
  Move it here, Go to its pocket, Back. Pocket by pocket shows Not placed yet and Not in a binder, then "Search
  your entire stash".
- Settings: cover and color first, one Save; Order removed (#28, replaces decisions 11 and 13); every section starts
  on a new spread with no setting (#25); sections can sit on planned pages and be resized (#26).
- Covers: the picture fills the cover inside a border in the binder's color; the same on the inside and back cover;
  shared binders show a link icon; Reorder under the list (#12, #13).
- Colors as the app's other sheets use them (#21); the app says "color" (#30).
- Put a picture here gets its own review with the maintainer (#22, with #1, #5, #7).

### Round 2 review, 17 Dec

Design review of the round 2 plan; the maintainer took these in:

- **12 pockets and Spread (F1):** Spread shows both pages side by side only for 4 and 9 pockets. A 12-pocket binder
  shows Spread only with the phone turned sideways.
- **Smallest pocket (F2):** pockets shrink to fit, but never below 52 px wide. Below that, the Not placed yet strip
  folds into a "Not placed yet · N" button that opens the picker.
- **Order removed safely (F3):** a new database step saves each binder's current sorted order as its pockets, so no
  binder moves on upgrade. Raises `LATEST`; the pull request gets a `Host:` line.
- **Telling printings apart (F4):** art-only tiles carry a small set mark or card number in a corner, and every tile
  has the full name for screen readers.
- **Empty spread (F5):** only the binder's owner sees it; shared and guest views stop at the last card, and it is
  left out of the spread count.
- **Resizing a section (F6):** growing into another section is refused ("Page 5 is in Water"), as overlaps are
  today; it never pushes other sections along.
- **Planned sections (F7):** turning pages and Jump to section reach the last page of the last section or the empty
  spread, whichever comes later.

**Scope, 17 Dec:** the maintainer chose to build every agreed round 2 frame on #59 instead of splitting it out
(F13 dropped). #59 now takes rows 2-30 and F1-F7. Put a picture here (#22, with #5 and #7) stays a review with the
maintainer first and is not built here.

**Built, 17 Dec (round 2):** every agreed frame except Put a picture here. Two departures from the text above, for
the maintainer to confirm:

- **F3 without a database step** (confirmed by the maintainer). A binder still kept in an old order (Pokédex,
  newest, price, name) moves to My order the next time it's opened in any view: back to its arrangement when it has
  one (decided after review), else with each copy in the pocket it shows in today. No new step, `LATEST` stays 31, no
  `Host:` line. Not in a binder is always set and number.
- **Section edit is inline** in the gear (name, first page, pages) rather than its own screen; the frame's "Where it
  sits" mini map isn't built.

Also: One page | Spread is kept per login and binder in `user_prefs`; the Map draws the empty spread but leaves it out of its counts and the middle.
Tests: `test_binder_*`, `test_round17` updated; new tests for the picker and its confirm step, English names, the
list's shared icon, settings order, the empty spread, planned and resized sections, the phone Spread and 12 pockets,
the Map's type colors and an old order kept as pockets. Whole suite: all pass but the two Windows-only
`test_round15c` tests and the timing-sensitive `test_picture_search_queue…` (passes alone).

**Review, 17 Dec:** three fixes after a quick review, all agreed by the maintainer: the Order change now runs from Map
and Grid too; a kept arrangement comes back instead of being replaced; `?page=` can open the empty spread. "Where it
sits" stays out of #59 (follow-up only if missed). Put a picture here is reviewed after this pull request.

### Findings tracker, 17 Dec

Kept here so the record doesn't depend on the tracker sheet. "From": who raised it. Rows 31-38 are the round 2
review (F1-F7, F13).

| # | Finding | From | Outcome |
| --- | --- | --- | --- |
| 1 | Picture check shows before a picture is picked | assistant | Fixed (7424f6f) |
| 2 | Not placed yet strip covers Turn page; Place all beside the cards | assistant | Merged into 14, 17; built |
| 3 | Controls take two rows; Arrange not in the header | assistant | Built |
| 4 | Gear's Save in the middle; cover not first | assistant | Built |
| 5 | Your picture tab out of order, unstyled | assistant | Waits for the Put a picture here review |
| 6 | Map blocks all one color | assistant | Built (type colors) |
| 7 | Choose a picture's Cards tab starts empty | assistant | Waits for the Put a picture here review |
| 8 | Full strip shows outside Arrange | assistant | Merged into 14; built |
| 9 | Menu titles lost the pocket number; Lay out not a framed row | assistant | Built |
| 10 | Pocket by pocket: title cut off, no Done, placeholder cut off | assistant | Built; on a phone the title still shortens beside the header buttons |
| 11 | Lay out button under the tab bar | assistant | Built |
| 12 | Inside cover shows the binder's cover | maintainer | Built |
| 13 | Cover border in the binder's color | maintainer | Built |
| 14 | Not placed yet: bigger, art only, search | maintainer | Built |
| 15 | One card picker, filters as you type, grouped | maintainer | Built |
| 16 | English names on binder screens | maintainer | Built |
| 17 | Edge arrows; no Page X of Y; Jump to section | maintainer | Built |
| 18 | Section name as the page's headline | maintainer | Built |
| 19 | Wide screen lands on the wrong pair | maintainer | Fixed by 27; checked at 1024 px |
| 20 | Hint and holding bar push the page down | maintainer | Built (one slim line) |
| 21 | Theme colors harsh on binder screens | maintainer | Built (neutral rows, one accent) |
| 22 | Put a picture here layout confusing | maintainer | Review with the maintainer after this pull request |
| 23 | Pages never scroll up and down | maintainer | Built |
| 24 | 12 pockets 4 across, 3 down | maintainer | Built |
| 25 | Every section starts on a new spread | maintainer | Built |
| 26 | Plan sections on empty pages; resize them | maintainer | Built; edit is inline, no "Where it sits" map |
| 27 | Always one empty spread | maintainer | Built |
| 28 | Remove Order | maintainer | Built without a database step (see above) |
| 29 | Phone One page / Spread; sideways spread | maintainer | Built |
| 30 | Say "color" | maintainer | Built on binder screens |
| 31 | F1: 12 pockets too small side by side | assistant | Built (Spread only sideways) |
| 32 | F2: a smallest pocket | assistant | Built (52 px, strip folds) |
| 33 | F3: removing Order would move cards | assistant | Built without a database step |
| 34 | F4: art tiles can't tell printings apart | assistant | Built (number mark, full name for screen readers) |
| 35 | F5: empty spread on shared binders | assistant | Built (owner only, not counted) |
| 36 | F6: resizing into the next section | assistant | Built (refused) |
| 37 | F7: planned sections past the empty spread | assistant | Built |
| 38 | F13: split round 2 out of #59 | assistant | Dropped; built on #59 |

## Review, 18 Dec

A review of the round 2 commits found eight things, all fixed in one commit:

1. The edge arrows sat on the outer pockets and took their taps. The stage now keeps a gutter each side.
2. On a narrow screen the page took the screen's height while the pockets were limited by its width, leaving an
   empty band. `fit()` hands the spare height back. On a phone's Spread, pockets shrink to fit (no 52 px floor)
   instead of spilling past the page.
3. A section could start on page 999, so the binder drew about 1,000 pages (a 1 MB page). A section now starts no
   later than the empty spread after the last card or the other sections, and covers at most 100 pages.
4. CHANGELOG lines about sheet and spread labels and the old new-spread switch, and "colour".
5. The PR body (changed through the PC, no footer).
6. The picker showed the card number twice; the corner badge is gone from picker tiles.
7. The settings Save sits right under Page 1's side, inside its form, above Sections.
8. Round tags and review codes in code comments; the do-nothing `/sections/spread` route and the settings form's
   `sort` field (no page sent them) are removed.

## Round 3, 19 Dec

The maintainer's asks for the binder view, drawn as frames A to D in
[round-3/wireframe.png](../specs/wireframes/rearrange-binders/round-3/wireframe.png) and given a go on 19 Dec:

- No My Stash tabs (Cards, Binders, Sets, Chases, Spending) inside a binder, in any view.
- One row: count and value (no "in your order"), then Arrange, Find, Share and the gear. Arrange leaves the page
  header; while arranging it reads Done.
- Pages / Map / Grid and One page / Spread move to the top of the gear sheet. One page is the default.
- In Arrange, the hint or Holding line sits at the bottom, above Not placed yet.
- A card picked up from Not placed yet is outlined, lifted and marked Holding.

Kept as before: the tab bar still hides in Arrange, Find shows only on Pages, Grid keeps Select in the page
header, and Pages as is hidden on wide screens (they always show spreads). Built shots: `built-pages.png`,
`built-gear.png`, `built-holding.png` in the same folder.

### Round 3 testing, 22 Dec

The maintainer's notes from testing round 3 on the test copy, all built:

- The edge arrows stay at the screen's middle, so they don't move between taps.
- A tapped pocket, card or choice shows its spinner on top instead of pushing the picture or words down.
- Cards in other languages show their English name (pocket menu, Holding line, picker rows), when known.
- Pocket by pocket asks where to start: where you stopped, the first empty pocket, this page, or page 1.
- Not placed yet keeps its pictures one size and scrolls sideways.
- Sections: editing stays inside the sheet (no sideways scroll); From page and To page instead of a count;
  Add a section opens as a New section box with Cancel; a clash asks Take them in, Move the other section
  along (with Undo), or Change the pages; errors show in the sheet.
