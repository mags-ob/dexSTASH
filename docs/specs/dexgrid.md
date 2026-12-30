# dexGRID

## Purpose

A daily 3×3 Pokémon puzzle with its own tab, so the household has a fun reason to open the app every day. Our own
design: the name, look and rules aren't taken from any other grid game.

## Behaviour

1. dexGRID has its own tab while it's on: Home, Find, Scan, dexGRID, My Stash on phones, and a pill in the top
   bar on iPad and PC. Its icon is a small 3×3 that mirrors today's grid: each square you've filled is filled in.
   On phones Scan is a raised circle in the middle of the tab bar, sticking up above the bar's straight top line;
   on the Scan pages the circle changes to the theme's second colour (#125 L5);
   pressing it shrinks only the circle, in place, so it never moves sideways (#172);
   with scanning off the bar has four plain tabs. Home has a dexGRID tile with today's squares and the streak
   (#153), the streak on its own line (#125).
2. Each day has one grid, the same for every login on the server. It is made and saved the first time anyone
   opens dexGRID that day (the day in the app's time zone) and is the same if made again for that date.
3. Each row and each column has a rule. Rules: a type (18), a generation (Gen 1 to 9), Doesn't evolve, First
   stage (starts a line), Final stage (evolved, evolves no further), Legendary or Mythical, Two types, or a
   Pokédex colour.
4. Every square of a grid has at least 3 Pokémon that fit its row and its column. Each row and each column have
   at least two kinds of rule.
5. Tapping an empty square opens the pick sheet, titled with the square's two rules. It searches Pokémon by
   number, by a whole name in any language the names list holds, or by the start (then any part) of an English
   name, and shows up to 8, right under the search box. On a phone with the keyboard open, the sheet sits right
   on the keyboard, as tall as what it holds; with many matches it stops at the top of the screen and the matches
   scroll inside it, under its title and search box (#125 L1).
6. Any Pokémon can be an answer, not only ones in the stash. A pick is checked against both rules. A wrong pick
   says which rule it missed ("Squirtle is Water type, not Fire type.") and the sheet stays open. Guesses are
   unlimited and cost nothing; they are counted.
7. A Pokémon can be used once per grid, and a filled square stays filled until you remove its answer.
8. Points: the Pokémon that fit the square are ranked by how many cards each has in the local card catalog
   (every language). The most printed scores 10, the least printed 100, evenly between; answers printed as
   often as each other score the same. A square with one answer scores 100. A Pokémon this login has never used
   in an earlier grid scores 20 more. While the catalog isn't built, every right answer scores 50 (plus the
   bonus). When another login of the collection answered the same square with the same Pokémon ("on the same
   wavelength"), both score 15 more and the square shows ≈; this follows answers being added and removed (#125 L11).
9. The grid is solved when all 9 squares are filled. The page then shows "Solved!" with the points and guesses.
10. A day counts towards the streak once 3 or more squares are filled. Each login sees its own streak (such days
    in a row, ending today or yesterday), best streak and average points of solved grids.
11. Everyone's points today: a chip for each login of the collection with its points so far, you first, two per
    row. Other logins' answers are never shown.
12. A filled square shows the Pokémon's sprite (when the sprites are downloaded), name and points.
13. The page fits a phone screen (#125 L10). At the top, today's points and squares, and the streak: a flame,
    the number and a tick in green once today counts, or the flame, the number and "N more" in amber before that.
    Then the grid; the last 7 days (Mon, Tue, Wed, Thur, Fri, Sat, Sun; a ring for 1 or 2 squares, filled in the
    theme colour from 3, filled with a ring for all 9, today outlined);
    the stats on their own line; everyone's points; and a short how-to.
13a. The pick sheet has Find's "Don't know the name? Describe it" (#125 L13). It opens the same Describe sheet;
    tapping a Pokémon there puts its name in the pick sheet's search, which shows it with its Pick button.
14. Tapping a filled square opens a sheet with the answer, its points, Remove and a link to its Pokémon page.
    Remove opens the square again and takes its points off today's total (and "solved" if it was). Removing is
    free.

## Rules and limits

- dexGRID is always on; it has no switch (#125 L12). An old `app_meta` `dexgrid` setting is ignored.
- Rules come from PokéAPI's species files (`pokemon_species`, `pokemon_types`, `types`, `pokemon_colors`), the
  ones Describe a Pokémon already downloads. dexGRID never downloads anything itself: without the files, its
  page says it's getting the Pokémon list and starts the same background job Describe a Pokémon uses.
- Points read `catalog.index_cards`, counted at most once an hour. Nothing reaches another site.

## Interfaces

- Pages: `GET /grid`, `GET /grid/search` (the pick sheet's results), `POST /grid/answer`, `POST /grid/remove`. The tab icon comes from `grid.tab_squares` (template global `dexgrid_tab`).
- Code: `app/grid.py` (rules, the day's grid, points, stats), `app/routes/grid.py`, `grid.html`,
  `_grid_results.html`, `_grid_message.html`, `css/grid.css`, `js/grid.js`.
- Tables (database step 28): `grid_days` (the day's rules), `grid_answers` (each login's answers and points),
  `grid_plays` (each login's day: guesses, points, when solved).
- Depends on [data-sources.md](data-sources.md) (PokéAPI) and the card catalog ([sets-and-search.md](sets-and-search.md)).

## Open questions

- None.
