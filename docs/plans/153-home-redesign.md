# 153: Redesign Home around the theme Pokémon and your cards

**Issue:** [#153](https://github.com/mags-ob/dexSTASH/issues/153). The issue decides; this file explains.

## Context

- Home today (`app/templates/home.html`, `app/static/css/home.css`, `app/routes/home.py`): a Pokémon tile in the
  theme's dark colour, a plain value card (value, change, card count, most valuable card) beside
  Today's movers, then Cards to review, Recently added and Chases that got cheaper as strips. The chrome is neutral;
  the theme gives one accent (base.css, "Round 25"). Since #150 (13 Dec) dexGRID has its own tab (Home, Find, raised
  Scan, dexGRID, My Stash) and Home shows nothing about dexGRID.
- On a phone the value card leads and the cards sit below the fold
  ([current phone](../specs/wireframes/home-redesign/current-phone.png),
  [current desktop](../specs/wireframes/home-redesign/current-desktop.png)).
- Theme roles come from the sprite in `app/themes.py` (`accent`, `second`, `dark`, `light`, `chip`, `pop`, light and
  dark sets) and reach CSS as `--accent`, `--c-dark`, `--c-second`, `--c-light`, `--c-chip`, `--c-pop`.
- Value history and its ranges live in `app/value.py` (`RANGES`, `RANGE_LABELS`: 1M, 3M, 1Y, All; default 3M) and
  are drawn by `_chart_svg.html` on the Value page.

## How we got here (13 Dec 2026)

The maintainer asked for a new look for Home that leads with the cards and keeps today's Pokémon with its fun fact
and a prominent Update prices button. Everything else was up for change.

- **Round 1** ([sheet](../specs/wireframes/home-redesign/rounds/round-1.png)): Booster Pull (newest cards fanned
  like an opened pack), Playmat (newest card as the active slot, chases face down), One Card a Screen (a full-screen
  card feed), and the usual tracker layout. An earlier round (4 Dec) had already tried a set checklist, a binder
  sheet and a dark card wall, so those were left out.
- **Maintainer's steer:** keep the usual layout, but make it follow the app's Pokémon themes, and be bolder.
- **Round 2** ([sheet](../specs/wireframes/home-redesign/rounds/round-2.png)): Split-Flap Board, Character Goods
  Catalogue, Pixel Specimen, and the usual layout on the theme. **Chosen: the usual layout on the theme.**
