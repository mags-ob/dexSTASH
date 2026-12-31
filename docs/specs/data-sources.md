# Data sources and their terms

## Purpose

Which outside sites dexSTASH reads, what it takes from each and how often, and the rules that keep it within
each site's terms. A new source, or a new use of an old one, starts here.

## Behaviour

### How the app reaches other sites

1. Every request to another site, from either container, goes through `sites.client()` in `app/sites.py`,
   with one User-Agent, `dexSTASH/<version> (+<repository>)`.
2. Each source module also checks a request's host before it's sent, and doesn't follow a redirect to
   another host.
3. TCGplayer's and PriceCharting's web pages are never requested: `sites.client()` refuses any address on
   either site, except TCGplayer's product picture hosts and PriceCharting's `/api/` with the host's token.
4. Requests pause between each other where a site asks for it (TCGCSV a quarter second, CardTrader and
   PriceCharting a second), and background work gives way to page loads.
5. Background requests take turns per site (`sites.wait_turn`): at most 5 a second to one site, shared by every
   job and download thread in that container. A 429 or 503 stops that site's queue for its Retry-After, else
   30 seconds, doubling up to 5 minutes while it keeps refusing. Page requests skip the queue (#77). Every
   background thread starts through `jobs.thread`, which marks it so its requests queue; a test fails on any
   other thread in `app/` that isn't on its short list of threads that never reach another site (#123). A page's
   own download pool keeps the page's quick try on TCGdex.

### Always on

6. These are contacted with no switch, because the app doesn't work without them:

   | Site | What | How often |
   |---|---|---|
   | TCGdex (`api.tcgdex.net`, `assets.tcgdex.net`) | Sets, cards, card pictures, TCGplayer prices for printings TCGCSV doesn't price | The whole card catalog once (English and the languages you use, #125), then nightly for new and grown sets and each set again after 60 days; full details of a kept card when its set is stored; replies kept a week (`DEXSTASH_TCGDEX_CACHE`) |
   | TCGCSV (`tcgcsv.com`) | TCGplayer's set lists, products and daily prices, English and Japanese | Set lists and products weekly; prices each run for sets with kept cards, and in the background for a set someone browses |
   | TCGplayer picture hosts | Product pictures, at addresses TCGCSV lists | When a card has no picture of its own |
   | PokéAPI's files on GitHub | Pokémon names in every language, the Pokédex, sprites (an admin downloads them) | Names on first start and when checked for updates |
   | European Central Bank | Daily reference exchange rates; past days once from its history file | Once a day before the price run (`DEXSTASH_EURO_RATE`) |
   | Enhanced Search model host | The picture model (CLIP ViT-B/32 as ONNX), from `DEXSTASH_PICTURE_MODEL_URL` | Once, when Enhanced Search is turned on |

### Switched sites

7. Three sites have a switch on Data sources, each beside what it feeds (#110), and a new install starts with
   each off. Flipping one saves it straight away and changes only that site:
   - **Limitless TCG** (Pictures): Japanese card pictures.
   - **Chinese card datasets** (Cards › Card sets): mainland Chinese sets and pictures (PTCG-CHS-Datasets) and
     their English names (PTCG-card-data), from GitHub.
   - **Bulbapedia** (Cards › Pokémon data): Pokémon descriptions for Describe, through its API.
8. A site that's off gets no request at all, redirects included, and its pictures aren't sent to the phone
   either. Turning one off deletes nothing; what was downloaded is used again once it's back on.
9. The scanner container sees a change of switch within 15 seconds.

### Sites that need the host's own key

10. **CardTrader** (official API v2) is contacted only when the host has entered a key under Data sources ›
   Price sources. Without one, nothing is sent. **PokemonPriceTracker** and **PriceCharting** show as
   coming soon and take no key until they're tested (#110); a PriceCharting key saved before is never used and
   was removed at the upgrade, with PriceCharting's current prices (its price history stays). eBay's own
   sold-price API isn't open to new apps, so it has no row.
11. A key is stored in `data/api_keys.json`, encrypted with the app's secret key and signed, outside the
    database, so backups, restores and exports never hold one. Only its last four characters are shown again.
    It is never logged or put in an error message, and the scanner container never reads it.
12. A CardTrader token still in `.env` from before 0.28 is moved into the key file once at start-up.
13. A key the site refuses is shown as refused on Data sources; the run carries on with the other sources.
    A key can be up to 4,000 characters (CardTrader's token is a signed JWT, well over 500), and spaces or
    line breaks a paste brings along are dropped. An empty box saves nothing.
    What Save, Test or Remove did shows on that key's own row, green when it worked and red when it didn't,
    because the page comes back scrolled to that row.

### Links out only

14. These are only links that open in the person's browser; nothing is read from them: TCGplayer product
    and search pages, PriceCharting search, CardTrader card and search pages, Cardmarket search, eBay search
    (the eBay site is a setting), and any link someone pastes on a card. (Home's PokéDoku link was removed
    in #150; dexGRID took its place.)

### The Data sources page

15. Account › Data sources is for the admin who set up the install (#110, layout B). It opens as a list: Check
    for updates, then one row per area with a one-line status, orange when the host must act (no key or a refused
    key, sets not matched on TCGplayer, the scanner not running) and red when something failed (the last price
    update, problems in the last hour). Each row opens its area's own page (`/account/data/<area>`), with a way
    back to the list. A button on an area's page comes back to that page, at its section; an old link to a
    section (`/account/data#history`) is sent to the page it's on now.
    - **Cards**: Card sets (with the Chinese card datasets switch) and Pokémon data (names, sprites,
      descriptions, with the Bulbapedia switch).
    - **Prices**, in this order: Update prices (rebuilding downloaded data under ⋯); cards priced, the last run
      and how the printings are priced; a "Needs a look" callout only when something is wrong (a failed nightly
      update, a last run that stopped or had problems, sets with no price source, typed prices to check); How
      card prices are calculated (condition shares and CardTrader's outlier rule) and About; the nightly update
      and price history settings (Clear price history under ⋯); then the latest full run (with CardTrader
      listings left out as outliers or with no condition counted), open when it didn't go well, with older
      ones on Older price updates (the last 30). Wireframe: [Prices order](../plans/110-data-sources-cleanup/prices-order.png).
    - **Price sources**: TCGCSV and TCGdex, CardTrader, the sets not matched on TCGCSV or CardTrader
      (with a way to pick the match), then API keys.
    - **Pictures**: picture counts and the Limitless TCG switch.
    - **Scanning**: the scanner and Enhanced Search.
    - **Settings**: time zone, currency, the eBay site for links, when a price counts as stale, which names
      show on Japanese and Chinese cards, and how old a set must be to count as vintage.
    - **Activity log**: the row opens the log page: the last hours of both containers' logs, with Copy last hour.
    Wireframe: [layout B](../plans/110-data-sources-cleanup/layout-b.png).
16. Jobs lists the jobs that are running or waiting, and those a restart stopped, on its own page
    (`/account/data/running`). Jobs is always the first row of the list, so the list doesn't move: the job
    running now with its progress and how many wait, or else the newest failure, or "Nothing running". Area pages
    don't show jobs. The top panel has Update prices beside Check for updates.
16b. Data fixes (#110, 16 Dec): standing corrections to downloaded card data, one JSON file each in
    `data-fixes/` (format version, a type from the menu, the sets or cards by id, why), never code. Types: set
    name, English set name, TCGplayer set match, CardTrader set match, keep two arts apart, join two arts, card
    number. The image carries the folder; "Get newer fixes from GitHub" (off on a new install, suggested in setup
    step 3 and on Home's Getting started until it's on) reads the folder on main through `index.json`, and a fix
    first seen there is used a day later; one gone from both is undone and forgotten. Fixes are applied after the
    backup at start-up, after Check for updates and after the nightly update. Anything set by hand wins (a picked
    TCGplayer or CardTrader match, your art fixes): the fix shows "Your choice". "Turn on new fixes by
    themselves" (on by default); off, new fixes arrive off, marked New. The Data fixes page: both switches, Turn
    all on / Turn all off with Apply, each fix with its status on the right and New until opened; a fix's own page
    has its switch and Apply, why, what it's about and a link to the file on GitHub. Apply covers the page until
    it's done, then a pop-up says what changed. "Needs a fix" lists sets not matched on TCGplayer or CardTrader
    (moved from Price sources) and sets with no price source. Find a match opens a search (every word, anywhere
    in the name; English sets show their year, Japanese sets don't, since TCGplayer's date there is when it listed
    them); tapping a result shows a confirm card (Save match / Change), Enter never saves, and after saving the
    page comes back just above Needs a fix with the message and an Undo, the lists still open. A save or Undo
    takes the page's place in history, so Back leaves Data fixes at once. A set with no English name says so and shows its
    code, release month, card count and how many you have, its series, up to four of your cards from it, a
    Bulbapedia search link and a link to its cards here. "Matched by you" lists every hand-picked match with Undo. Art fixes count the
    next time the arts are checked. Wireframe: [data fixes](../plans/110-data-sources-cleanup/data-fixes.png).
16a. Card sets (#125): every set of English and the languages you use (sets stored here, languages searched in
    Find; mainland Chinese from its own list) is downloaded once into the catalog file (Find's card catalog,
    index_sets and index_cards, with each set's own details and each card's printings), one turn at a time at
    the background pace, carrying on after a restart. Card sets shows "Loading every set" with sets done of all,
    each language's sets and cards (or "Waiting"), Pause / Carry on, and ⋯ Load again. Opening or adding a card
    whose set isn't in the main file copies the set from the catalog with no download (only kept cards' full
    details are fetched, for their prices). Each night, main-file sets nobody keeps a card from (and no purchase
    names, none added by hand or from the Chinese list, and no card with a note) are removed when the catalog has them.
    A set TCGdex wouldn't send is named in the Activity log with why, and asked for again only with the nightly
    update, not on each search (#125 C3). A card TCGdex hasn't got and a language with no TCG Pocket sets are
    remembered for a week, so they aren't asked about again (#125 C1, C2).
    Wireframe: [catalog load](wireframes/catalog-load/catalog-load-wireframe.png).
17. Each part's About is two short sentences with a link to [docs/data-sources.md](../data-sources.md), which has
    the rest (#124). The Activity log shows Uvicorn's "uvicorn.error" lines as "Web server".

## Rules and limits

- The [core rules](../../rules/core.md) on data sources apply: official APIs, open datasets and files
  published for reuse only. No page scraping, and no paid feed required.
- Every source's terms are listed in [NOTICE.md](../../NOTICE.md); a new source adds its row there in the
  same pull request.
- Data with personal-use terms (PTCG-CHS-Datasets, Pokémon sprites, Bulbapedia text) is downloaded on the
  host's own server and never committed or put in an image.
- A new site that isn't needed for the app to work gets a switch, off on a new install.
- A new outgoing host is added to docs/deploy.md's firewall list and the README's "Where data comes from".
- Tests never contact a real site.

## Interfaces

- Code: `app/sites.py` (`client`, `SITES`, `blocked`), `app/keys.py`, `app/tcgdex.py`, `app/tcgcsv.py`,
  `app/cardtrader.py`, `app/pricecharting.py`, `app/fx.py`, `app/names.py`, `app/pokeapi.py`,
  `app/chinese.py`, `app/bulbapedia.py`, `app/card_index.py`, `app/card_pictures.py`.
- Pages: Account › Data sources (`app/routes/data_sources.py`, `app/templates/data_sources.html`).
- Settings: `DEXSTASH_TCGCSV`, `DEXSTASH_EURO_RATE`, `DEXSTASH_TCGDEX_CACHE`, `DEXSTASH_CARD_INDEX`,
  `DEXSTASH_PICTURE_CHECK`, `DEXSTASH_PICTURE_MODEL_URL` (see [deploy](deploy.md)).
- Terms: [NOTICE.md](../../NOTICE.md).
- Related specs: [prices](prices.md), [scanning](scanning.md), [sets and search](sets-and-search.md).

## Open questions

- eBay sold prices through a third party (PokemonPriceTracker) would be a new key-based source; its terms are
  being checked in #111.
