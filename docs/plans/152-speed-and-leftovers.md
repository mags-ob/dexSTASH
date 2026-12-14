# #152 and #125 leftovers: fixes for 1.1.1

Built together on `fix/speed-and-leftovers` (the maintainer asked for #152, #125 C1 to C3 and the leftovers, 14 Dec 2026).

## Built

- **#152 AC1** `_close_sets` runs the quick check the as-you-type suggestions use (`spelling.alike`), not a full
  comparison per set. Same sets come back.
- **#152 AC2** The price box polls `/cards/<id>/cardtrader-check` (or `/preview/<lang>/<id>/cardtrader-check`), which
  answers 204 while CardTrader is read and 286 with `HX-Trigger: cardtrader-done` once done; only then is the price
  box fetched again.
- **#152 AC3** Preview set loads go into one queue worked by one thread (`web._queue_preview`).
- **#152 AC4** `learn_gap` keeps one gap per language group with 20+ cards (`groups`), the overall one as fallback
  (`share_for`), and skips Near Mint prices worked out from played listings.
- **#125 C1** `get_card_cached` saves TCGdex's "not found" for a week (`CardNotFound`).
- **#125 C2** A language whose TCG Pocket series is "not found" isn't asked again for a week.
- **#125 C3** A failed catalog set is skipped until the nightly update (`retry_failed`), the failure time is the
  last one (it was the first, so after two days a set that kept failing was asked for on every search), and the log
  names the set and why.
- **#125 L3** Already done in 1.1.0 (`trade_link._searched` drops invites gone quiet). Nothing to change.

- **L1** (go 14 Dec) The pick sheet's matches start under the box; with the keyboard open, `grid.js` sits the sheet
  on the keyboard (`visualViewport`, class `on-keyboard`), content height, capped at the visible height; the page behind is pinned (body fixed) while it is open, only the matches list scrolls (the sheet never above the visible top), and the sheet colour runs down behind iOS 26's floating keyboard bar (her iPhone
  test 14 Dec: filling the whole space left a gap with no matches and pushed the title off with many). **L2** (go 14 Dec) the notice summary is clamped to 2 lines under 600 px.
  [Mockup](../specs/wireframes/leftovers-1-1-1/proposed-l1-l2.png),
  [built, light and dark](../specs/wireframes/leftovers-1-1-1/built-l1-l2.png) (keyboard drawn in, as a browser
  can't open one).
- **L4** (her 14 Dec report and go): Home and My Stash jumped and showed through the tab bar while loading on her
  iPhone. Not reproducible in Chromium (it holds the old page until the new one is styled); in WebKit, a stylesheet
  inside the page and a tab bar after the body's scripts can paint late. Now: `color-scheme` and the page colour
  first in the head, base.css before the scripts, a `head` block for a page's own stylesheet (Home and My Stash moved
  to it; other pages can follow), and the tab bar first in the page (before the header and content), since WebKit paints a page as it arrives;
  she saw it on Find and dexGRID too, so it's for every page.
- **L7 to L12** (her 14 Dec 15:01Z asks; mockup v2 [proposed-l7-l12-v2.png](../specs/wireframes/leftovers-1-1-1/proposed-l7-l12-v2.png),
  her "look good" 15:27Z): Home sprite 96 px + `home_theme.swatches`, no "today's Pokémon", no chart-fills note;
  `.review-sec` order -1 on phones; themed rounded `.top` for `body.has-tabs` in base.css; dexGRID `grid.week` (last
  7 days, her "Thur") and `grid.scores` replace month and finished, catalog note gone; `grid.shared_squares` /
  `day_points` add `SHARED` (15, her card pending) when another login of the collection has the same Pokémon in the
  same square, worked out when read (no database step); the Account switch and `POST /account/dexgrid` are gone.
- **L14** (partner's iPhone 16 Pro Max in DuckDuckGo, 14 Dec 16:10Z: tab bar about 69 pt up, cards under it; go
  16:13Z, no screen changes). Matches WebKit bug 297779 / Apple forum thread 800125 (iOS 26 fixed bottom bars stuck
  after the browser bar hides or the keyboard closes). Can't run WebKit here, so base-2.js measures: bar bottom (less
  our own shift) against max(visualViewport bottom, innerHeight); moves it down by the gap (2..240 px), never up,
  not while typing or zoomed. `#vv` turns on a readout for the session (`#novv` off); remove before merge.
- **L13** (go 14 Dec 15:59Z, mockup [proposed-l13.png](../specs/wireframes/leftovers-1-1-1/proposed-l13.png)): grid.html includes
  `_describe.html`; results carry `data-describe-pick`; grid.js closes Describe and runs the pick search with the name.
- **L1 rework** (her iPhone, 14 Dec 14:38Z: e72072d unchanged; title scrolled off after typing). Caching ruled out
  (assets content-hashed and immutable, pages no-store, service worker network-first). Now the sheet never depends on
  telling whether the keyboard is open: on phones it is always placed on the bottom of `visualViewport`, capped at its
  height; the dialog is a flex column with `overflow:hidden` (its scroll reset to 0 if iOS scrolls it to show the
  box) and only `#dg-results` scrolls. Worked on her iPhone 14 Dec 15:01Z (a `#vv` debug readout used for checking was removed).
- **L5 + L6** (her 14 Dec report; go 14 Dec 11:48Z with one change: Scan only changes colour, no ring). L5 cause: the
  Scan tab had `class="scan-tab"` and `on()` added a second `class="on"`, which browsers drop. Now one class attribute
  plus `aria-current`; the circle's fill changes to `--own` (the theme's second colour) with `--own-on` icon (her 12:07Z: a different colour from the theme). L6: iOS only shows `:active` when the page listens for touches,
  and the tap flash is off, so `base-2.js` adds `ds-pressed` on `pointerdown` (kept at least 140 ms, cleared on
  up, cancel or scroll) and listens for `touchstart`. Pressed look in theme colours (her card 11:55Z "Both"): buttons,
  chips, tiles scale .95 + accent outline + 28% accent inset wash; tabs `--accent-tint` pill; links/rows tint. Mockup [proposed-l5-l6.png](../specs/wireframes/leftovers-1-1-1/proposed-l5-l6.png).
- **Her 14 Dec report from 1.1.0** (Data sources stuck on old Japanese cards): `fill_details` keeps a card TCGdex
  answers 404 for without details (not asked again, one log line), and a catalog turn that got no further doesn't
  queue another; the nightly update carries on.

## Tests

`tests/test_condition_prices.py` (gap per language, price box check, preview queue), `tests/test_recent_searches.py`
(close set spelling), `tests/test_tcgdex_asks.py` (C1 to C3). `tests/test_round18.py` now expects the failed set's
reason in its problem line.
