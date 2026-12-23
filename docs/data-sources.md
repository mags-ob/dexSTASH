# Data sources

What each part of Account › Data sources does, in full. Data sources opens as a list: Check for updates, then one
row per area (Cards, Prices, Price sources, Pictures, Scanning, Settings and the Activity log), each with a
one-line status. A row's status is orange when something needs you, like a missing key, and red when something
failed. Tap a row for that area's page. The app's About boxes give the short version and link here.
[NOTICE.md](../NOTICE.md) credits each source and its terms.

## Check for updates

Looks for new and changed sets on TCGdex and in the Chinese sets, new cards of the Pokémon you follow, and new
sprites, and adds new sets to Enhanced Search. Missing and borrowed card pictures are looked for again. The nightly
update checks for updates too, before it updates prices.

## Cards

Sets and cards come from TCGdex, free with no account, stored when a set is first used. Mainland Simplified Chinese
sets come from PTCG-CHS-Datasets (personal, non-commercial use only; never shared or put in the app's code), so Find
and Scan know all their cards. Loading them downloads about 26 MB from GitHub once, keeps the sets (about 2 MB) and
deletes the rest. Check for updates downloads them again only when they've changed.

Find keeps its own copy of TCGdex's card list, one language at a time: the first search in a language fetches every
set in the background, one a second, and the nightly price update fetches new and grown sets. Once a language has
every set, Find and the scanner's close matches search that copy instead of asking TCGdex. It's in the downloaded
data, not in backups.

The printed set codes the scanner reads (like POR or SVI) are made from the TCGdex card database. They're part of the
app and update with it.

## Pokedex, descriptions and sprites

- **The Pokédex:** Find's "Don't know the name?" and the evolution lines on Pokémon sets use PokéAPI's free Pokédex
  files on GitHub (about 9 MB, kept in `data/pokeapi`).
- **Descriptions:** each Pokémon's "Origin" from Bulbapedia, which says what it's based on, so Describe can find it by
  more words (a sea bird, a teapot…). Optional. It fetches about one page a second (around 20 minutes for every
  Pokémon), picks up where it stopped, and is kept on your server only. Bulbapedia's text is CC BY-NC-SA 2.5, for
  personal use.
- **Sprites:** the app's colours come from a Pokémon's sprite, and Home shows it. Each login picks its Pokémon under
  Account › Theme. They come from PokéAPI's free sprite collection on GitHub (every Pokémon plus their shiny versions,
  about 4 MB), each downloaded once and kept on your server. They're Nintendo and Game Freak artwork, so they never go
  in a public repository.

Download missing fetches only what isn't here; nothing updates by itself.

## Prices

Prices are kept for the cards you have, chase, follow or added a link or price to. Each printing's price is the
average of every source that has one for that printing:

- TCGplayer's market price (else its mid) from TCGCSV, a free daily copy of TCGplayer's prices, or from TCGdex for
  printings TCGCSV doesn't have.
- CardTrader's Near Mint price, with a token: the ranked average of the Near Mint listings in the card's language (of
  the cheapest 25 or so its API sends), the cheapest counting most. With no Near Mint listing, it's worked out from
  the best played condition's listings. A listing that doesn't
  say its language is left out. A listing for the whole card counts only for the card's one Normal or Holo printing.
  One request a second, through CardTrader's own API.
- A price you typed for that printing.

The range shows the lowest and highest. Cardmarket's prices aren't used; Search Cardmarket still opens its page.

