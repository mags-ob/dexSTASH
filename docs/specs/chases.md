# Chases

## Purpose

Keep track of the cards the household is looking for: single cards, every card of a favourite Pokémon, or
every card by a favourite artist, with what they cost now and how that's moving, and celebrate when one joins
the stash.

## Behaviour

### Chasing a single card

1. Any card can be chased from its card page or a search preview, in any language. Chasing a card from a
   preview stores its set first.
2. A chase is for the whole card, any printing. It records who added it and when.
3. A chased card shows ★ on its set page.
4. A chased card's page has a ★ Chase box: up to 20 links to anywhere (a listing, a video, a shop, labelled
   with the site's name) and up to 12 photos. Its short note is an ordinary card note.
5. Stopping a chase deletes its Chase box (links and photos). The card's notes stay.

### Following a Pokémon or an artist

6. A Pokémon is followed by name or Pokédex number; an artist by the name TCGdex gives them (or as typed),
   with suggestions while typing.
7. Following starts a background job (shown under Running now) that lists the Pokémon's or artist's cards in
   English, Japanese and Taiwan Chinese, plus any loaded mainland Chinese sets, and stores what the chase
   pages need: illustrator, printings, picture and price. For a Pokémon, a card counts when its main Pokémon
   has that Pokédex number. TCG Pocket cards are left out (#121). When TCGdex refuses or can't be reached, the
   page says so rather than "No English cards found".
8. A Pokémon's cards are grouped into arts by the illustration (the picture without its frame, text box and
   language, from the Enhanced Search store): the same illustrator and an illustration score of at least 0.93
   in one language, or 0.885 between languages; when either card has no illustrator, 0.94; different
   illustrators never, not even through a card with no illustrator. Mainland Chinese cards take their
   illustrator from the Chinese datasets (saved with their tags). A rainbow or gold
   version (rarity group "secret") of a same-illustrator card joins at 0.85: it's its own card in the art, with its
   rarity in gold in the art sheet. Taiwan Chinese cards use their own picture's fingerprints, else their
   Japanese twin's. The illustration is the box (0.12, 0.12, 0.88, 0.46) of the picture. A card whose
   illustration isn't made yet falls back to the old rule (same illustrator, whole card at 0.92). Without
   Enhanced Search, the whole card is all there is. Every other Pokémon's cards are grouped the same way into
   `catalog.card_arts` after the illustrations change (for Find); a followed Pokémon's arts, with your fixes,
   come first (`arts.lookup`, `arts.members`). Pairs join closest first, and a card joins its art through any
   one card over the bar, so a chain of same-artist pairs can join arts whose ends look unlike (#131; the card
   page's "Why these are one art" shows each join, and `python -m app.art_report` replays it on a copy of a
   database with other bars). Edit arts (Done to leave) turns the grid into a selection: tapping a tile ticks it, and a bar
   above the tab bar says how many arts are ticked, how many of them the filters hide, Clear and Merge arts
   (two or more). Sorts and filters keep edit mode and the ticks, and in edit mode they take the page's place,
   so they add no steps to Back. Merge arts joins every ticked art, hidden ones too, into one; the app picks
   its cover (the English card, else the earliest), and different illustrators can be merged. "Merged N arts"
   shows for about 6 seconds. A merge has no undo: Not this art takes a card back out. The pencil, shown
   only in edit mode, opens the art's sheet: its cards one per row (language, set and number, and the printings it comes
   in, ✓ the ones you have), each with Not this art, which takes out one card and has no undo. To move a card
   to another art, take it out and merge its new art. A card the Pokémon is in but not named on joins from its
   card page (Add to a Pokémon set…). Not this art moves only that card: a card added to the art by hand
   stays in it, even when the card taken out is the art's cover. The fixes are kept: cards merged or taken out
   by hand keep their place after ↻ Re-check and Check for updates, whatever the pictures say. Printings
   can't be changed there. ↻ Re-check, beside Following, compares the pictures again. Check for updates adds
   new cards. After a fix or Re-check the page comes back in edit mode (with the same art's sheet open after
   Not this art), in place of the page before, so a fix adds no step to Back. A reload turns edit mode off
   and clears the ticks.
