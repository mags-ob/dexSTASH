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

## Added 15 Dec 2026: the whole Data sources page, and #36

Layout B chosen 15 Dec from [four options](110-data-sources-cleanup/options.png); [wireframe](110-data-sources-cleanup/layout-b.png). Waiting for a go.

- Tabs: at 390 px wide, Settings is cut off and Activity log is off screen. Shorter labels fit.
- The "Price and picture sites" box is on the Prices tab, but the spec puts the switches on Pictures & scanning,
  and two of its three switches (Chinese sets, Bulbapedia) feed Cards. Each moves beside what it feeds.
- The Prices tab is about 2,500 px tall on a phone. The condition paragraph and Clear price history are the
  biggest pieces that can fold away.
- Bug: `{% block title %}`, `heading` and `back` each carry a `<script src="js/data-sources.js">`, so the
  browser title shows the tag and the script loads 5 times.
- #36 data fixes: after-upgrade tasks (`app/upgrades.py`) already run once after the backup and are recorded
  in `app_meta`; data fixes can be more of them, each checking hand fixes (`art_fixes`, picked set matches,
  typed prices and links, `card_tag_hidden`) before it writes, and logging what it did.
