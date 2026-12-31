# Sets and search

## Purpose

Find any Pokémon card quickly from a phone, by name in any language, number, set or a description, and open
it on a page that says what it is, what you have of it and what it's worth.

## Behaviour

### Find

1. With no language picked (the default), Find searches English, Japanese and Chinese (Taiwan and Hong Kong
   sets from TCGdex plus the mainland sets stored here) at once and shows one tile per art: the same
   illustration by the same artist in any language (see [chases](chases.md)). A tile's picture is the English
   card when there is one, else the Japanese, else the Chinese; EN, JA and ZH tags on it show the languages the
   art is printed in, filled when you have a card in that language; ✓ when you have any. With Best match, arts
   come newest set first across the languages (each set ranked within its own language). A line says how many
   arts and cards were found, and a tap opens the cover card. The arts are the picture-matched ones (Enhanced
   Search); without them, cards of the same Pokémon by the same artist group (mainland Chinese cards stay
   alone then). A card in no art is a tile of its own. Japanese and Taiwan Chinese are left out until their card
   catalog is here (the page says so); English is searched as one language always was (#95).
   A language is picked only in the Filters Language group (English, Japanese, Chinese or Korean; nothing is
   ticked by default). A picked language shows as a chip under the search box with ✕ (back to every language),
   counts on the Filters badge and sticks between searches. English, Japanese and Chinese still show one tile
   per art, with that language's card as the picture; Korean shows its cards one by one.
   A tile's set line is the set code and number in every language ("SV8a · 054/106", "SSP · 054/191"): a
   Japanese or Chinese set's own code, an English set's printed code from the scanner's list (else its id),
   with the printed total only after a plain number. Find's set results and the card page and preview show a
   Japanese or Chinese set by its code too; English sets keep their names (#95).
2. A search can be a name, a number (`125`), a number with its printed total (`125/197`), or both
   (`charizard 125`). Accents and case don't matter.
3. An English Pokémon name also finds the card in the searched language, from PokéAPI's names list, so
   "Pikachu" finds ピカチュウ.
4. Smart words become filters, each shown as a chip with ✕: printings (holo, reverse holo, 1st edition),
   stamped, shiny, full art, vintage, set names, and others. Unknown words stay in the name search.
5. While typing, close Pokémon, set and artist names are suggested (by spelling and by sound); a suggestion never
   changes the search by itself. One misspelt word of an artist's name (4 letters or more, such as a surname) is
   enough to suggest that artist, here and in "Did you mean".
6. Filters: set, rarity, kind (Pokémon, Trainer, Energy), owned or not, tag, who added it. Sorts: best match
   (the default), Number, Name, Price high to low, Price low to high, Newest set, Oldest set.
7. Results show 24 at a time, up to 400. A rarity or kind filter, or a smart word that needs each card's
   details, asks TCGdex about at most 96 cards that aren't stored here (newest sets first), with the page's quick
   try. When that left cards out, scrolling to the end of the results checks 96 more each time, up to 4 steps (#123).
   When TCGdex can't be reached, Find says "Couldn't reach TCGdex. Try again in a minute." and the detail goes
   to the Activity log.
8. A search can be saved with a name (up to 30 per login) and runs again from a chip under the Find box. A
   saved search keeps the words, language, set, filters and sort.
9. Once a language's whole card list is in Find's card catalog (fetched in the background the first time
   someone searches in it, and checked nightly for new sets), searches and the rarity and kind filters are
   answered locally. Until then Find asks TCGdex. `DEXSTASH_CARD_INDEX=0` always asks TCGdex.
   Each card's artist, Pokémon and rarity come with its set when TCGdex's GraphQL answers; when it doesn't
   (since Nov 2026 it fails sets with a missing field, and has no Japanese or Taiwan sets), they're fetched one
   card at a time in the background, once, and kept when the set is fetched again. A field GraphQL refuses
   (rarity, since Dec 2026) is left out of set requests for a day, so a set still comes in one more request. Taiwan cards take their
   Japanese twin's Pokémon, else the one their Chinese name names. Arts are grouped again when that finishes (#95).
10. Prices on results come from stored prices only; a page never fetches one (see [prices](prices.md)).
    An empty Find shows Recently viewed, the cards this login opened last (per login since #120), as picture and
    name only, with no price line (#66).
    Above it, an empty Find shows Recent searches (#120): this login's last 9 searches that found something and
    set pages opened, newest first, three across. Each tile has an icon (words, set or artist), the search, a grey
    line for its language and filters, and ✕ to remove it; Clear all removes them all. A tile runs the search
    again with its words, language (the one Find used), set, filters, sort, tag and Artist chip. The search is
    kept as Find read it: a misspelt set name read from the words is kept spelt right, a misspelt set name alone is
    kept as the set it found. The same search again moves to the front. A search that found nothing, a search
    made to fix a scan or an import, and a deeper step of a search already shown aren't kept. Up to 30 are kept,
    in `user_prefs`. Removing a login removes its recent searches, recently viewed cards and settings.
    Spelling help (#120): when no set's name contains what was typed, sets whose name is a close spelling of it,
    words in any order, show at the top as Sets (the same cutoff as a set name read from the words; checked with the
    same quick check as the suggestions as you type, so a search stays as quick as before, #152). "Did you
    mean" offers one name, the closest Pokémon, set or artist (an exact name gives none; a Pokémon wins a tie),
    saying "(set)" or "(artist)". The suggestions as you type offer close Pokémon, set and artist names, from
    lists already kept here only: typing never asks another site.

### Don't know the name?

11. Describe finds a Pokémon from words like "blue turtle with cannons": the words are matched against its
    English Pokédex entries, genus, colour, shape and types, with colour and type chips to narrow it. Words
    the household adds to a Pokémon are searched too. There's no AI model; the data is PokéAPI's.

### Previews and the card page

12. A result opens a preview of the card before it's stored: picture, printings, price, and buttons to add or
    chase it. A card from a stored set opens its own card page instead. When TCGdex doesn't answer for a
    preview (or a set preview), the page says "Couldn't load this card" (or set) with Try again and Back, and
    the reason goes to the log; it's sent with `X-Dexstash-Page`, so the phone's offline helper doesn't swap it
    for "Can't reach your server" (#77).
13. The card page shows the card's picture (tap for full size), set, number, rarity and printings, its
    prices per printing with where each came from (see [prices](prices.md)), what the household has of it
    (by printing and condition) with add and remove, binders, tags, notes, the Chase box when chased, links
    out to shops and price sites, prices or links typed by hand, and the history of who added and removed
    copies. Under the name, set and rarity (above the price), a chip for each language the card's art is printed
    in (English, Japanese, Chinese), on every card page and preview, followed Pokémon or not: outlined in the
    language's colour, filled when you have a card in that language, the card's own ringed. A tap opens that
    language's card (the one you have, else English, else Taiwan, else mainland). A card in one language shows its
    one chip. Korean and other languages show none (#95). Under the chips, "Why these are one art" ("Why this
    card is on its own" for one chip) opens a sheet listing every card in the art: language, set and number,
    artist, rarity, where the picture it was matched on came from, how alike it is to the card it joined through
    and to the cover, and the rule and bar that joined it. A card under its bar against the cover is flagged.
    Copy report copies the same as plain text. It groups the Pokémon again from the stored fingerprints, so it
    loads only when opened, and says when the stored art differs (#131).
    A tag chip opens Find with every card tagged with it, except the artist's automatic tag, which searches
    Find for the artist's name, the same as typing it (#67). The artist's tag is the automatic tag whose name
    is on TCGdex's illustrator list kept here; the card page never asks TCGdex for it.
    A name typed in Find counts as an artist when it is a whole artist's name and not a Pokémon, digits
    included ("5ban Graphics").
14. A Japanese or Chinese card shows its English name beside its own, and its set's English name, when one
    is known (TCGCSV's or CardTrader's set lists, or the app's own list). A name is never machine-translated.
    Data sources › Settings picks which names show on Japanese and Chinese cards.
15. A card with no picture of its own borrows one: TCGplayer's product picture, a linked page's, the same art
    in another language, or the household's own photo or scan.
16. A card that no source has (a mainland Chinese promo, say) can be added by hand with its set code, number
    and name, and edited or deleted later.

### Sets

17. Adding a set stores all its cards from TCGdex (for Chinese, the Taiwan and Hong Kong sets first, then
    mainland). A set's preview can be browsed before it's stored.
18. A set page shows every card in number order as tiles, with what you own and ★ on chased cards. Its
    filter picks a rarity, and its sort is Value (the dearest printing first, the default), Number or Name,
    kept per login. A card with no stored price shows the set's TCGplayer list price for the Value sort.
19. Typing numbers on a set page adds cards quickly (see [My Stash](my-stash.md)).
20. A Pokémon's or artist's page is one grid like a set page, with the same Value, Number and Name sorts (see
    [chases](chases.md)). It isn't split into rows by era.

### Searching from Scan and Import

21. When a scanned photo or an import row needs its card picked by hand, Find opens with the photo or row
    carried along, and "Use this" on a result picks it and returns there.

## Rules and limits

- A set with no logo shows its code once. On phones under 360 px wide, a set page's sort switch takes its own row (#124).
- Searches and page loads come before background work.
- Japanese, Chinese and Korean text never goes into a search on another site; links out use the English name
  or the number.
- Smart words, spelling help and Describe use plain text matching only.
- Nothing on these pages is fetched from a site that's switched off.

## Interfaces

- Pages: `/search` (Find) with `/search/more`, `/search/prices`, `/search/suggest`, `/search/saved`, `/search/recent`,
  `/search/add`; `/describe`; `/preview/{lang}/{card_id}`; `/set-preview/{lang}/{set_id}`; `/sets` and
  `/sets/{set_id}`; `/cards/{card_id}` and its actions; `/cards/new` (a card added by hand); `/find/use`.
- Code: `app/search.py`, `app/card_index.py`, `app/smart.py`, `app/spelling.py`, `app/names.py`,
  `app/describe.py`, `app/saved_searches.py`, `app/recent_searches.py`, `app/recent.py`, `app/english.py`, `app/handmade.py`,
  `app/catalog.py`, `app/tcgdex.py`, `app/display.py` (`set_grid_view`), `app/routes/search.py`,
  `app/routes/sets.py`, `app/routes/cards.py`.
- Tables: `sets`, `cards` (the household's file), `index_sets`, `index_cards`, `index_names` (catalog),
  `user_prefs` (saved searches, recent searches, set sort), `card_views` (recently viewed, per login).
- Related specs: [My Stash](my-stash.md), [chases](chases.md), [prices](prices.md),
  [data sources](data-sources.md), [scanning](scanning.md).

## Open questions

- Find, My Stash and Chases each have their own search box and filters; making them alike is planned.
