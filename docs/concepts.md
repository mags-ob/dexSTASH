# Concepts

<!-- A living record of the concepts for this product: terms, rules,
     constraints and assumptions. Update it whenever the solution changes, in
     the same pull request as the work. Name the issue where a concept came
     from. No approval step. -->

Drafted from [docs/specs/](specs/README.md) and [rules/core.md](../rules/core.md).

## Terms

Use these names, exactly as written, in requirements, designs, screens, data and code, so everyone means the same thing.

**Data fix**
A standing correction to downloaded card data: one JSON file in `data-fixes/` that picks a type from a fixed menu,
never code. It ships with each release and, with the switch on, comes from GitHub a day after it's merged. What
you set by hand always wins. ([data-sources.md](specs/data-sources.md))

**Collection**
Everything one install holds. One install holds one collection, shared by every login. ([my-stash.md](specs/my-stash.md))

**My Stash**
The cards the household owns. ([my-stash.md](specs/my-stash.md))

**Copy** (a line in the stash)
One card, one printing and one condition, with a quantity of one or more. The same card in two printings or
conditions is two lines. ([my-stash.md](specs/my-stash.md))

**Release notes**
What changed in a version, as written in `CHANGELOG.md`: a summary and New, Fixed and Changed for collectors,
then Technical. Shown on Account, and on Home after an update. ([accounts-and-setup.md](specs/accounts-and-setup.md))

**Printing**
A way a card was printed, such as Normal, Holo or Reverse Holo. Offered only when the card data says the card
comes in it. ([my-stash.md](specs/my-stash.md))

**Condition**
TCGplayer's scale: Near Mint, Lightly Played, Moderately Played, Heavily Played, Damaged. ([my-stash.md](specs/my-stash.md))

**Condition price**
What a copy in one condition counts at. A source's own price for that condition (CardTrader's, from its listings)
when it has one, otherwise its Near Mint price times the **condition share**: Lightly Played 80%, Moderately
Played 60%, Heavily Played 30%, Damaged 25% (rules of thumb from price guides, not a standard). Averaged over the
sources like the main price.

**Listing margin**
How far CardTrader's asking prices sit above TCGplayer's sales prices, learned at each price update from the
printings both price. Used only for a printing with no sales price (most Chinese cards): CardTrader's price is
lowered by it and shown as an **estimated sale**. ([prices.md](specs/prices.md))

**Price kind**
What a source's price is: Sales (TCGplayer, PriceCharting), Listings (CardTrader), Estimated sale, Your price or
Trade price. Shown as a tag beside each source. ([how-prices-work.md](how-prices-work.md))

**Ranked average**
CardTrader's price for a condition: its listings averaged with the cheapest counting most (of n, the cheapest
weighs n, the dearest 1). ([how-prices-work.md](how-prices-work.md))

**Chase**
A card, or all cards of a followed Pokémon or artist, the household is looking for. A chase is for the whole
card, any printing. ([chases.md](specs/chases.md))

**dexGRID**
The daily Pokémon puzzle, with its own tab: a 3×3 grid, the same for every login on a day, that each login fills on its
own. ([dexgrid.md](specs/dexgrid.md))

**Rule** (dexGRID)
What a row or column of a dexGRID asks for, such as Fire type, Gen 4 or Doesn't evolve. ([dexgrid.md](specs/dexgrid.md))

**Square** (dexGRID)
Where a row and a column of a dexGRID meet; it takes one Pokémon that fits both rules. ([dexgrid.md](specs/dexgrid.md))

**Streak** (dexGRID)
Days in a row a login has filled at least 3 squares of the day's grid. Solved means all 9. ([dexgrid.md](specs/dexgrid.md))

**Art**
One picture of a Pokémon or by an artist, across every language and set it was printed in: cards with the same
illustrator and the same illustration (matched on the picture without its frame and text), plus hand fixes. A
rainbow or gold version of the art is in the same art, as a card of its own with its own printings. A followed Pokémon's or artist's page is a grid of arts.
([chases.md](specs/chases.md))

**Merge arts**
Joining two or more arts into one by hand, in edit mode on that grid. The app picks the cover (English, else the
earliest). Not this art takes one card back out. ([chases.md](specs/chases.md))

**Binder**
A named group of copies a person can share. ([binders.md](specs/binders.md), [sharing.md](specs/sharing.md))

**Pocket**
One sleeve on a binder page. Pockets count from the first page on, so a change of pockets a page keeps each
pocket's number and the pages reflow. ([binders.md](specs/binders.md))

**My order**
A binder's own order: each copy sits in the pocket someone put it in, gaps kept. A binder is in set and number
order until its first Arrange, then always in My order; Lay out does any re-sorting. ([binders.md](specs/binders.md))