A downloaded price far above the others (over 20 times and over $20 more than TCGplayer's) is left out. A printing
you have or chase with no price of its own uses ≈ its closest printing's, marked wherever it shows. A card you add or
import is priced straight away from its set. Links you paste are saved for you to open: dexSTASH never reads
TCGplayer's or PriceCharting's pages.

## API keys

These are on Data sources › Price sources, under the price sources. Keys are for sites' official APIs, so
dexSTASH can read their prices without reading their pages. A key is stored
encrypted with this install's secret key, in `data/api_keys.json` next to the database but not in it: backups,
restores and exports never hold one, and it's never shown again after you save it, only its last 4 characters. Only
the person who set up dexSTASH sees this section.

CardTrader takes a key. PokemonPriceTracker and PriceCharting show as coming soon and take no key yet, because
they haven't been tested. A PriceCharting key saved by an earlier version was removed, along with PriceCharting's
current prices, so they no longer count in a card's price; their price history stays. eBay's own sold-price API isn't
open to new apps, so it has no row; Search eBay sold on a card page is a link and stays. TCGplayer isn't issuing new
API keys, and its prices already come from TCGCSV, so it has no row here.

## Sites on and off

Each site's switch sits beside what it feeds: Chinese card datasets under Cards › Card sets, Bulbapedia under Cards ›
Pokémon data, and Limitless TCG under Pictures. Flipping one saves it straight away. The app only contacts a site
while it's on. Off, nothing is sent to it, not even from your phone: its pictures
aren't shown. Turning a site off deletes nothing. Pictures, Chinese sets and descriptions you already have stay as
they are, and are read again once you turn it back on.

Always on: TCGdex (sets, cards and pictures), TCGCSV (TCGplayer's daily prices and product pictures), PokéAPI
(Pokémon names, the Pokédex and sprites), the European Central Bank (exchange rates) and, with a token, CardTrader's
API. A new install starts with these switches off. TCGplayer and PriceCharting links only open in your browser.

## Pictures

Counts the cards you have or chase that have any picture. A small copy of each is kept, so grids load fast, and the
cards of Pokémon and artists you follow get one too, a few at a time. A card with no picture of its own borrows
TCGplayer's, your link's, the same art in another language, your photo, or your scan. Check for updates and the
nightly update look again once a week. This runs by itself.

Chinese card pictures come from GitHub once, full size for cards you have. Photos you added yourself are always kept.

## Scanning and Enhanced Search

With the separate scanner, scan photos are read, compared and looked up in their own container (`dexstash-scanner`),
so the rest of the app stays quick while a batch reads.

Enhanced Search compares a photo with fingerprints of the card pictures of every set in English, Japanese and
Chinese, for photos whose text doesn't settle it. You start it on a photo with its Enhanced Search button.

Turning it on downloads the picture model once (about 335 MB), then fingerprints every set in the background. The
first run is long: the Chinese sets take about 10 minutes, English and Japanese a couple of hours each. Pictures are
downloaded one at a time (about 1 GB in all) and not kept; only the fingerprints are (about 60 MB). Check for updates
adds new sets.

The model only loads while it works and unloads after some idle minutes. What it learns from your confirmed scans is
a small fingerprint each, never the photo.

## Data fixes

Downloaded card data sometimes has mistakes: a set with the wrong name, a set matched to the wrong TCGplayer set,
or two different pictures joined as one art. A data fix is a small file in dexSTASH's repository that corrects one
of them. Fixes come with each release. Turn on **Get newer fixes from GitHub** to also get fixes merged since your
release: they're read each night and start working a day after they're merged, so a mistake can be taken back
first. Nothing else is sent to GitHub, and no account is needed.

Fixes are applied again after each Check for updates and each night, because a download can bring a mistake back.
Anything you set yourself always wins, and the fix shows **Your choice**. Each fix has its own page, where you can
turn it off; that puts back what the source had. **Turn all on** and **Turn all off** change every fix, after
**Apply**. With **Turn on new fixes by themselves** off, new fixes arrive off and marked New.

**Needs a fix** lists your sets that aren't matched on TCGplayer or CardTrader, and sets with no price source.
Tap **Find a match**, type any words from the set's name, tap the right one, then **Save match**. Saved matches
are listed under **Matched by you**, each with **Undo**.

## Activity log

What the app and the scanner did in the background (price updates, links, pictures, scans, set loads, backups) and
every warning or error, kept on your server for a few days and never with passwords or keys. Copy last hour puts it
on the clipboard, ready to paste into a chat.
