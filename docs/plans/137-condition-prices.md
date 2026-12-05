# 137: Condition prices and an outlier rule for card prices

Issue: [#137](https://github.com/mags-ob/dexSTASH/issues/137)

## Context

- `cardtrader.near_mint()` keeps graded-free, sealed-free Near Mint (and Mint) listings in the card's language
  and takes their median. CardTrader sends about the cheapest 25 listings a card, every condition mixed, and
  can't be asked for one condition.
- The only outlier check is `cardtrader._believable()` / `prices.keep_close()`: over 20 times and $20 above
  TCGplayer. Cards with no TCGplayer price (most Chinese and Japanese ones) are never checked.
- Example that started this: Umbreon VMAX CBB2C #0614 (Chinese). Listings: $7.81 SP, $13.47 SP, $15.55 NM,
  $12,235.29 NM. The Near Mint median of two is their average, so the card showed $6,141.82.
- The stash's worth counts every condition at the full price, except Damaged at `DAMAGED_SHARE` (0, so $0).
- Earlier plans for prices: the round 20 price aggregation (every source equal, main price = average).

## Design

**Outlier rule (CardTrader only).** Before any price is worked out, take every listing kept for the card
(its language and printing, not graded, not sealed), in any condition. The yardstick is the middle listing;
for an even count, the lower of the two middle ones, so two listings far apart can't pull it up. Listings
over 3 times or under a third of the yardstick are left out and counted (`LAST_RUN["outliers"]`, shown in the
price run summary). Listings with no condition are left out and counted too (`LAST_RUN["no_condition"]`),
so the run summary shows how often that happens.
- Umbreon: listings 7.81, 13.47, 15.55, 12,235.29; yardstick 13.47; 12,235.29 left out (over 40.41); the
  rest stay (7.81 is over 4.49).
- Set aside: the plain median as yardstick. With only two listings ($15.55, $12,235.29) it is $6,125, which
  would leave out the $15.55 one and keep the outlier.

**A price per condition.** After the outlier rule, CardTrader's listings are grouped by condition and each
group gives its median: Mint and Near Mint = NM, Slightly Played = LP, Moderately Played = MP, Played and
Heavily Played = HP, Poor = DMG. No extra requests.
- A card with no Near Mint listing gets no CardTrader price, as today (its NM price is what the other
  conditions fall back to, so it isn't guessed).

**Shares when a condition has no price of its own.** `prices.CONDITION_SHARE = {"NM": 1, "LP": 0.8,
"MP": 0.6, "HP": 0.3, "DMG": 0.25}`. Every other source (TCGplayer through TCGCSV or TCGdex, PriceCharting,
typed prices) gives Near Mint only, so its other conditions are always NM x share. `DAMAGED_SHARE` goes.

**Working out the shown price.** `prices.resolve` stays the only place. For each printing and each condition,
each counted source's price is its own condition price, else its NM price x share; the condition's price is
the average of those. The left-out rule (`keep_close`) still judges sources on their NM price, as today.
The `prices.price` column stays the NM average, so tiles, sorting, history and set pages that show one price
don't change.

**Counting a copy.** A copy's worth is its printing's price for its condition. `prices.share()` and the
`CASE WHEN i.condition = 'DMG'` in the value SQL are replaced by one `prices.for_condition()` and a SQL
expression reading the stored condition prices, falling back to price x share.

## Database (Host: a database step)

`_step_24`, `LATEST = 24` (steps 21 to 23 went to the trade link, #62):
- `catalog.price_quotes.conditions TEXT`: JSON `{"LP": 10.64, ...}` in the quote's currency, only for
  conditions that had listings (CardTrader only).
- `prices.by_condition TEXT`: JSON `{"NM", "LP", "MP", "HP", "DMG"}` in dollars, and `by_condition_local`
  in the install's currency, filled by `resolve` / `localize`.
- After the step, every kept card is resolved again, so the stash's worth is right before the next price run.
  A newer database won't open on older code, as with any step.

## Screens

Wireframe: [card page, now and proposed](../specs/wireframes/condition-prices/card-page-now-and-proposed.png).
- Card page: when you own the card, the big price is the price for your copy's condition, and the chip says
  the condition. "Every price" gets a "By condition" part: each condition's price, the number of listings or
  "x% of Near Mint" (or "from listings and %" when sources mix), and your copy's condition marked. A card you don't own shows Near Mint, as now.
- CardTrader's line says how many listings were left out.
- My Stash tiles and lists: no layout change; the value shown is the copy's condition price. "Damaged, not
  counted" and "Every condition but Damaged counts at the card's price" are reworded to say each condition
  counts at its own price.
- Data sources: a short line on the condition shares and the outlier rule. Text only.

## Files

- `app/cardtrader.py`: `near_mint()` becomes `by_condition()` (outlier rule, groups, medians); `_write()`
  stores `conditions`; `LAST_RUN["outliers"]`; docstring.
- `app/prices.py`: `CONDITION_SHARE`, `for_condition()`, `resolve`/`combine`/`localize` fill `by_condition`;
  value SQL; `DAMAGED_SHARE` and `share()` removed.
- `app/db.py`, `app/catalog.sql`, `app/schema.sql`: step 24 and the new columns.
- `app/web.py`, `app/home.py`, `app/collection.py`, `app/value.py`, `app/routes/scans.py`: use
  `for_condition()`.
- `app/templates/card.html` (+ its CSS), `collection.html`, `_collection_tiles.html`, Data sources template.
- `docs/specs/prices.md` (rules 2, 7, 10), `docs/specs/data-sources.md`, `docs/concepts.md` (condition price,
  condition share), `CHANGELOG.md`.

## Steps

1. Step 24 and the columns.
2. CardTrader: outlier rule and per-condition medians, with tests on the Umbreon listings.
3. `prices`: shares, `by_condition`, `for_condition()`; value SQL.
4. Callers of `share()`.
5. Card page, stash wording, Data sources line.
6. Specs, concepts, changelog. Full test suite, ruff, `tools/scan.sh --branch`.

## Tests

- AC1: Umbreon listings give NM $15.55 with one left out; two listings far apart keep the lower one; a single
  listing is kept.
- AC2: per-condition medians and the condition mapping; no extra requests (the fake `get` counts calls).
- AC3: CardTrader condition with no listings = NM x share.
- AC4: TCGCSV-only card: LP = 80% of NM, and so on.
- AC5: two sources, LP copy = average of each source's LP price; stash worth, set values and Home use it;
  a Damaged copy counts at 25%.
- AC6: sealed listings never counted (existing test kept).
- AC7: run summary shows the outlier and no-condition counts.
- AC8: existing site queue tests still pass.
- Step 24 on a copy of an older database; a newer database still refuses older code.

## Added 5 Dec: closer to TCGplayer

CardTrader prices sat above TCGCSV's: listings are asking prices, TCGplayer's market price comes from sales. Asked
for both of these (options picked on 5 Dec; set aside: the lower quarter, the cheapest listing, the cheapest 3):
- **The gap.** `cardtrader.learn_gap()` runs at the start of `prices.apply_all()` (each price update and the
  upgrade task): over every printing both price (CardTrader's whole-card quote against the card's one Normal or Holo
  TCGplayer quote, or the same named printing), the median of TCGplayer / CardTrader in dollars. Needs 20 printings;
  kept between 0.5 and 1 (never raised). Saved in app_meta `cardtrader_gap`. `resolve` multiplies CardTrader's
  price and its condition prices by it and keeps the listed price (`listed`) for Every price. The far-too-high check
  before storing still uses the listed price. CardTrader history follows the lowered price, so it moves a little
  when the gap does.
- **TCGplayer counts twice** in a printing's average and in each condition's (`prices.WEIGHT`). The range still
  shows every source's own price.
- Screens: text only. Every price's CardTrader line adds "listed $20.00, 20% off to match TCGplayer's sales";
  Data sources adds one sentence with the gap and how many cards it came from.

## Notes

- Built 4 Dec 2026. A condition's price is stored to the cent, so a copy counts at the amount shown (a $0.18
  card's LP copy counts $0.14, not $0.144).
- Near Mint always counts at the printing's price itself (share 1), so the Home change and value chart read
  history the same way as before; other conditions use today's condition share on past prices.
- An older test fixed the old rule (Damaged at $0, LP at full price) and one used €1, €2, €9 listings, where €9 is
  now an outlier; both were updated to the new rule, not loosened.
- Phone-width check: card page Every price with a TCGplayer and a CardTrader source, LP copy, dark theme.