**Not placed yet**
A copy that's in a binder but has no pocket in My order. It counts toward the binder's cards and value.
([binders.md](specs/binders.md))

**Chase pocket**
An empty pocket saved for one exact card and printing you don't have yet. It fills when that printing is added
Not in a binder; it counts toward neither cards nor value. ([binders.md](specs/binders.md))

**Picture pocket**
A block of pockets on one page filled by a picture (a card's, Pokémon art, or your own), with Art by and Found on
kept beside it. A binder's **cover** is a picture too. ([binders.md](specs/binders.md))

**Section**
A named run of pages in a binder, moved with its pages. It always starts on a left page, so it opens as one
spread, and it may cover pages with no cards yet. ([binders.md](specs/binders.md))

**Spread**
Two facing pages of an open binder. Page 1 is on the right in most binders (alone on the first spread), or on
the left. ([binders.md](specs/binders.md))

**Piles**
How a scan batch's photos are sorted on its screen (#62): **To review** (no match, or an unsure match not yet
answered), **Matched** (a sure or answered match), **Added**, **Duplicates** (every photo matched to the same card
and printing on the same side, added ones included; shown only once every photo is read), **Reading** and
**Removed** (Put back still works). A trade adds **No price**. ([scanning.md](specs/scanning.md))

**Completed**
A scan batch whose every photo is added or removed (it was called Finished). ([scanning.md](specs/scanning.md))

**Inactive batch**
A scan batch with something left to review that nobody has changed for 24 hours. The Scan tab lists it under
Inactive batches; any change to it brings it back to To review. ([scanning.md](specs/scanning.md), #62)

**Batch value**
A scan batch's running total: every matched card's price times quantity, cards already added included, with how
many cards are matched and how many have no price. A trade has a total per side instead. ([scanning.md](specs/scanning.md))

**Trade scan**
A scan batch for a trade with someone, named "Trade with <name>". It has two sides named after the two people:
yours (the cards that leave your stash, each pointing at the copy that leaves) and theirs (the cards that join
it). Both people agree on the Agree page, then **Finish trade** makes the swap; the other person's name is kept
only in each card's history. ([scanning.md](specs/scanning.md), #81, #62)

**Trade invite (live link)**
A link (`/t/<token>`) and a 6-character code that let the other person in a trade join on their own phone, with
no login. The first phone to enter the code is the only one it works on. They see both sides and add, review and
agree only on their own side. It ends after 4 hours, when the trade is finished or deleted, when a new invite is
made, or after 10 wrong codes. ([scanning.md](specs/scanning.md), #62)

**Guest active**
The other person's trade screen is open (it checked in within the last 15 seconds). While they're active their
side's cards are theirs to change: the owner's phone shows them on a look-only **View** page. Once they leave, the
owner changes both sides. ([scanning.md](specs/scanning.md), #62)

**Host**
The person who runs dexSTASH on their own server. The first account is the admin.

**Price source / price quote**
A source writes quotes to `price_quotes`; the shown price comes only from `prices.resolve`. ([prices.md](specs/prices.md))

**Database step**
A numbered `_step_N` in `app/db.py` that changes the database and raises `LATEST`. Older versions won't start on
a database a newer one has changed.

**Catalog database**
`dexstash-catalog.db`: data that can be downloaded again (card lists, price quotes, the card catalog). Never backed up.

## Rules

Behaviour the product must enforce, and the basis for acceptance criteria and tests.

- **Your data stays yours:** a database change never deletes or rewrites what someone typed, collected or uploaded
  without a backup first; shared links show only what the owner chose to share.
- **Backup before upgrade:** every upgrade backs the database up first.
- **One price path:** a shown price comes only from `prices.resolve`.
- **One outside path:** every request to another site goes through `app/sites.py`, which sends the honest
  User-Agent and honours the site switches. A new optional site starts switched off.
- **Speed first:** searches and page loads come before background work.

## Constraints

Limits on what the solution may include or claim. Do not design or build outside them.

- **The core rules** in [rules/core.md](../rules/core.md): nothing personal, no secrets, respect data sources,
  licence and credit, people's data stays theirs.
- **Free to run:** no feature may require a paid service; a paid source is always optional.
- **No scraping:** pages on TCGplayer and PriceCharting are refused in `app/sites.py`.
- **Downloaded data is never committed:** card data, pictures, sprites, text, prices and models.
- **Stack:** Python, FastAPI, Jinja with htmx, SQLite, Docker; no front-end framework and no JavaScript build step.
- **Licence:** AGPL-3.0.

## Assumptions

Guesses that aren't stated in the issues. Check with the maintainer, then move the answer into Terms, Rules or Constraints and remove it here.

- **Binder:** defined here from the sharing spec's wording; check it against the app.
