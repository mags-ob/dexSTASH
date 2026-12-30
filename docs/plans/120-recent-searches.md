# 120: Show recent searches on Find

**Issue:** [#120](https://github.com/mags-ob/dexSTASH/issues/120). The issue decides; this file explains.

Decided with the maintainer on 1 Dec 2026. Spec: [sets and search](../specs/sets-and-search.md) (item 8 saved
searches, item 10 Recently viewed, item 13 artists).

## What changes

1. **Recent searches** on an empty Find, above Recently viewed: a 3×3 grid of tiles, newest first, per login.
   Each tile has a small icon (words, set or artist), the search, a grey line for the language or filter, and a
   ✕. "Clear all" on the right of the heading.
2. A search is kept only when it found something: at least one card, a matching set, or an artist's cards. A typo
   that finds nothing is never kept; tapping "Did you mean" runs the fixed search, and that one is kept.
3. A recent search remembers what a saved search does (`saved_searches.KEEP`: words, language, set, rarity, kind,
   owned, sort), plus `by` for an artist. The same search again moves to the front instead of showing twice.
4. Opening a **set page** (`/sets/<id>`, or a set preview for a set not stored) adds a Set tile that opens that
   set page again. Artist and Pokémon pages don't.
5. **Recently viewed becomes per login** (it is shared by everyone today).
6. **Forgiving sets and artists** (option B): "Did you mean" and the suggestions as you type also offer close
   set names and artist names, not only Pokémon names. Set matching also takes words in any order and a small
   typo ("Paledea Evolvd" finds Paldea Evolved). A set suggestion opens the set; an artist one searches the
   artist. Trainer, item and stadium names are not covered (option C, a later issue if wanted).

## How

- `app/recent_searches.py` (new): `record`, `latest`, `remove`, `clear`, kept in `user_prefs` under
  `recent_searches` like saved searches, newest first, 9 shown, 30 kept. No new table.
- `app/routes/search.py`: after the results are worked out, record the search when something was found; pass
  `recent_searches` to the template on an empty Find. `POST /search/recent/remove` and `/search/recent/clear`.
- `app/routes/sets.py` and the set preview: record a Set tile.
- Recently viewed per login: database step 24 adds `user_id` to `card_views` (key becomes user and card).
  Existing views are copied to every login, so nobody starts with an empty list. `recent.record` and
  `recent.latest` take the login. The pull request says so at the top and has a `Host:` line.
- The same step 24 also adds an index on `scan_matches(card_id)` (agreed 1 Dec 2026, from the #123 review),
  so scan price lookups (`prices.scanned_printing`) stay fast on big batches. One database step instead of two.
- Spelling: `spelling.best` and `spelling.suggest` already take any list of names. Find passes set names
  (English names too for Japanese and Chinese sets) and artist names (`tcgdex.artist_names()`, the illustrator list already
  kept in app_meta) besides Pokémon names, and says which kind each suggestion is. Set matching in Find also accepts a
  close spelling (`spelling._score` ≥ 0.75 on the folded name) and any word order.
- `search.html` and `app/static/css/search.css`: the Recent searches grid; Recently viewed moves under it.

## Review fixes (1 Dec 2026)

Found in the technical and architecture review, before the go:
- **Language from the session.** Find remembers the language between searches without putting it in the
  address, so a tile saves the language actually used, not only what was in the address.
- **Fixing a scan or import match** goes through Find (`fix=`, `scan=`). Those searches aren't kept.
- **Tag and artist searches** are kept too: `tag` and `by` join what a recent search remembers.
- `card_views.user_id` has no foreign key, so removing a login is never blocked.
- **No network while typing.** The suggestions as you type use the artist list already kept; they never ask
  TCGdex for a fresh one.
- **Close matches** ("Pikachu 999" finds nothing exact but offers close cards): not kept, as nothing matched.
- **Set typos and word order.** Find already reads a misspelt set name typed with other words (`smart`,
  cutoff 0.85; "Paledea Evolvd" scores 0.92). Keep that cutoff, since a lower one turns plain words into set
  names. Words in another order don't match today ("Evolved Paldea" scores 0.54), so both sides' words are
  sorted before comparing. At least 4 letters.
- **Which search is kept.** The search as Find read it, not as typed: the set it picked plus the other words
  ("pikachu paledea evolvd" is kept as Pikachu in Paldea Evolved), and the language actually used.
- **"Did you mean" with several close names** (a Pokémon, a set and an artist): an exact name first, then the
  highest score; a Pokémon wins a tie. One suggestion, with its kind.
- **The database step.** SQLite can't change a table's key in place, so step 24 builds a new `card_views` with
  `user_id`, copies the old rows to every login, and swaps it in. Its index is made in step 24, not in
  `schema.sql`, which runs before the steps and would fail on an older database. Keep-50 trimming is per login;
  `tests/test_round11.py` changes to match. The step is also tested on the old-database test file.
- **Removed accounts.** SQLite can give a removed account's id to the next account made, which would then see the
  old recent searches and views. `auth.remove_user` deletes the login's `card_views` and `user_prefs` rows.
- **More than one collection on a server:** copying the old shared views gives every login the same list, as
  everyone already saw it before. Nothing new is shown.
- **After #130 (merged 3 Dec 2026, branch updated from main).** Find now loads more cards as you scroll with
  `deeper=` and `after=` on the same address, and returns early for those. Only the first load of a search is
  kept: never one with `after`, and `deeper` is left out of what a tile remembers. `prices.scanned_printing`
  looks up `scan_matches` by `card_id` on every price for a card waiting on a scan, so the index in step 24 is
  still needed. 
- **After #139 (scan batch review, merged 4 Dec 2026).** It added database steps 21 to 23, so this plan's
  step is now step 24 (`LATEST = 24`). It doesn't touch Find, recently viewed or `remove_user`.
- **Step number is not fixed.** Open PR #144 (condition prices) also uses step 24. Whichever of #144 and #120
  merges second takes the next free number; check `LATEST` on main before building and again before merging.
- Timing of the suggestions as you type, with the full set and artist lists, is measured in a test.

## Tests

One per acceptance criterion: kept per login; not kept when nothing found; fixed search kept; filters kept;
duplicates move to front; ✕ removes one; Clear all; set page adds a Set tile; Recently viewed per login and the
database step copies old views and adds the `scan_matches` index; misspelt set and artist get "Did you mean"; set with a typo or words in another
order still matches. Plus: language from the session is kept; fix and scan searches aren't kept; removing a login removes its
rows. All without network.

## Mockups

320 px, light and dark, in [wireframes/recent-searches](../specs/wireframes/recent-searches/):
`recent-3x3-*.png` (empty Find) and `spelling-sets-*.png` (a misspelt set).

## Notes

- #125 (tidy-up) rewrites Find's main function and isn't built yet; #120 goes first and #125 tidies after.
