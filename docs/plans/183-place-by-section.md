# Place a binder's cards one by one by section

Issue: [#183](https://github.com/mags-ob/dexSTASH/issues/183)

## Context

- Binders, Arrange, Not placed yet, chase pockets and sections came in #59
  ([59-rearrange-binders.md](59-rearrange-binders.md), spec
  [binders.md](../specs/binders.md) rules 22 to 37).
- #177 (in PR 181) adds a Sections screen: tap pages on a map to add, grow,
  rename, reorder and remove sections. This issue comes after it.
- #182 (Define) would let a section hold any pages. If it lands first, the
  full-section rule here changes (open question 5 on the issue).
- Today a card gets out of Not placed yet by Arrange (tap it in the strip, tap
  a pocket), Place all (fill empty pockets, add after the last card, Lay out)
  or Pocket by pocket (pocket first, then the card).

## Design

Card first, then section: the opposite of Pocket by pocket. One card on
screen, a fixed grid of section buttons at the bottom, each saying where the
card would go. Selecting is always a tap; nothing drags or swipes.

Decided on 23 Dec 2026, from the prototype review:

- Only this binder's Not placed yet cards are placed. Getting a card into a
  binder stays as it is (scan, Select, the card page).
- A tap puts the card's copies in the section's next empty pockets, in page
  order, stepping over chase pockets. Section keeps its concepts.md meaning.
- A full section gets a new sheet (two pages) at its end; the pages and
  sections after it move along two, cards included, as "Move the other
  section along" does today.
- Lay out still re-sorts the binder when wanted.
- The whole prototype is in scope (24 Dec): Sections view, Place them, Move a
  card, Edit sections.
- Sections is a fourth choice in Show (Pages, Sections, Map, Grid), remembered
  per login like the others (24 Dec).
- One page for sections: Edit sections, Make a section and the gear's Sections
  row open #177's Sections screen. The prototype's own Edit sections screen
  is dropped (24 Dec).

Fitted to main when the wireframe was updated (24 Dec), not separately
decided: no tab bar inside a binder and main's one header row; outside
Arrange a tap on a pocket still opens the card, so Move a card lives in
Arrange's pocket menu (Move to a section and Out of this binder join Move or
swap, Remove from pocket and Open card); tapping a section opens its first
page, as Jump to section does.

Set aside, at the maintainer's review: section rules and suggestions, "sort
the rest", plans from a set or Pokédex run, gap pockets, a moves list, index
tabs, a sorting tray, swipe-to-sort and dragging.

## Files

Open question 3 (the way in from "Place them" and Place all) may add to this.

- `app/binder_pockets.py`: a section's next empty pockets (chase pockets
  skipped); placing a card's copies there as one change with one Undo; a full
  section grows by one sheet through `_make_room`.
- `app/routes/binders.py`: GET and POST `/collection/binders/{id}/place`;
  `view=sections`; Move to a section and Out of this binder from a pocket.
- `app/templates/binder_place.html`, with `app/static/css/binder-place.css`
  and `app/static/js/binder-place.js` (keys 1 to 9, N, S, Z), linked through
  `asset()`.
- A template for the Sections view; `_binder_head.html` (Sections in Show);
  Arrange's pocket menu in `binder_pages.html`. #177's
  `binder_sections.html` is used as it is.
- `docs/specs/binders.md`, `CHANGELOG.md`, `tests/routes.txt`, the
  architecture diagrams.

## Steps

1. Next empty pockets in a section, and the full-section sheet, with tests.
2. Place them page: one card, section buttons, Skip, Undo, New section, Done.
3. Sections view in Show, and the way in from "Place them".
4. Move to a section and Out of this binder in Arrange's pocket menu.
5. Edit sections and Make a section open #177's screen.
6. Spec, changelog, routes, diagrams; screenshots at 390 px.

## Tests

`tests/test_binder_place.py`, one or more per criterion:

- next empty pocket: page order, chase pockets skipped, two copies side by side
- full section: two pages added at its end, later sections and cards move
  along two, Undo puts them back
- New section while placing: starts on a new sheet after the last page, card
  goes in
- Skip leaves the card Not placed yet; Done lists the pages cards went to
- no sections: Place them uses the binder's next empty pocket
- Move to a section: this copy or all, Undo; Out of this binder, Undo
- Sections in Show: listed, remembered per login; Edit sections links to the
  Sections screen
- three columns past 5 sections (template check)

## Wireframe

12 frames at 390 px in
[docs/specs/wireframes/place-by-section/](../specs/wireframes/place-by-section/),
with `prototype.html`, the clickable version they were taken from:

1. The binder, by section
2. Sections is a fourth view (gear sheet)
3. One card at a time
4. It says where it went
5. A section you don't have yet
6. A binder with many sections
7. Done ends on your pages
8. A section's pages (Arrange)
9. Move a card, or one copy (pocket menu)
10. Edit sections is the Sections screen (#177)
11. No sections yet
12. Every card placed
