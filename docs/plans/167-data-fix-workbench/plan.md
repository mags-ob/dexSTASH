# 167-data-fix-workbench: plan for #167

The issue decides; this file explains.

**Issue:** #167 (with #131, for 1.3.0)

## Context

- Data fixes (#110, built in #169) are JSON files in `data-fixes/`, listed in `data-fixes/index.json`. Each picks a
  type (`set_name`, `english_set_name`, `tcgplayer_set_match`, `cardtrader_set_match`, `keep_arts_apart`,
  `join_arts`, `card_number`) and says why. Installs get them with each release; `tests/test_data_fixes.py`
  checks every file.
- Today a fix is written by hand, from what one server's database shows. That database carries hand edits and old
  downloads, so it isn't a clean picture of what the sources say.
- #131 (PR #148) adds "Why these are one art" and `python -m app.art_report`, which explain an art card by card,
  and the first two fix files (Hop's Snorlax kept apart from the 151 Snorlax).
- The app already knows how to download and match everything: the card catalog (`card_index.build`), TCGCSV
  (`tcgcsv`), the Chinese datasets (`chinese.load_all`), CardTrader's set list (`cardtrader`), picture
  fingerprints (`pictures`, onnxruntime) and arts (`arts.rebuild`). Every request goes through `sites.client()`.

## Design

**A tool on the maintainer's computer, built from the app's own code.** `tools/workbench/` (not shipped in the
image), run with `python tools/workbench/run.py`. Plain Python with the app's requirements, so it runs on Windows,
Mac or Linux (decided 31 Dec 2026: any computer).

1. **Build a clean copy** (`run.py build`): a data folder of its own (`workbench-data/`, git-ignored) with no
   collection and no hand edits. It runs the app's downloads in order (catalog for English, Japanese and Taiwan;
   mainland Chinese datasets; TCGCSV groups; CardTrader expansions with the maintainer's key from an environment
   variable, never saved in the repo), then the automatic matching, fingerprints and arts. A later run only fetches
   what changed (the catalog and picture store already skip what they have), at each site's pace through
   `sites.client()`. AC1, AC6.
2. **Review in a small local page** (`run.py review`, `http://127.0.0.1:<port>`, nothing listens beyond the
   computer). Not the full app: three tabs, arts first (decided 31 Dec 2026):
   - **Arts:** every art the report flags (a card under its bar against the cover, a chain through another card,
     two languages with no set-and-number twin), worst first, with the "Why these are one art" rows and pictures.
     Buttons: **Keep apart** (picks the pair), **Join** (for a missed pair the maintainer names), **Fine**.
   - **Set matches:** TCGplayer and CardTrader matches the matching left unsure or empty. **Set**, **None here**.
   - **English names:** Japanese and Chinese sets with no English name, or two sources disagreeing. **Use this**.
   AC2. Wireframe: [arts review](wireframes/arts-review.png) (made-up scores).
3. **Each choice becomes a fix file** in the repo's `data-fixes/` with a short why the maintainer types, and
   `index.json` updated. The tool checks it with `data_fixes.problems` before saving. **Fine** is kept in
   `workbench-data/` so the same art isn't shown again. AC3. The maintainer opens a pull request with the files as
   usual.
4. **Fixes on and off:** a switch per fix file (and "all off") regroups or rematches the clean copy, so the page
   shows the data with and without each fix. AC4.
5. **Compare a server** (`run.py compare <path to dexstash.db copy>`): lists where a server's sets, matches, English
   names and arts differ from the clean copy plus fixes, each line saying which side has what. Hand edits on the
   server show as "yours". A plain-text report, also shown on a fourth tab. AC5.

**Set aside:** a hosted or shared workbench (the fixes come from the maintainer's own review); editing the server's
database directly (fixes only ever arrive as files); a full copy of the app's pages.

**Core rules:** nothing personal in fix files (ids and a why only); the Chinese datasets stay on the computer and
are never committed; the CardTrader key stays in the environment; each site's terms and pace are kept.

## Files

- `tools/workbench/run.py`: the commands (`build`, `review`, `compare`).
- `tools/workbench/build.py`, `review.py` (a small FastAPI app with its own templates), `compare.py`, `fixes.py`
  (write and check fix files).
- `tools/workbench/templates/`, `tools/workbench/static/`: the review page.
- `tools/README.md`: one line. `.gitignore`: `workbench-data/`.
- `app/art_report.py`: a function listing flagged arts for a Pokémon (shared with the card page).
- Tests in `tests/test_workbench.py`, no network (fake sources, as the app's tests do).

## Steps

1. Fix file writer and checker, and the clean build on fake sources (tests first).
2. Arts tab, with Keep apart, Join and Fine writing files.
3. Fixes on and off.
4. Compare report.
5. Set matches and English names tabs.

Steps 1 to 3 are the 1.3.0 target; 4 and 5 can follow.

## Tests

- AC1: a build on fake sources has catalog, matches and arts, and no collection or hand edits.
- AC2: the review page lists a flagged art with its rows; nothing listens beyond 127.0.0.1.
- AC3: Keep apart writes a file `data_fixes.problems` accepts and adds it to `index.json`.
- AC4: turning a fix off regroups the clean copy without it.
- AC5: compare names a set match and an art that differ, and marks a hand edit "yours".
- AC6: a second build fetches nothing when nothing changed.

## Questions

- The maintainer's computer for the first build: the Windows PC? The first build downloads every card picture once
  to fingerprint it (pictures aren't kept), so it takes a while; later runs fetch only what's new.
- The review page: a desktop browser page is enough? (The wireframe is at phone width as the rules ask; it also
  works wider.)

## Built (31 Dec 2026)

Her go on 31 Dec ("let's do the build first"). Steps 1 to 3 are built: `build` (catalog for English, Japanese and
Taiwan with card details, the Pokémon name list, mainland Chinese datasets, TCGplayer set lists, fingerprints, then
the fixes and arts), `review` (Arts and Fixes tabs) and `report`. The build refuses a data folder with a collection,
logins, followed Pokémon or hand fixes. `app/art_report.flagged` lists the arts that look wrong, one grouping per
Pokémon. A keep-apart file per ticked card is applied straight away and groups only that Pokémon again.

Not yet: CardTrader expansions, the Set matches and English names tabs, and the compare report (steps 4 and 5).

Built pages: [arts](wireframes/built-arts-light-390.png), [fixes](wireframes/built-fixes-dark-390.png) (test data).
