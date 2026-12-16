# 59: Rearrange binders

**Issue:** [#59](https://github.com/mags-ob/dexSTASH/issues/59). The issue decides; this file explains.

Ready for the maintainer's go. Nothing here is built until then.

## Added 15 Dec

#59 started as "Write the binders spec". The maintainer asked for binder rearranging in the next release
(1.2.0), folded into #59 rather than a new issue, and picked all four parts: your own order, reordering the binder
list, moving cards between binders, and a guided arrange mode. The spec (`docs/specs/binders.md`) is still
written first, from the current code.

## Added 16 Dec: the design

Worked out with the maintainer on a phone-width canvas (Screens, below). Everything in Decisions was settled
there. Three ideas that came up are bigger than #59 and are drafted as new issues (Split out, below).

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
2. **A pocket is empty, a card or a chase.** Picture pockets come with the covers issue (Split out). Pictures and
   chases stay where they are put; cards move around them.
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
   chase pockets.
10. **Not placed yet** sits along the bottom of the screen while arranging (the tab bar hides). Tap one to pick it
    up. **Place all**: Fill the empty pockets (from page 1, around chases), Add after the last card, or Lay out.
11. **The first Arrange** of a binder asks: **Keep today's order** (every card takes the pocket it shows in now) or
    **Start with empty pages** (every card goes to Not placed yet). Either way the binder switches to **My order**.
12. **Undo**: one step for each move, remove, Place all and Lay out, using the existing undo bar.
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

18. **Lay out** fills pockets once, in an order: set and number, name, value (high first), oldest first, newest
    first, Pokédex number, or date added. For the whole binder, only Not placed yet, or one section. Chase
    pockets stay put unless unticked. After that it's My order.
19. **A chase pocket** is grey with the app's star (`icon("star-on")`, `--chase`) and waits for one exact printing.
    Adding that printing to the stash Not in a binder fills it, skipping Not placed yet. A copy added straight into
    another binder leaves the chase pocket as it is. Chase pockets live in the binder only and don't add to the
    Chases list; they count toward neither cards nor value. The binder list shows "29 cards · 2 chases".

The binder list:

20. **Reorder** on the Binders list shows up and down arrows, then Done. New binders go to the end; existing ones
    keep today's name order. Not in a binder is always last.

Guided arrange (kept from the first draft):

21. From Arrange, **Arrange pocket by pocket** shows a small page with the current pocket ringed ("Row 1, right")
    and a search: Not placed yet first, then this binder's other pockets ("moves here"), then Not in a binder,
    then other binders. Picking places one copy and moves to the next pocket. Leave empty and Back. Where it
    stopped is saved per binder.

Sharing and the household:

22. **Visitors** see the pages as laid out, chase pockets included (not tappable, so no card outside the binder can
    be opened), the spread sides, then "Also in this binder" for Not placed yet. The Chases list stays private.
23. **Both logins** see the same arrangement, sections and list order, like binders today.

## Screens

The canvas: <https://claude.ai/artifact/Q3DU57bzSDbh7odfivb7y1>, private until the maintainer shares it (the
issue's link must open for anyone). Phone width, 390 px. Frames for #59:

- **A · Pages and Arrange** (tappable): spread-aware page, Arrange, pocket menus, Not placed yet with Place all,
  chase pockets, first-Arrange choice, Undo. The Tweaks panel switches 4, 9 and 12 pockets and the page 1 side.
- **B · Whole binder map**: the Map view.
- **C · Guided arrange** (tappable).
- **D · Sections and setup**: the binder settings with page 1 side, sections and their arrows.
- **E · Lay out an existing binder** (tappable).

Frames F to I belong to the split-out issues.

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
9. Undo reverses the last move, remove, Place all or Lay out.
10. Pages show their side, sheet and spread, following the page 1 setting.
11. The Map view shows every spread, section names and the middle of the binder.
12. Sections can be added, renamed, removed and moved up or down with their pages.
13. The Binders list can be reordered; new binders go last; Not in a binder stays last.
14. Guided arrange places a copy per pocket, can leave a pocket empty or go back, and resumes where it stopped.
15. A shared binder shows the laid-out pages with chase pockets, and Not placed yet cards under them.
16. Switching to an automatic order and back to My order brings the arrangement back unchanged.

## Design for the build

### Data (database step 29, raises `LATEST`; the pull request gets a `Host:` line)

- `binders` gains `position INTEGER` (list order), `first_side TEXT NOT NULL DEFAULT 'right'`,
  `spread_sections INTEGER NOT NULL DEFAULT 0`, `arrange_at INTEGER` (guided arrange's next pocket) and
  `undo_pockets TEXT` (the pocket rows before the last change, JSON). The step fills `position` in today's name order.
- `binder_pockets (binder_id, pocket, inventory_id, card_id, variant)`, primary key `(binder_id, pocket)`. A card
  pocket has `inventory_id`; a chase pocket has `card_id` and `variant` and no `inventory_id`. `pocket` counts from 0
  across the binder (page = pocket // layout). One stash line with 2 copies in the binder can fill 2 pockets.
  Pictures join later as another kind of row (covers issue).
- `binder_sections (id, binder_id, position, name, first_page, pages)`.
- `sort = 'mine'` is My order. A binder with no pocket rows keeps working as now.
- `docs/concepts.md` gains Pocket, My order, Not placed yet, Chase pocket, Section, Spread.

### Rules in code

- **Not placed yet** = each line's `binder_copies.qty` minus its card pockets in that binder. Nothing is stored for it.
- `binders.tidy` and every copy that leaves a binder (`move`, `move_all`, deletes, the inventory trigger) drop
  pockets beyond the copies left, the latest pocket first. An arranged page then shows the gap.
- Moves, swaps, push along, remove, Place all and Lay out each run in one transaction and save `undo_pockets`
  first. Undo restores the snapshot only if nothing changed since (compare with the current rows).
- Chase fill: when `inventory.set_quantity` raises a line Not in a binder and an arranged binder has a chase pocket
  for that card and printing, the copy moves into that binder (`binder_copies`) and takes the pocket. The oldest
  chase pocket wins when there are several.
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

If 1.2.0 can't wait for all four, 1 and 2 are a useful release alone.

## Files

- `app/schema.sql`, `app/db.py`: step 29.
- `app/binders.py`: list position, keeping pockets in step when copies leave.
- `app/binder_pages.py`: My order, pages from stored pockets with gaps, Not placed yet, sides and spreads.
- New `app/binder_pockets.py`: move, swap, push, remove, fill, lay out, undo, chase fill, sections.
- New `app/binder_arrange.py`: guided arrange's search and progress.
- `app/inventory.py`: call the chase fill from `set_quantity`.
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
  in this binder is just noted; one Not in a binder moves without asking; when the only other copies are in other
  binders it asks "That copy" or "A new copy"; a card not in the stash is added. With copies in different
  conditions it takes the first and shows its condition with Change. A new copy is added the way scan review adds
  one. Needs #59's pockets; scanning must be on.
- **Binder covers and picture pockets** (frames F, I): the Binders list as large covers (photo, or a colour with
  the name), a cover photo and colour in settings, and picture pockets (Put a picture here; Remove deletes it).
  Pictures stay on the server, go in backups and exports, and have a size limit. Visitors see covers and picture
  pockets, so the share sheet's "never your photos" becomes "never your photos of your cards". Binder colour moves
  here from #80.

## Set aside

- Drag and drop (decision 1).
- A stacked view of both pages on a phone: too tall to read a spread.
- Free grid sizes such as 4×4: the maintainer kept 4, 9 and 12.
- One binder per card for all its copies: per copy is what's wanted, and is how it works today.
