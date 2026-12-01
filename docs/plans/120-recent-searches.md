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
- Recently viewed per login: database step 21 adds `user_id` to `card_views` (key becomes user and card).
  Existing views are copied to every login, so nobody starts with an empty list. `recent.record` and
  `recent.latest` take the login. The pull request says so at the top and has a `Host:` line.
- The same step 21 also adds an index on `scan_matches(card_id)` (agreed 1 Dec 2026, from the #123 review),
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
- **Removing a login** deletes its Recent searches, Recently viewed and other settings (`user_prefs` rows are
  left behind today). `card_views.user_id` has no foreign key, so removing a login is never blocked.
- **No network while typing.** The suggestions as you type use the artist list already kept; they never ask
  TCGdex for a fresh one.
- **Close matches** ("Pikachu 999" finds nothing exact but offers close cards): not kept, as nothing matched.
- **Fuzzy set matching** needs at least 4 letters, so short words like "Base" don't pull in many sets. Timing of
  the suggestions with the full set and artist lists is measured in a test.
- Database step 21 is the only step in flight: #130 adds none, so the numbering doesn't clash.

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
