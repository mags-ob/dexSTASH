# 131: Group arts across languages correctly

**Issue:** [#131](https://github.com/mags-ob/dexSTASH/issues/131). The issue decides; this file explains.

Added 5 Dec 2026: #131 started as "30th sets don't join" (a missed join). The maintainer folded in the opposite
mistake, a wrong join, and a review of how arts are merged, stored and rebuilt.

## Context

- **The rule** (`chase.group`, from #116): two cards of one Pokémon are one art when their illustration
  fingerprints score at least a bar. Same artist: 0.93 in one language, 0.885 across languages, 0.85 when either is
  a rainbow or gold card. Artist unknown on either: 0.94. Different artists: never. Pairs are joined closest first
  with union-find, and no group may hold two artists. Hand fixes (`art_fixes`) win.
- **Mainland Chinese artists** come from the card's automatic tags (`tags.chs_illustrators`): the first tag,
  alphabetically, that isn't a stage, kind, trainer or mechanic word.
- **Taiwan cards** borrow the fingerprint of the Japanese card with the same set and number.
- **Two stores.** Followed Pokémon and artists keep `arts` + `art_cards` (with `how` and `score`) and your fixes.
  Every other Pokémon is in `catalog.card_arts` (card, Pokémon, cover; no reason, no score). `arts.lookup` and
  `arts.members` read followed arts first, then `card_arts`.
- **Rebuilds.** `arts.rebuild` deletes all of `card_arts` and groups every Pokémon again, then regroups every
  followed Pokémon. It runs after Check for updates fingerprints anything, and after the card catalog changes.
- **Card page chips** (`find_arts.card_languages`) link one card per language: the one you have, else the first by
  language and id. A stored set's card links `/cards/<id>`; any other card links `/preview/<lang>/<id>`.

## What went wrong (2 Dec 2026)

English sv09-117 (Hop's Snorlax, GOSSAN, Rare) is in one art with Japanese and Taiwan SV2a-181 (151's forest
Snorlax, GOSSAN, Illustration Rare). The pictures share nothing but the artist. The real twins are Japanese and
Taiwan SV9-075 (Battle Partners); Japanese MC-569 reprints the same art.

The pictures are too different to score 0.885 directly, so the likely cause is a **chain**: union-find only stops
two *artists* meeting, so a run of same-artist pairs, each over its bar, can join arts whose ends look nothing
alike. The Japanese chip opens SV2a-181 because it's the one owned, which also hides SV9-075 if it is in the art.
Other suspects to rule out with the replay: a picture borrowed from the wrong card (Limitless, Taiwan twin), and a
mainland Chinese card whose "artist" tag is wrong (first tag alphabetically).

The Yarn Pikachu example (30th 027/128 and 30thC 021/103 as two tiles) is the opposite mistake, a missed join.

## Design

1. **The report: "Why these are one art".** A link under a card page's language chips opens a sheet listing every
   card in the art: picture (or "no picture"), language, set and number, artist, rarity, where the picture came
   from, how alike it is to the card it joined through and to the cover, and the rule and bar that joined it. A
   card far from the cover is flagged. **Copy report** gives the same as plain text to paste here or in an issue.
   Everyone can see it; it's read-only (decided 5 Dec 2026).
   Wireframe: [proposed-why-one-art.png](../specs/wireframes/art-grouping/proposed-why-one-art.png) (scores made
   up).
2. **The replay script** (`python -m app.art_report`, in `app/art_report.py`, since `tools/` is for process files): reads a copy of a database and the fingerprint files, prints the
   same report for a Pokémon or card, and replays the rule with other bars or rules. Read-only, no network. This
   is how a rule change is measured before it ships.
3. **A stricter rule, chosen by measuring.** Unsure means apart: a wrong join hides a card, a missed one only adds
   a tile. Candidates, measured with the script on the maintainer's data and the earlier judged samples:
   - a card joins an art only if it's over the bar against **most of the art**, not just one card (stops chains);
   - the same set and number in another language (English SV09 ↔ Japanese SV9, Japanese ↔ Taiwan) counts as a
     strong match, so a card with no picture can still join its twin;
   - mainland Chinese artist only from a tag known to be an artist, else unknown.
   The bars stay constants. Whichever rule gets the most right with no wrong joins on the judged pairs wins; the
   maintainer picks from the numbers.
4. **Shipped fixes.** A file in the repository (`app/data/art_fixes.json`) of "never join" and "always join" card
   pairs, built from reports. Every rebuild applies it, after the rule and before your own fixes. It ships with
   each release (decided 4 Dec 2026), so every self-hoster gets it and nobody corrects their own copy. Users don't
   get a correction screen; Edit arts on followed pages stays as it is.
5. **One store that keeps the reason.** Followed Pokémon and every other Pokémon share one store of arts (decided
   5 Dec 2026), so every page gives the same answer. Each card keeps the score and the rule that joined it, so the
   report reads it without re-scoring. Your existing fixes on followed pages carry over.
6. **Rebuild only what changed.** Keep a small signature per Pokémon (its card ids, fingerprint count, fixes file
   version) and regroup only Pokémon whose signature changed; replace that Pokémon's rows, not the whole table.
7. **One address for every card.** `/cards/<id>` works for any card: a stored card's page, else the preview.
   `/preview/…` keeps working and redirects. The chips link `/cards/<id>`.
8. **Every card can be found.** A search or filter that matches only one card of an art still shows that card
   (with the art's other languages on its chips). A test checks it.

### Set aside

- A user correction screen (maintainer, 2 Dec: users shouldn't correct the card data).
- Fetching the fixes file from GitHub nightly (maintainer, 4 Dec: each release is enough; matches code, reviewed,
  offline, private, undone with the version).
- Changing Enhanced Search or scan matching.

## Steps

1. Report sheet + Copy report + replay script (no rule change). Draft PR; the `test` label only when the
   maintainer says.
2. Measure on the maintainer's data (Snorlax, Yarn Pikachu, the judged samples from #116); post the numbers.
3. Rule change, shipped fixes file, reason in storage, rebuild only what changed.
4. One address for every card; every-card-findable test.

Steps 1-2 need a go on this plan. Step 3's rule needs the maintainer's pick from step 2's numbers.

## Tests

- Report: every card in the art is listed with its rule and source; a card with no picture shows "no picture".
- Chain: three same-artist cards A~B, B~C over the bar, A~C far under: A and C don't end up together.
- Twin: English and Japanese cards with the same set and number join; with a picture far apart, they don't.
- Shipped fixes: a "never join" pair stays apart after a rebuild; "always join" joins.
- Rebuild: an unchanged Pokémon isn't regrouped; a changed one is.
- `/cards/<id>` for a card in no stored set shows the preview; `/preview/…` redirects.
- Find: a search that matches one card of an art shows it.

## Notes

- Built 5 Dec 2026 (step 1): `chase.group` takes a `trace` list and notes each join (cards, score, bar, rule);
  `chase.art_rule` names the rule. `app/art_report.py` regroups the card's Pokémon from the stored fingerprints
  (followed arts with your fixes, else as `arts.rebuild` does) and walks the joins out from the cover. The sheet
  loads with htmx when opened (`GET /cards/<id>/art-report`). Phone screenshots at 320px:
  [dark](../specs/wireframes/art-grouping/built-why-one-art-dark-320.png),
  [light](../specs/wireframes/art-grouping/built-why-one-art-light-320.png) (demo data with made-up fingerprints).

- Added 31 Dec 2026: art corrections ship as data fixes (#169, `data-fixes/`). Two keep-apart files keep Hop's
  Snorlax (sv09-117) away from the Japanese and Taiwan 151 Snorlax (SV2a-181), one file per pair, since a file's
  cards are all kept apart from each other and the two SV2a-181 cards are twins. Found while adding them: an art
  fix naming a Japanese or Taiwan catalog card showed as missing (the catalog keeps TCGdex's id without the
  language), and an art fix only took effect at the next full rebuild. Now the catalog check uses the language,
  and an art fix that starts or stops counting regroups just its Pokémon (`arts.regroup_pokemon`).
- How #131 and #167 (data fix workbench) fit: #131 is the app side (explain, stricter rule, apply fixes); #167
  builds clean data on the maintainer's computer and saves corrections as fix files. The report here is the
  workbench's art review, and the rule is measured on its clean copy.

## Questions

- Answered 5 Dec 2026: one store for followed and other arts; the report is visible to everyone.
- Does adding columns to `catalog.card_arts` need a numbered database step, or is the catalog rebuilt?
