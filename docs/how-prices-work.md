# How prices are worked out

This page explains, in plain words and a few equations, how dexSTASH turns what each price source says into
the one price you see on a card. The app itself shows only short labels ("Sales", "Listings", "Estimated
sale"); the math lives here. The exact rules are in [the prices spec](specs/prices.md).

## 1. Where prices come from

| Source | What it is | Label in the app |
| --- | --- | --- |
| TCGplayer (through TCGCSV, else TCGdex) | Market price, worked out by TCGplayer from recent **sales** | Sales |
| PriceCharting (paid key; coming soon, not used yet) | Ungraded price from **sales** | Sales |
| CardTrader (your key) | What sellers are **asking**: about the cheapest 25 listings per card | Listings, or Estimated sale (see 4) |
| Your price, a PriceCharting price you typed | Typed by you | Your price |
| Trade price | Added in a trade; used only while nothing else prices the card | Trade price |

Every source counts; none is preferred. Each keeps its own price history.

## 2. CardTrader: from listings to one price

CardTrader sends listings in every condition mixed together. Only listings in the card's language and
printing count; graded and sealed ones never do.

**Leave out the outliers.** First put every listing (any condition) at its Near Mint value, its price divided
by its condition share (section 3), so cheap played copies don't make Near Mint ones look far off: a Lightly
Played $8 listing counts as $10. Sort those and take the middle one, *m*. With an even count, take the lower of
the two middle ones, so one huge listing can't pull it up. Keep a listing only when

    m / 3  ≤  Near Mint value  ≤  3 × m

Listings with no condition are left out too. Both counts show in the price run summary.

**Ranked average, per condition.** Group what's left by condition (Mint and Near Mint = NM, Slightly
Played = LP, Moderately Played = MP, Played and Heavily Played = HP, Poor = DMG). Within a condition, sort
cheapest first. With *n* listings, the cheapest gets weight *n*, the next *n − 1*, down to 1 for the dearest:

    CardTrader price = (p1 × n + p2 × (n − 1) + … + pn × 1) / (n + (n − 1) + … + 1)

Cheaper listings are where cards actually sell, so they count most, but a dearer listing still nudges the
price.

*Example: 5 Lugia listings, $150, $150, $150, $155 and $200.*
(150×5 + 150×4 + 150×3 + 155×2 + 200×1) / 15 = 2310 / 15 = **$154**.
For comparison, the plain average is $161 and the median $150.

**No Near Mint listing?** CardTrader sends only about the cheapest 25 listings, so sometimes they're all played
copies (often for Japanese cards). Then Near Mint is worked out from the best played condition there is, using the
shares in section 3 backwards:

    Near Mint = played condition's price / its share

*Example: Lightly Played listings average $8, so Near Mint = 8 / 0.8 = $10.* Every price says "Near Mint from
Lightly Played listings".

## 3. Conditions with no price of their own

Only CardTrader gives a price per condition. For every other source, and for a CardTrader condition with no
listings, the condition's price is a share of Near Mint:

| NM | LP | MP | HP | DMG |
| --- | --- | --- | --- | --- |
| 100% | 80% | 60% | 30% | 25% |

## 4. The listing margin (estimated sale)

Listings sit above what cards sell for. Each price update learns by how much, from every printing that has
both a TCGplayer price and a CardTrader price (at least 20 of them):

    margin = median of (TCGplayer price / CardTrader price)

It is kept between 0.5 and 1, so it never lowers a price by more than half and never raises one.

English, Japanese and Chinese cards each get their own margin once at least 20 cards of that language have both
prices; until then they use the margin of all cards together. A CardTrader Near Mint price worked out from played
listings (no Near Mint listing) isn't used to learn the margin.

The margin is used **only for a printing with no sales price** (no TCGplayer or PriceCharting price: most Chinese and some Japanese cards):

    estimated sale = CardTrader price × margin

That price is labelled "Estimated sale". Where TCGplayer has a price, CardTrader counts at its own price,
unchanged, labelled "Listings".

*Example: margin 0.85; a Chinese card's CardTrader price is $20.00, so its estimated sale is $17.00.*

## 5. The price you see

For each printing and each condition, take each source's price (from 2 to 4) and average them. TCGplayer
counts twice, because its price comes from sales:

    price = (2 × TCGplayer + CardTrader + PriceCharting + your price) / (2 + 1 + 1 + 1)

counting only the sources that have a price. A downloaded price more than 20 times and more than $20 above
TCGplayer's (or the lowest, with no TCGplayer price) is left out and shown as left out. A typed price always
counts.

*Example: Lugia, TCGplayer $140.89 and CardTrader $154.00:
(2 × 140.89 + 154.00) / 3 = **$145.26**.*

The card shows the range of its sources as the big number and, under it, which kinds made it up, for
example "Average of 1 sales price and 1 listing".

## 6. Cards you don't keep

Prices are kept for cards in your stash, chases, followed Pokémon and scans. A card you only open shows TCGplayer's
price from its set's file. If that's empty (most Chinese cards), the app reads CardTrader for it in the background
and keeps the price for a day: the card says "Checking CardTrader…" for a few seconds, then shows the price. Any card
you open from a set the app hasn't loaded yet has its set loaded first (a few hundred small rows), so it then opens
as a normal card page.

## 7. Your copies

Each copy counts at its printing's price for its condition, in the stash's worth, set values and Home. A
printing you have with no price borrows the closest printing's, marked "≈". Prices are stored in US dollars
and in your currency, converted at the European Central Bank's rate of the day.
