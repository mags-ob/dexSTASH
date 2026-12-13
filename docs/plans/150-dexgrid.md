# 150: dexGRID, a daily Pokémon grid puzzle

**Issue:** [#150](https://github.com/mags-ob/dexSTASH/issues/150). The issue decides; this file explains.

## Context

- Decided with the maintainer (12 Dec): one daily grid, the same for every login; each login plays alone with its
  own streak and stats and sees who else finished today; answers are **Pokémon**, not cards; unlimited guesses;
  on by default with a setting to turn it off; name **dexGRID**.
- The design, look and rules are our own. Nothing is taken from any other grid game.
- Builds on what's already here: PokéAPI's species files (`app/pokeapi.py`: types, generation, evolution lines,
  colours, legendary and mythical), the shared daily pick pattern (`daily_pokemon`, Home's fun fact), the Pokémon
  name search (`app/names.py`) and the local card catalog (`catalog.index_cards.dex_ids`).
- No new outside source and no new download.

## Design

**Rules** (each row and column gets one). First set, all from PokéAPI's files:

- Type (18), generation (1 to 9), Doesn't evolve, First stage, Final stage, Legendary or Mythical, Two types,
  Pokédex colour (10).
- Two rules of the same kind that can't overlap (two generations) are never paired in one row and column.

**The day's grid.** Made the first time anyone opens dexGRID that day (day in the app's time zone), seeded by the
date, and saved, so every login gets the same grid. A grid is kept only if every square has at least 3 answers;
otherwise it draws again.

**Answering.** The pick sheet searches Pokémon names in any language the names list holds. A pick is checked
against both rules; a wrong pick says which rule it missed. Wrong guesses count in stats but cost nothing. Each
Pokémon once per grid.

**Points (decided: obscure for the square + new to you).**

- Rank every Pokémon that fits the square by how many cards it has in the local catalog (all languages), most
  cards first. A pick's base points grow with how far down that list it is: the most-printed answer scores 10,
  the least-printed 100, evenly in between.
- +20 when this login has never used that Pokémon in an earlier grid.
- A square with one answer scores 100. With the catalog not built yet, every pick scores 50 (plus the bonus), and
  the page says why.
- Exact numbers can be tuned in Build; the order (rarer scores more) is the rule.

**Streak and stats** (per login): days solved in a row, best streak, grids played, solved, average points,
guesses. "Solved" means all 9 squares filled that day. A day with no visit breaks the streak.

**Who finished.** Today's panel lists other logins of the same server with their points once they've solved,
"not yet" otherwise. Never their answers.

**Setting.** "dexGRID" switch in Account (admins only), on by default. Off hides the tab and the page
(404 to a typed link); saved results are kept.

Set aside: a shared count of players' picks (too few players on one server); card answers (maintainer chose
Pokémon); catch rate (overlaps the legendary rule).

## Files

- `app/grid.py` (new): rules, making the day's grid, checking a pick, points, stats.
- `app/routes/grid.py` (new), `app/templates/grid.html` + `_grid_pick.html`, `app/static/css/grid.css`,
  `app/static/js/grid.js` (only if htmx can't do the sheet).
- `app/routes/home.py`, `home.html`: the tile. `app/routes/account.py`, account template: the switch.
- `app/db.py`: step 28 adds `grid_days` (day, rules), `grid_answers` (user, day, square, dex id, points, new),
  `grid_plays` (user, day, guesses, solved at, points). The switch is `app_meta` key `dexgrid`. Steps 24 to 27 are
  the combined pull request's (#149), so this one must merge after it; if #149 adds more steps, renumber this one
  to follow them.
- `docs/specs/dexgrid.md` (new), `docs/specs/overview.md`, `docs/concepts.md` (dexGRID, Rule, Square, Streak),
  `docs/product.md` (a new "Could" outcome), `CHANGELOG.md`.

## Tests

`tests/test_grid.py`: same grid for two logins on one day and a new one the next (AC1, AC2); every square has
3+ answers (AC4); only stored data is read, no network (AC3, AC11); wrong pick names the missed rule (AC6);
points order and new-to-you bonus (AC7); streak, best and played across days (AC8); who finished shows points
not answers (AC9); switch off hides tile and page (AC10).

## Wireframe

[Phone width](../specs/wireframes/dexgrid/proposed.png): Home tile, today's grid, the pick sheet, solved with
stats and the switch.

## Notes

- Built 12 Dec. Home's PokéDoku link was removed at the maintainer's ask (thread, 12 Dec) and the tile took its
  place; `tests/test_round24.py` now checks the link is gone.
- Checked against PokéAPI's real files: 1025 Pokémon, 42 rules, a grid is found in well under a second.

## Amendment, 13 Dec (items 13 to 19 on the issue)

From the maintainer's test of the first build. Agreed mockup: [amendment-13dec.png](../specs/wireframes/dexgrid/amendment-13dec.png).

- Own tab: Home, Find, Scan, dexGRID, My Stash (`base.html`). Scan is a raised circle above the bar's straight
  top line (`base.css`, `.scan-tab`, `.scan-fab`). The dexGRID icon is a 3×3 SVG drawn in `base.html`
  (`grid_icon`), filled from `grid.tab_squares` through the `dexgrid_tab` global in `web.py`; it's hidden when
  dexGRID is off. iPad and PC: the same icon in the top bar pill.
- Home tile removed (`home.html`, `routes/home.py`, `home.css`, `routes/grid.home_tile`).
- Page: grid first; streak pill (line flame icon, number, tick or "N more"); points line; month calendar
  (`grid.month`); stats (streak, best, average); who finished. The app uses line icons, not emoji, so the
  mockup's 🔥 is a line flame (`icons.py`).
- Streak day = `STREAK_SQUARES` (3) answers that day, counted from `grid_answers`; `stats` adds `safe` and `need`.
- Remove: `POST /grid/remove` → `grid.remove`, which deletes the answer, recomputes the day's points and clears
  `solved_at`. Filled squares open the `#dg-remove` sheet instead of linking to the Pokémon page; the sheet links
  there instead.
- Tests: `test_a_streak_day_needs_three_squares`, `test_remove_an_answer_opens_the_square_and_takes_its_points`,
  `test_tab_icon_mirrors_todays_squares_and_home_has_no_grid`, `test_month_calendar`.
- Screenshots: `built-home-*.png` (new tab bar), `built-grid-*.png`, `built-remove-sheet.png`, `built-wide.png`.
