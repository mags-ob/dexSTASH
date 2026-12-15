# 59: Rearrange binders

**Issue:** [#59](https://github.com/mags-ob/dexSTASH/issues/59). The issue decides; this file explains.

Draft for review. Nothing here is decided until the maintainer says go. No wireframes yet (asked for later).

## Added 15 Dec

#59 started as "Write the binders spec". The maintainer asked for binder rearranging in the next release
(1.2.0), folded into #59 rather than a new issue. She picked all of it:

1. Put cards in the pocket and page you want (your own order).
2. Reorder the binder list.
3. Move cards between binders.
4. A guided "arrange" mode: page by page, search for a card and place it in the next pocket.

The spec (`docs/specs/binders.md`) is still written first, from the current code, as #59 first asked.

## Context

What binders do today (`app/binders.py`, `app/binder_pages.py`, `app/routes/binders.py`):

- A binder has a name, pockets a page (4, 9 or 12) and an order. The order is always worked out: set and
  number, Pokédex number, newest added, price, or name (`binder_pages.SORTS`). There is no way to place a card
  by hand. The module docstring says "Binder pages, pockets and card order are tabled for later": this is later.
- Which binder a copy is in lives in `binder_copies` (line, binder, how many). Copies not listed are
  Not in a binder. Pockets are not stored: each copy takes the next pocket in the sorted list.
- The binder list (My Stash > Binders) is sorted by name. It can't be reordered.
- Moving between binders already works in three places: bulk select in a binder's grid view ("Move to binder"),
  the card page's copy lines, and scan review. It does not work from the pages view.
- Shared binders (`public_binder_pages.html`) show the same pages to visitors, so a hand-made order shows there too.
- Related: #80 (binder title and type) touches the same table. Keep it separate unless the maintainer folds it in.

## Design (first pass)

### 1. Your own order ("My order")

- Add "My order" to the binder's order choices, next to the automatic ones. The others stay as they are.
- Store a pocket for each copy: a new table, say `binder_pockets (binder_id, pocket, inventory_id)`, one row per
  copy, `pocket` counted from 0 across the whole binder (page = pocket // layout). Empty pockets are just
  pockets with no row, so gaps are allowed, like a real binder.
- Switching to My order the first time fills the pockets in the binder's current order, so nothing jumps.
- A copy that comes into the binder later (scan review, bulk move, card page) goes into the first empty
  pocket after the last filled one, so it never lands in the middle of a page someone arranged.
- A copy that leaves the binder (moved, removed, `binders.tidy` trimming) frees its pocket. The rest stay put.
- Changing pockets a page (9 to 12) keeps the pocket numbers, so pages reflow. Worth a warning line in the gear.
- Moving a card in the pages view: tap a pocket, then "Move", then tap the pocket to put it in. If that pocket
  is full the two cards swap. Drag and drop on a phone is fiddly and needs more JavaScript; tap to pick and tap
  to place is the first choice (set aside: drag and drop, maybe later on big screens).
- "Insert and push along" (shift every later card by one) is useful for a real binder. Offered as a second
  choice when the target pocket is full: Swap, or Push the rest along.

### 2. Reorder the binder list

- New `position` column on `binders`. The list shows binders by position, Not in a binder always last.
- An "Arrange" button on the list shows up and down arrows on each row (no drag), then Done.
- New binders go to the end. Existing binders keep today's name order when the step runs.

### 3. Move cards between binders

- Keep the existing bulk move in the grid view and the card page.
- Add it to the pages view: tap a pocket, then "Move to binder", pick the binder (and how many copies when
  there's more than one). Uses `binders.move`, so the copy is placed by the rule in 1.
- In arrange mode (4), a card found in another binder can be pulled over in the same step.

### 4. Guided arrange mode

For setting up the app to match a real binder, or planning one:

- Start from the binder's gear or pages view: "Arrange this binder". It switches the binder to My order.
- It walks pocket by pocket, page by page: shows the page with the current pocket highlighted and a search box
  ("What's in pocket 3 on page 2?").
- Search looks in this binder first, then Not in a binder, then other binders (each result says where it is).
  Picking one places one copy in that pocket and moves to the next pocket.
- "Leave empty" skips a pocket (an empty sleeve). "Back" goes to the last pocket. "Done" ends it any time.
- The cards not placed yet stay listed under the page ("Still to place: 14"), and Done asks whether to put them
  after the last placed card or leave them where they were.
- Where it stopped is saved per binder, so it can be picked up later.
- Search reuses Find's matching for the stash (`collection.name_matches`, other-language names) and the set and
  number shortcut. Only cards already in the stash; adding a new card from here is out of scope for now.

## Files (likely)

- `app/schema.sql` and `app/db.py`: new step 29 (`binder_pockets`, `binders.position`, arrange progress),
  raises `LATEST`. Pull request gets a `Host:` line.
- `app/binders.py`: positions, list order, keep pockets in step when copies move.
- `app/binder_pages.py`: "mine" order, pages from stored pockets with gaps, move and swap.
- New `app/binder_arrange.py`: the guided mode's state and search.
- `app/routes/binders.py`: move, swap, list order, arrange routes.
- Templates and one CSS/JS file each: `binder_pages.html`, `_binder_pages.html`, `collection_binders.html`,
  new `binder_arrange.html`. Shared view reads the same pockets.
- `docs/specs/binders.md` (new), `docs/concepts.md` (Pocket, My order), `CHANGELOG.md`.
- Tests in `tests/` next to the binder tests.

## Steps

1. Write `docs/specs/binders.md` from the current code (the original #59).
2. Wireframes at phone width for each screen (when asked).
3. Database step and pocket storage, with the "nothing jumps" fill.
4. My order in the pages view: move, swap, push along.
5. Binder list order.
6. Move to binder from the pages view.
7. Guided arrange mode.
8. Spec, concepts, changelog; full test suite and ruff.

Steps 3 to 7 could split into two pull requests (1 to 3 first, then arrange mode) if the release needs it.

## Open questions

1. Gaps: should My order keep empty pockets in the middle (like a real binder), or always close them up?
2. When the target pocket is full, which is the default: swap the two cards, or push the rest along?
3. Arrange mode search: this binder only, or the whole stash (pulling cards from other binders)?
4. Does a card's own order matter in Not in a binder too, or only in real binders?
5. Should the binder list order be shared by both logins (like binders are), or each login's own?
6. Do shared-binder visitors see My order (suggested yes, it's the binder as it really is)?
7. Fold #80 (binder type, such as Trade) into this, or keep it separate?
