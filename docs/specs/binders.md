# Binders

## Purpose

Let the household match the stash to its real binders and boxes: say which copies are in which binder, and
flip through a binder's pages the way they look on the shelf.

## Behaviour

### The Binders list

1. My Stash › Binders lists every binder by name (A to Z), each with its cover, card count and value, then
   Not in a binder last. A shared binder shows "Shared".
2. A binder's cover is its most valuable card (the first card when none has a price). Nothing is stored for it.
3. "+ New binder" makes a binder from a name of up to 40 characters (spaces tidied). Two binders can't share a
   name (any case). A new binder opens straight away.
4. With no binders yet, the list says to make one for each real binder or box, and that new cards start Not in
   a binder.
5. Binders belong to the collection, so every login in the household sees and changes the same ones.

### Which copies are in a binder

6. Every copy is in one binder or Not in a binder. Two copies of one card can be in two binders.
7. Nothing about a copy changes when it moves: Sets, value, Spending, Home and the import count every copy
   the same, wherever it is.
8. Copies move between binders from:
   - a binder's grid view and My Stash: Select, then To binder (an existing or a new binder). Inside a
     binder only the copies in it move; elsewhere every copy of the picked lines moves.
   - Select, then Remove, inside a binder: "Only take them out of" the binder puts the copies Not in a binder.
   - the card page's copy line: some or all copies of one line, to a binder or Not in a binder.
   - scan review: each scan's binder, where the copies just added are taken from Not in a binder.
   - the card page's edit sheet: a copy whose condition or printing changes keeps its binder, unless another is
     chosen.
9. When a line has fewer copies than its binders hold (copies removed, an import with fewer), copies come out
   of Not in a binder first, then out of the binder holding the most.
10. A copy deleted from the stash leaves its binders.

### A binder's pages

11. A binder opens in Pages (the default) or Grid; each login's last choice is remembered.
12. Pages: one copy a pocket, 4, 9 or 12 pockets a page, in the binder's order. After the last card the last
    page shows empty sleeves; an empty binder shows one page of them. Swipe or Turn page; the page is kept in
    the address. From 820 px wide two pages show side by side, like an open binder.
13. The order is always worked out: set and number (newest set first, the default), Pokédex number, newest
    added, price (high first) or name. No card can be placed by hand.
14. Tapping a pocket opens the card.
15. Find (the magnifier) looks for a card by name or number, in any language the app knows, and opens the page
    it's on with that pocket ringed, or says no card matched.
16. The header shows the binder's count, value and order, the Pages and Grid switch, Share (real binders) and
    the gear.
17. Grid: My Stash' grid for just this binder's copies, with search, Filter, sort and Select.

### The gear

18. Name (real binders), pockets a page and order, then Save. A name already used is refused with a message.
19. Download this binder as CSV, in dexSTASH's own columns or Collectr's, with the copies in it.
20. Delete binder (real binders), after a confirm: its cards stay in the stash, Not in a binder, and its shared
    link and codes go.

### Not in a binder

21. Not in a binder works like a binder for viewing (pages, grid, pockets a page, order, download), but can't be
    renamed, deleted or shared. Its pockets a page and order are kept for the collection.

## Rules and limits

- The inventory table is never changed by a binder: `binder_copies` says how many copies of a line are in each
  binder, and the rest are Not in a binder.
- Every binder change belongs to the binder's collection; a binder id from another collection isn't found.
- Pockets aren't stored: a copy's pocket comes from the order each time a page is shown.

## Interfaces

- Pages: `/collection/binders` (list, `POST` makes one), `/collection/binders/{id}` (`none` is Not in a
  binder; `?view=pages|grid`, `?page=`, `?find=`), `POST .../settings`, `.../rename`, `.../delete`,
  `GET .../export.csv` (`?format=collectr`). Moving: `POST /collection/bulk` (`action=binder` or `remove`),
  `POST /cards/{card_id}/binder`, the card edit sheet, scan review.
- Code: `app/binders.py` (which copies are where), `app/binder_pages.py` (layout, order, pages),
  `app/routes/binders.py`, `app/routes/collection.py` (bulk, CSV), `app/export.py`.
- Tables: `binders` (name, layout, sort, share fields), `binder_copies` (inventory_id, binder_id, qty);
  `app_meta` `loose_binder:<collection>` for Not in a binder's layout and order; `user_prefs` `binder_view`.
- Templates: `collection_binders.html`, `binder_pages.html`, `_binder_head.html`, `_binder_pages.html`.
- Related specs: [my-stash.md](my-stash.md) (the stash-wide list and Select), [sharing.md](sharing.md)
  (Share, codes and what visitors see), [scanning.md](scanning.md) (scan review's binder).

## Open questions

- Rearranging binders (your own pocket order, sections, chase pockets, covers and picture pockets) is planned in
  #59: [docs/plans/59-rearrange-binders.md](../plans/59-rearrange-binders.md).
