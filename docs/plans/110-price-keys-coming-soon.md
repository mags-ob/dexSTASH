# 110: Show PokemonPriceTracker and PriceCharting keys as coming soon

**Issue:** [#110](https://github.com/mags-ob/dexSTASH/issues/110). The issue decides; this file explains.

Not planned yet. This file holds the context a plan will need. Nothing here is decided.

## Context

- Specs: [data sources](../specs/data-sources.md) items 10 to 13 and 15, [prices](../specs/prices.md) items 2, 8
  and 18.
- The API keys rows come from `keys.SITES` in `app/keys.py`: `cardtrader`, `pricecharting`, and
  `ebay` with `"soon": True` (a greyed row, no key taken). `data_sources.html` shows the "Coming soon" badge
  for `soon` rows.
- Keys are stored in `data/api_keys.json`, sealed with the app's secret key, outside the database
  (`keys.save`, `keys.remove`, `keys.get`). Removing a saved PriceCharting key on upgrade would be a one-off
  after-upgrade task (`app/upgrades.py`) calling `keys.remove("pricecharting")`.
- PriceCharting is a source in `prices.SOURCES` (`_fetch_pricecharting`, `app/pricecharting.py`): matched weekly,
  priced each run, a second between requests. With no key it's never contacted, so removing the key stops the
  requests; the source can stay in the code for when it's tested.
- Typed prices ("Prices you type", including a price seen on PriceCharting) are a separate source (`manual`) and
  aren't touched. The PriceCharting search link on card pages is only a link.
- The "Search eBay sold" link and its eBay site setting (`/account/data/ebay`) stay.
- `NOTICE.md` and the specs name the sources; update what they say about PriceCharting and eBay.
- Related: #16 (eBay sold prices; check whether it can close), #111 (PokemonPriceTracker free tier), and the
  CardTrader key fixes still on branch `fix/cardtrader-key` (#64, #65), which touch the same page.

## Open questions

- Stored PriceCharting quotes and their history: keep them, or remove them with the key?
- UI/UX: no wireframe, the maintainer's call (19 Nov 2026).

## Added 15 Dec 2026: the whole Data sources page, and data fixes (from #36)

Waiting for a go. Layout B chosen from [four options](110-data-sources-cleanup/options.png);
[wireframe](110-data-sources-cleanup/layout-b.png). Built as two pull requests under this issue: (1) the page and
the price keys, (2) data fixes.

### Page

- Data sources becomes a list, one row per area with a status line; each area is its own page
  (`/account/data/<area>`), reusing today's sections. Old `#tab` links land on the list.
- Status lines reuse what each section already works out. Orange = the host must act (no or refused key, sets not
  matched); red = something failed (a job, an error in the last hour).
- Switches move beside what they feed: Chinese sets (Cards), Bulbapedia (Pokémon data), Limitless (Pictures).
  `sites.SITES`, defaults and behaviour don't change.
- Price sources and keys: TCGCSV and TCGdex status, sets not matched, then the key rows (CardTrader; PokemonPriceTracker
  and PriceCharting "Coming soon"; no eBay row).
- Prices: condition text into "How card prices are calculated"; Clear price history under ⋯.
- Bug: `{% block title %}`, `heading` and `back` each carry a `<script>` tag; the title shows it and the script
  loads 5 times.
- PriceCharting (her answers 15 Dec): the saved key is removed, its stored current quotes are removed so they
  don't count in the average, and its price history is kept.

### Data fixes (receiving only)

Her calls 15 Dec: this issue builds how installs receive and apply fixes. Making fixes is a separate workbench tool
(its own issue). Fixes reach installs both ways: with each release, and from GitHub main behind a switch.

- A fix is a data file in `data-fixes/` (one per fix), never code. It picks one type from a fixed menu (for example
  set name, English set name, TCGplayer set match, keep two arts apart, join two arts, card number), names the
  cards or sets by id, and says why. A format version lets older apps skip types they don't know.
- The image carries `data-fixes/` as of the release, so a new install is right without GitHub.
- "Get newer fixes from GitHub": the nightly update reads the fix list from the public repo's main branch
  (raw.githubusercontent.com, through `sites.client()` and the background queue). A fix first seen on main is used
  a day later, so a bad merge can be reverted. If GitHub can't be reached, nothing changes. No account or token.
- Fixes are standing corrections: applied after the backup at start-up and again after any download that could
  bring the source's mistake back (set refresh, catalog load, TCGCSV match). A fix removed from the list stops
  applying, and the source's data returns at its next download.
- Hand edits always win: art fixes, picked set matches, typed prices and links, hidden tags. A fix that meets one
  is skipped and shown as "kept yours".
- Data fixes page: count in use, the GitHub switch, each fix with where it came from (release or GitHub), what it
  changed, and its own switch to turn it off on this install. The Activity log names each fix that ran.
- Repo side: a test checks every file in `data-fixes/` against the menu (no network). A pull request template for
  fixes. Only the maintainer merges.

- The GitHub switch starts off on a new install, like other sites (her call 15 Dec). Setup step 3 lists it under
  Extra sites, unticked, marked "suggested"; if left off, Getting started on Home shows one line under the theme
  hint until it's on or the card is hidden ([wireframe](110-data-sources-cleanup/setup-hint.png)).

### Data fixes page (added 16 Dec 2026, her calls)

[Wireframe](110-data-sources-cleanup/data-fixes.png).
- A Data fixes row above Activity log; its own page.
- Rows show the status right-aligned beside the title (On, Off, or "Your choice" when the person already set
  that thing by hand, so the fix isn't needed) and open the fix; a fix is turned on or off only inside it, with
  Apply. A highlighted "New" badge shows beside a fix's title until that fix has been opened once.
- Turn all on and Turn all off at the top set every fix; nothing changes until Apply.
- Apply shows a pop-up that covers the page until every fix is turned on or off, then says what changed (OK).
- Two switches: "Get newer fixes from GitHub" (off on a new install) and "Turn on new fixes by themselves" (on by
  default). With it off, new fixes from a release or GitHub arrive off, marked New, until applied.
- "Needs a fix" (her ask 16 Dec): further down the page, an orange callout with the problems found on this
  install, moved from Price sources and Prices: sets not matched on TCGplayer and on CardTrader (with today's pick
  a match forms) and sets with no price source. Price sources and the Prices callout keep a count that links
  here. A match picked by hand shows as "Your choice".
- With the unmatched lists moved out, the "Price sources and keys" row and page are renamed "Price sources": each
  source's status (TCGCSV, TCGdex, CardTrader) and the API keys (her ask 16 Dec).
- First fix types: set name, English set name, TCGplayer set match, CardTrader set match, keep two arts apart,
  join two arts, card number. One JSON file per fix, with a format version.

### Open

- The new host goes in docs/deploy.md's firewall list and the README.