- **Polish bar:** Apple Wallet and Health (maintainer, confirmed 13 Dec).
- **Answers, 13 Dec (after #150 merged):** no dexGRID tile on Home (it has its own tab); mockups use today's tab bar;
  the themed top bar is on Home only for now.

The sketch files for both rounds are in [rounds/](../specs/wireframes/home-redesign/rounds/) (open in a browser,
390px wide).

## Design

**Idea:** a familiar collection-value screen (value, chart, cards), painted in the login's theme Pokémon instead of
grey chrome with one accent. The theme owns the header; the card pictures are the only other strong colour.

Mockups: [phone](../specs/wireframes/home-redesign/proposed-phone.png),
[desktop](../specs/wireframes/home-redesign/proposed-desktop.png),
[phone, dark, Bulbasaur](../specs/wireframes/home-redesign/proposed-phone-dark.png),
[desktop, dark](../specs/wireframes/home-redesign/proposed-desktop-dark.png),
[states](../specs/wireframes/home-redesign/proposed-states.png) (first run, no cards, release notice, updating).
The working mockup is [mockup.html](../specs/wireframes/home-redesign/mockup.html); its query string switches the
theme, dark mode and state (`?theme=bulbasaur&mode=dark`, `?state=first|empty|notes|updating`).

### Phone, top to bottom

1. **Header**, filled with the theme's dark colour (`--c-dark`), rounded at the bottom: the name and the account
   initial; today's Pokémon (sprite, number, fun fact; taps through to its set as now); the value with the estimated
   part under it; the change since the last update and the card count; **Update prices** as a pill in the theme's
   second colour; the value chart in the second colour with the range buttons; "Prices updated ...".
2. The release notice and Getting started, when they show, as white rounded groups.
3. Two tiles on the theme's light colour: the **most valuable card** and the **top cheaper chase**.
4. **Recently added**: a 3-column grid of card pictures with name, price and who added it; 6 cards.
5. **Chases that got cheaper**, **Today's movers** (Up and Down switch, as now) and **Cards to review**, each as a
   grouped list on the page ground: picture, name, set and number, then the figure on the right.
6. No cards: the header keeps the Pokémon; the value, chart and lists give way to one panel with Find, Scan (when
   scanning is on) and Import from CSV.

### Wide screens (900px and up)

- The tabs (Home, Find, Scan, dexGRID, My Stash) sit in the themed top bar on Home; Update prices sits there too, as
  today. Other pages keep today's top bar.
- The header splits: value and chart on the left; the most valuable card and the top cheaper chase as tiles on the
  right.
- The body splits into two columns: Recently added (4 across, 8 cards) and Chases that got cheaper on the left;
  Today's movers and Cards to review on the right.

### Style

- **Colour:** only theme roles plus the existing neutrals and state colours. Header `--c-dark` with `--on-dark` text
  and a tint of it for secondary text; Update prices, chart line and the account initial in `--c-second`; tiles in
  `--c-light`, links and the active tab in `--accent`. Up is green,
  down red; a cheaper chase stays green (good news), as now. Dark mode uses the theme's dark set.
- **Type:** Nunito, as now. Value 42px (56px wide) weight 900; section titles 20px weight 900; rows 15px; secondary
  13px. Figures use tabular numbers.
- **Shape:** sections are white rounded groups (18px) with a soft shadow in light mode and a hairline in dark; rows
  split by hairlines; header rounded 28px at the bottom (36px wide).
- **Motion:** only what's there now (the Update prices spinner, which stops for reduced motion) plus a small press
  on tiles and buttons.
- **Icons:** the app's own icon set; no emoji or text glyphs for icons.

### Considered and set aside

- The other options in rounds 1 and 2 (see above), and keeping the neutral chrome with one accent.
- A 1W chart button: dropped to match the Value page's ranges.
- A dexGRID tile on Home: first left off (own tab since #150), then brought back on 14 Dec (see Built).
- The themed top bar on every page: Home only for now.

## Files (expected)

- `app/templates/home.html`: new header and section order; the chart through `_chart_svg.html`.
- `app/static/css/home.css`: the new layout and theme use.
- `app/routes/home.py`: pass the chart data (from `app/value.py`) and the range.
- `app/static/css/base.css` or `home.css`: the themed top bar on Home only.
- Tests next to the existing Home tests.

## Open questions (maintainer)

None. Answered 13 Dec (see How we got here).

## Notes

- Movers, the chart, the estimated amount and the "1.1.0" notice in the mockups are made-up demo figures; the demo
  data has no price history. Card pictures are the demo set's drawn stand-ins.
- The two Pokémon colour sets in the mockup are hand-picked examples; the app works them out from the sprite.

## Built (13 Dec 2026)

- `home.html`, `home.css` rewritten; `routes/home.py` passes the chart (`value.series`, `?range=`, same keys as the
  Value page) and draws it through `_chart_svg.html`. `home.recently_added` adds the added printing's price.
- The themed top bar uses `body:has(.home-field)` in `home.css`, so other pages keep theirs; no change to `base.css`.
- Wide layout starts at the app's 820px breakpoint (the plan said 900px) to match the top bar and tab bar.
- With no cards, Update prices stays in the header on a phone (it also updates chase prices).
- Cards to review moved from above Recently added to the end, as the mockup shows; `test_round24` updated.
- Tests: `tests/test_home_redesign.py`, one or more per criterion. Screenshots: `built-*.png` beside the mockups
  (demo data with made-up price history).
- 14 Dec, maintainer's pick after testing: the dexGRID tile is back (today's squares and streak, from
  `grid.tab_squares` and `grid.stats`; hidden when dexGRID is off). Phone: three tiles, the last taking the row.
- 14 Dec, maintainer: Today's movers above Recently added. On a phone the columns flatten (`display:contents`)
  and movers takes `order:-1`; a wide screen keeps movers at the top of the right column.