9. A followed Pokémon's or artist's page shows every art in one grid, like a set page (no rows by era). Every
   language counts: an art is yours when you have any card of it, in any language, and the arts, cards and
   printings counts cover them all. Each tile has language tags (EN, JA, ZH, mainland and Taiwan together) on
   its picture for the languages the art is printed in, filled when you have one, and its printings as owned
   of total (1/3). The Pokémon's words start collapsed under "Tags", as on Find. Sorts, on the page and kept
   per login: Value (the dearest printing first, the default), Number (newest set first, then card number)
   and Name. Filters can show only owned, missing, chased, full art or promo arts, and one language (All, English,
   Japanese or Chinese). The language only narrows which arts show; owned, printings, prices, the Value sort,
   tags and the summary ("1 of 9 arts") still count every language. It resets on each visit, like Show.
10. Cards of followed Pokémon keep stored prices (see [prices](prices.md)), but aren't single chases: they
    have no price history and no Chase box unless they're chased too.
11. Unfollowing removes the follow. When nobody follows it any more, its arts, fingerprints and the cards
    stored only for it go; cards someone has, cards added or taken out by hand, and art fixes stay.

### The Chases page

12. Chases shows a short preview of each section, 3 across on a phone, 4 on a tablet and 6 on a wide screen,
    each with See all (its own page, Back to Chases) (#125 L15):
    - Single cards: 2 rows, the biggest price drop over the last 30 days first, then the rest. Each shows its
      price (the cheapest priced printing, "from" when more than one has a price) and how it moved. Only this
      section has a line under its title. See all lists every single chase in the same order, with the filters.
    - Pokémon: 3 rows of Pokémon, one tile per evolution family. The families come in a new order each day (the
      same all day); a family never splits, so one that doesn't fit in the rows left waits for another day. See
      all lists every family, the most arts owned across the family first (2 + 8 + 3 = 13; how many arts there
      are doesn't count), with no score shown.
    - Artists: 2 rows, the most arts owned first; See all in the same order.
13. Single chases can be searched by name or number and filtered by language and price range. Filters are
    remembered per login.
14. Home shows chases whose cheapest printing fell 10% or more in the last week, the biggest drop also as a
    tile under the header (#153). Value over time can show movers among chases.
15. The chases download is a CSV of single chases: name, English name, set, set code, number, language,
    printing, price with its currency and date, chasing since, who added it, and the Chase box's shop links.
    Prices paid are never in it.

### "You got it"

16. When the first copy of a chased card goes into the stash (by hand, from a scan, an import or Find), the
    person who added it sees a "You got it!" pop-up on their next page. A batch of scans or an import shows
    one pop-up listing them all (the first 20, then "and N more").
17. The pop-up asks whether to stop chasing those cards; Yes stops each one (and deletes its Chase box). Until
    then the chase stays.
18. The waiting pop-ups live in memory: a restart skips them, and nothing else is lost.

## Rules and limits

- Chases belong to the household's one collection; every login sees them.
- Following never stores a card's picture for good: pictures are fingerprinted and dropped.
- A followed Pokémon's cards are listed from TCGdex, and from mainland Chinese sets only when they're loaded.
- Chase box links are only links; nothing is read from them.

## Interfaces

- Pages: `/chases`, `/chases/export.csv`, `/chases/stop`, `/wants/add`, `/wants/{want_id}/remove`,
  `/cards/{card_id}/chase/links` and `/photos`, `/pokemon/follow`, `/pokemon/{dex}` and its art, fix and
  re-check routes, `/pokemon/{dex}/unfollow`, `/artists/follow`, `/artists/suggest`, `/artists/{norm}`.
- Code: `app/wants.py`, `app/chase_box.py`, `app/chase.py`, `app/chase_pages.py`, `app/celebrate.py`,
  `app/export.py` (`chases`), `app/value.py` (`chase_moves`, `cheaper_chases`), `app/routes/wants.py`,
  `app/routes/pokemon.py`.
- Tables: `wants`, `chase_links`, `chase_photos`, `followed_pokemon`, `artists`, `pokemon_cards`, `arts`,
  `art_cards`, `art_fixes`.
- Related specs: [My Stash](my-stash.md), [prices](prices.md), [sets and search](sets-and-search.md),
  [sharing](sharing.md).

## Open questions

- Sharing a chase list with friends is planned and will need a decision on what a visitor may see.
