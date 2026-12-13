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
  conditions fall back to, so it isn't guessed). Changed 5 Dec, see below.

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

`_step_25`, `LATEST = 25` (steps 21 to 23 went to the trade link, #62; 24 to recent searches, #120):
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
- `app/db.py`, `app/catalog.sql`, `app/schema.sql`: step 25 and the new columns.
- `app/web.py`, `app/home.py`, `app/collection.py`, `app/value.py`, `app/routes/scans.py`: use
  `for_condition()`.
- `app/templates/card.html` (+ its CSS), `collection.html`, `_collection_tiles.html`, Data sources template.
- `docs/specs/prices.md` (rules 2, 7, 10), `docs/specs/data-sources.md`, `docs/concepts.md` (condition price,
  condition share), `CHANGELOG.md`.

## Steps

1. Step 25 and the columns.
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
- Step 25 on a copy of an older database; a newer database still refuses older code.

## Added 5 Dec: closer to reality, sales and listings shown apart

CardTrader prices sat above TCGCSV's: listings are asking prices, TCGplayer's market price comes from sales. The
first try (lower CardTrader everywhere by its gap to TCGplayer) is replaced, because the aim is to stay close to
what cards sell for, not to copy TCGplayer. Picked on 5 Dec:
- **Ranked average.** After the outlier rule, each condition's CardTrader price is a ranked average of its
  listings, cheapest first: with n listings the cheapest weighs n, the next n-1, down to 1. Lugia $150, $150,
  $150, $155, $200 gives $154 (mean $161, median $150). Replaces the median. Set aside: weighting by copies for
  sale (can be added later).
- **Listing margin.** `cardtrader.learn_gap()` stays (median of TCGplayer / CardTrader over printings both price,
  at least 20, kept between 0.5 and 1, app_meta `cardtrader_gap`, learned at the start of `prices.apply_all()`).
  It is applied **only to a printing with no sales price** (no TCGplayer or PriceCharting price; most Chinese): CardTrader's price
  and condition prices times the margin, marked as an estimated sale (`listed` keeps the listing price). Where
  TCGplayer has a price, CardTrader counts unchanged.
- **TCGplayer counts twice** in a printing's average and in each condition's (`prices.WEIGHT`), as built.
- **Kinds.** Each source has a kind: TCGplayer and PriceCharting = Sales, CardTrader = Listings (Estimated sale
  when the margin applied), typed = Your price, trade price = Trade price.
- **Screens** ([wireframe](../specs/wireframes/condition-prices/source-labels-wireframe.png)), no math on screen:
  Every price tags each source Sales / Listings / Estimated sale; the chip says the kinds ("Average $145.26 ·
  1 sales price, 1 listing", "Estimated sale · from CardTrader listings"); trade review shows a small line under
  each price ("sales + listings", "estimated sale"...). The Find preview is the card page. Data sources: nothing
  about the margin (too much detail there, 5 Dec); the built gap sentence goes. "listed $X, N% off to
  match TCGplayer's sales" goes. By condition keeps its percentages ("80% of Near Mint") as built.
  CardTrader's note is "Near Mint, N listings, N left out · today", never the listed price.
- **Explainer** ([docs/how-prices-work.md](../how-prices-work.md)): sources, outlier rule, ranked average,
  shares, margin, weighted average, with the Lugia and Umbreon examples. Kept in step with the spec.
- Tests: ranked average on the Lugia listings; margin applied with no TCGplayer price and not with one; chip and
  tags; trade review line.

## Added 5 Dec: Near Mint from played listings

Japanese cards often had no CardTrader price: we already ask for the card's language only, but CardTrader has no
condition filter and sends the cheapest 25, which can all be played copies. Her go (5 Dec 19:32Z): with no Near
Mint listing, Near Mint = the best played condition's ranked average / its condition share (LP before MP before HP
before DMG), stored as `{"from": "LP"}` on the NM entry. Every price's note: "Near Mint from Lightly Played
listings". UI/UX: text only, in that note.

## Added 12 Dec: outliers judged at Near Mint value

PR 149's test run left out 2,143 listings over 757 cards. Cause: the yardstick mixed conditions, so when the
cheapest 25 were mostly played copies the middle was a played price and Near Mint listings looked far off (a test
spread lost 5 of its 8 Near Mint listings). Fix: each listing is judged at price / condition share. Umbreon
still loses its $12,235 listing.

## Added 12 Dec: CardTrader on cards you open but don't keep

Picked 12 Dec 02:48Z ("Add to #137 after this test"). Her question: why can't pricing come through when
searching or previewing? Today CardTrader is read only for kept cards (stash, chases, followed Pokémon, scans
waiting), so a Chinese card opened from Find shows nothing.
- **What changes.** Opening a card page (a Find preview of a stored card opens its page) for a card with no price to
  show queues a background short run for its set (`updater.start_sets`, as after an add), which reads CardTrader
  through `sites.client()`, never during the page load. One read per card per day; the queue takes turns at
  CardTrader's 1 request a second, behind the price update. Built 12 Dec as a set run rather than one blueprint
  request: it reuses the matching, blueprints and outlier rule as they are.
- **Previews (12 Dec, her picks).** A Find preview of a set that isn't loaded can't be matched (CardTrader needs the
  stored card), so every preview opened (her second pick: not only ones with no price) loads the set from TCGdex in the background (`_ensure_card`, as adding
  does; nothing goes in the stash), then asks CardTrader. Shown as "Checking CardTrader…"; the poll follows the
  preview's redirect to the card page once the set is in. A set TCGdex can't give: "No price found".
- **Kept for a day.** The card is kept as "opened" for 24 hours (new `opened_cards` table: card_id, opened_at; a DB
  step), so its quote and price aren't pruned at once. After a day it's dropped like any card nobody keeps.
- **On screen.** While the read waits, the price area says "Checking CardTrader…" and refreshes itself every few
  seconds (htmx), as scan tiles do; then it shows the price, tagged Listings or Estimated sale. With nothing found
  it says "No price found" with Search CardTrader. No new buttons.
- **Limits.** Set not matched on CardTrader, or card number not found: no read, "No price found" at once.
- Wireframe: [card you don't keep](../specs/wireframes/condition-prices/unkept-card-wireframe.png).
- Tests: opening queues one read and never waits; a second open the same day doesn't ask again; the price
  shows after the read; pruned after a day; no read for an unmatched set.

## Added 12 Dec: explainer on Data sources

- Her ask: Data sources › Prices explains how card prices are calculated. A closed "How card prices are
  calculated" section above About, six short plain-language points (no equations), and a link to
  docs/how-prices-work.md for the full version.
- Test: the section and link show on Data sources.

## Added 12 Dec: review fixes

- "Checking CardTrader…" ends even when the short run breaks (marked in a finally), and gives up after 10 minutes.
- The price box's 4-second refresh (HX-Request) doesn't save Recently viewed again.
- No worse condition is priced above Near Mint, in CardTrader's condition prices and in the averaged ones.
- Adding a mainland Chinese card (and a link or price on one) starts its short run, as for other cards; it was
  skipped (`source IS NULL`), so it waited for Update prices (her CBB2C-0605).
- A card added with no TCGCSV quote keeps the TCGCSV price the batch and card page showed (its set's file or its
  TCGplayer product) as its quote, so My Stash shows it at once (her neo2-1: set not matched to TCGplayer's yet).

## Notes

- Built 4 Dec 2026. A condition's price is stored to the cent, so a copy counts at the amount shown (a $0.18
  card's LP copy counts $0.14, not $0.144).
- Near Mint always counts at the printing's price itself (share 1), so the Home change and value chart read
  history the same way as before; other conditions use today's condition share on past prices.
- An older test fixed the old rule (Damaged at $0, LP at full price) and one used €1, €2, €9 listings, where €9 is
  now an outlier; both were updated to the new rule, not loosened.
- Phone-width check: card page Every price with a TCGplayer and a CardTrader source, LP copy, dark theme.
