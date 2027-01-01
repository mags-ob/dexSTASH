# Changelog

Versions follow `MAJOR.MINOR.PATCH`: from 1.0.0, a release with new features raises the minor version and a release with only fixes raises the patch version (before 1.0, each round raised the minor version). On start, a new version backs up the database before changing it; an older version won't start on a database a newer one has changed (see [Updating](docs/updating.md)).

Each version is its release notes, which the app shows on Account: a one-line summary, then New, Fixed and Changed in plain words for collectors, then Technical for the people running dexSTASH and contributors (from 1.1.0 on).

## Unreleased

Everyone now chooses their own password, and only they know it.

### New
- **Choose your own password.** When an admin adds someone in Account, they get a code to pass on instead of making up a password. The new person taps First time here, or forgot your password? on the Log in page and picks their own. A code works once, for 7 days.

### Changed
- **Forgotten passwords use a code too.** Under People, an admin gets a code for someone instead of setting a new password for them. Their current password works until they use it.

### Technical
**Before updating:** press Account › Backups › **Back up now**. An older version won't start on a database this one has updated.

- Saved passwords are hashed with stronger settings. Each login's is replaced the next time they log in, and nobody is signed out.
- Database step 32 adds the one-time codes.

## 1.2.0

Arrange your binders pocket by pocket like the real thing, with sections, covers and pictures, plus a simpler Data sources page with data fixes, and a calmer Home.

### New
- **Arrange a binder the way it really is** (#59). Tap Arrange on a binder's pages, then tap a card to pick it up and tap the pocket it goes in. A full pocket asks whether to swap the two or push the rest along. Gaps stay, like a real binder, and Undo puts back the last change.
- **Not placed yet** (#59): cards in a binder without a pocket wait under the pages. Place all puts them in the empty pockets or after your last card. A card added to an arranged binder waits there, so no page changes by itself.
- **Pages know their side of the binder** (#59): each page shows its number and a small left or right icon. Page 1 is on the right by default; change it in the binder's settings.
- **Lay out pockets** (#59) fills a binder once in an order you pick (set, oldest set first, name, value, Pokédex number or date added), for the whole binder, only the cards not placed yet, or one section. Then move anything by hand.
- **Sections** (#59): name runs of pages, like "Kanto starters", and move a section with its pages using the arrows.
- **A Map of the whole binder** (#59): every spread in small blocks, with section names and the middle marked. Tap a spread to open it.
- **Reorder your binders** (#59) on the Binders list with up and down arrows. New binders go to the end.
- **Two facing pages on a big screen pair up like a real binder** (#59): page 1 faces the inside cover, then 2 and 3.
- **Save a pocket for a chase** (#59): an empty pocket can wait for a card you don't have yet. It shows the card greyed out with a star, the card goes on your Chases too, and when you add that card (from Find, the card page, a scan or an import) it goes straight into the pocket.
- **Arrange pocket by pocket** (#59): go through a binder one pocket at a time, search for the card that goes there, and it moves on to the next pocket. It remembers where you stopped.
- **Binder covers** (#59): give a binder a cover from one of your cards, Pokémon art, or a picture you paste or upload, and a color. The Binders list shows it.
- **Binder pages fit the screen** (#59): pockets shrink so a page, its section and the Not placed yet strip all fit with no scrolling up and down. Arrows on the binder's edges turn pages, Jump to section opens a section, and each page shows its section's name with "Page 3" and a left or right icon.
- **One card picker** (#59): Choose a card, pocket by pocket and the Not placed yet search share one picker of card pictures that filters as you type, grouped Not placed yet, Already in a pocket here, Not in a binder and In other binders. Tapping a card that's already in a pocket asks whether to move it here or go to it.
- **See a whole spread on a phone** (#59): pick One page or Spread for each binder in its settings, or turn the phone sideways.
- **A tidier binder screen** (#59): one row with the count, value, Arrange, Find, Share and settings; Pages, Map and Grid moved into settings. In Arrange, tips and the card you're holding show at the bottom, and a card picked up from Not placed yet is highlighted.
- **Sections by From and To page** (#59): when a section's pages are already in another section, choose to take them in or move the other section along.
- **Pocket by pocket asks where to start** (#59): where you stopped, the first empty pocket, this page or page 1.
- **Sections can be planned and resized** (#59): a section can cover pages with no cards yet, and Edit changes its first page and length. Every section starts on a left page so it opens as one spread.
- **Pictures in pockets** (#59): put a picture in an empty pocket, or across a block of pockets on one page, like a real binder's art pages. Add who made it and where you found it, and friends see that under the picture.
- **Friends see your arrangement** on a shared binder, with the cards not placed yet under "Also in this binder" (#59).
- **Scan a card into a binder** (#59): from an empty pocket, take a photo of the card that goes there. A copy already in the binder, or Not in a binder, moves in; one in another binder asks whether it's that copy or a new one; a card you don't have yet is added. Then it moves on to the next pocket.
- **Binders look like binders** (#59): the Binders tab shows each binder as a book cover, two to a row, with its cards, chases and value underneath. Not in a binder is a row below.
- **Crop a picture and choose its size by its corner** (#59): drag and zoom a picture to pick what shows, and tap the pocket where a bigger picture should end.
- **Chase any card** (#59): Save it for a chase now searches every card in the catalog, not only cards the app already keeps.
- **Each page shows the section it's in** (#59). The Map says how full the binder is, and pocket by pocket says how many cards are still waiting.
- **Download a binder's pictures and their credits** (#59) from the binder's settings.
- **Data fixes** (#110). Data sources has a new Data fixes page for small corrections to downloaded card data, like a wrong set name or two pictures joined as one art. They come with each release, and you can also get newer ones from GitHub a day after they're merged (off until you turn it on; setup suggests it). Anything you set yourself always wins, and you can turn any fix off.
- **Needs a fix** (#110): your sets not matched on TCGplayer or CardTrader, and sets with no price source, are now listed together on Data fixes. Find a match searches any words in a set's name, asks you to confirm before saving, and every match you pick can be undone under Matched by you.

### Changed
- **Sections are made on a map of the binder** (#177): open Sections from the binder's settings or the Map, tap a first and a last page, and name it. Tap a section to rename it, change its pages or remove it, and use the arrows to change the order. The settings sheet now has one Sections row instead of the old forms.
- **Binders have no Order setting** (#59): a binder is in set and number order until you first arrange it. A binder you'd set to another order goes back to your arrangement, or keeps that order as its own if you never arranged it.
- **A 12-pocket page is 4 across and 3 down** (#59), like a real 12-pocket page.
- **Binder screens are calmer** (#59): menus are plain rows, the cover's picture fills it inside a border in the binder's color (also on the inside cover), shared binders show a link icon, binder screens show English card names and say "color", and the Map colors each card by its type.
- **Arrange and pocket by pocket are tidier** (#59): Arrange sits in the header with Done in its place, a pocket's menu says which pocket it is, and there's always one empty spread after your last card to carry cards onto.
- **Data sources is a short list you tap into** (#110). Each area (Cards, Prices, Price sources, Pictures, Scanning, Settings, Data fixes, Activity log) shows one line of status and opens its own page. Something that needs you shows in orange, and something that failed in red. The tabs that didn't fit on a phone are gone.
- **Each site's switch sits next to what it feeds** (#110): Chinese card datasets under Card sets, Bulbapedia under Pokémon data, Limitless under Pictures. A switch saves as soon as you flip it.
- **A shorter Prices page** (#110): Update prices is at the top, then your numbers, then anything that needs a look in one orange box, then how prices work, the nightly settings and the last run. The condition rules are in "How card prices are calculated", and Clear price history is under ⋯.
- **Jobs has its own page** (#110). "Jobs" (it was Running now) is always the first row on Data sources and shows what's running and how many wait. Tap it to see the rest. The area pages no longer show it, so nothing moves around as jobs come and go.
- **Update prices is at the top of Data sources** (#110), next to Check for updates.
- **"Price sources and keys" is now "Price sources"** (#110).
- **PokemonPriceTracker and PriceCharting are "Coming soon"** under Price sources, and the eBay sold prices row is gone (#110). The Search eBay sold link on card pages stays.
- **Home and the card page look calmer** (#186). Text on Home is lighter, titles line up with your cards, and Update prices no longer outshines your collection's value. On a card, the price has no extra box around it.
- **Home hides 1M, 3M, 1Y and All** until there are two days of prices to chart (#186).

### Fixed
- **Admins can no longer change their own password under People** (#165). Your own password only changes under Change your password, which asks for the current one. Setting someone else's password now asks for your own password too.
- **Changing a card's condition or printing keeps it in its binder** (#59), in the same pocket. Before, it went back to Not in a binder.
- **The browser tab for Data sources shows its name** instead of a line of code (#110).
- **The round Scan button stays put when you tap it** (#172). On some iPhones it slid a little to the right and jumped back.
- **Binder page arrows stay put when you tap them** (#176), and the selected Jump to section button shows a clean outline.
- **The tab bar hides while you type on a phone**, instead of riding up on the keyboard with a gap under it.
- **The message in an empty Today's movers has room around it** (#186).
- **A section can start on page 1** (#176) when page 1 is a right page. Before, it quietly started on page 2.

### Technical
**Before updating:** press Account › Backups › **Back up now** and **Download photos**, and keep both off the server. 1.1.x won't start on a database 1.2.0 has updated; to go back, restore the backup made before the update (`data/backups/…-upgrade.db`), as [Updating](docs/updating.md) explains.

**After updating:** database steps 29 to 31 add data fixes, binder pockets and sections, the Binders list's order, page 1's side, binder covers, colors and picture pockets. Binders you never arranged stay in set and number order. `DEXSTASH_VERSION=1.2` in `.env` follows the newest 1.2.x.

- The rules for contributors and AI assistants are rebuilt so each rule lives in one place: AGENTS.md is a short guide, `rules/work.md`, `rules/code.md` and `rules/writing.md` hold the rules, each file in `agents/` names what it reads and how its step is checked, and `docs/lifecycle.md` points to the new homes. New: a code map in `docs/map/` (what the code is made of and what a change touches), plan and spec templates, folder guides, and a link check in the scan.
- The rules check only reads commits that aren't on main yet, so a co-author line GitHub adds to a merge no longer blocks every push (#171).
- The push check ignores one Pillow alert (GHSA-rr9w-vmjp-9cg9, a crash in ImageMath, which dexSTASH doesn't use) until Pillow ships a fix (#171).
- A PriceCharting key saved before is removed at the upgrade, with PriceCharting's current prices, so they stop counting in the average; its price history stays. PriceCharting isn't contacted until it's tested (#110).
- Database step 29 adds the `data_fixes` table (each fix's state on this install). A newer database won't start on an older version (#110).
- Data fixes live in `data-fixes/`, one JSON file each, listed in `data-fixes/index.json`; a test checks every file against the menu (#110).
- A spec for binders, written from how they work today (#59).
- Database steps 30 and 31 (#59): stored pockets and sections for binders, the Binders list's order, page 1's side, then binder covers, colors and picture pockets. Pictures you paste or upload are kept in the card photos folder. Back up first; an older version won't start on the new database.

## 1.1.2

Two scan fixes: a batch with a card that has no price opens again, and English cards stay English in dim light.

### Fixed
- **A scan batch opens again when it has a card with no price to find**, such as a Taiwanese promo: it showed "Internal error" and kept coming back about every 30 minutes. That card's tile now just shows no price (#162).
- **An English card is no longer looked up as Chinese** when the scanner reads a few stray Chinese characters, often from the small print at the bottom (#162).

### Technical
- No database changes: 1.1.1 still starts on a 1.1.2 database if you need to go back.

## 1.1.1

A shorter Chases page, a dexGRID that fits on one screen with two new ways to play, a quicker Find, and an app that feels steadier and answers every tap on iPhone.

### New
- **Describe a Pokémon in dexGRID** (#125). Find's "Don't know the name? Describe it" is in dexGRID's search too.
- **Same wavelength in dexGRID** (#125). When someone else here picks the same Pokémon for the same square, you both get 15 more points and the square shows ≈.

### Fixed
- **Find is quick again when you misspell a set name** (#152).
- **Opening many cards quickly no longer slows the app**: their sets load one at a time in the background (#152).
- **A card that's checking CardTrader no longer reloads the whole page every few seconds**: only its price box updates once the price is in (#152).
- **The tab bar stays at the bottom of the screen on iPhone**, in Safari and in browsers like DuckDuckGo, instead of floating part way up with cards showing underneath (#125).
- **Pages no longer jump or show through the tab bar while they load** on a phone: Home, My Stash, Chases, dexGRID and Find (#125).
- **Every tap shows at once**, on iPhone too: buttons, tiles, tabs, links and rows light up in your theme colour as you press them (#125).
- **The Scan button shows when you're on Scan**: its circle changes colour (#125).
- **dexGRID's Pokémon search sits right on the keyboard** on a phone, with the matches just under the search box instead of a gap (#125).
- **dexGRID's week is easy to read with every theme**, in dark mode too: a ring for a day you started, the theme colour once it counts, and a ring around it for a full grid (#125).
- **Home's dexGRID tile shows your streak on its own line** (#125).
- **The update notice on Home is two lines on a phone**, with Read the release notes for the rest (#125).
- **Downloading every set no longer gets stuck** on old Japanese cards TCGdex has no page for; they're kept without details and the download finishes (#125).
- **Cleaner edges on the Scan Details sheet and picture search results**: no coloured bar running into the rounded corners (#125).
- **Skip to content**: with a keyboard or a screen reader, the first stop on every page with the tab bar jumps past the tabs and the top bar straight to the page (#125).

### Changed
- **Chases is shorter** (#125). Two rows of single cards with the biggest price drops first, three rows of the Pokémon you follow (a new mix each day, evolutions kept together) and two rows of artists, each with See all.
- **dexGRID fits on one phone screen** (#125): points and streak on top, the grid, the last 7 days, your stats and everyone's points. It's always on now.
- **Every page's top bar takes your theme colour**, rounded at the bottom, on Home too once you scroll down. Find's search bar fills in behind it, so cards no longer peek through around the curve (#125).
- **Home shows your theme Pokémon bigger**, standing on a little pixel shadow, with its colours, and Cards to review comes before Recently added on a phone (#125).
- **Fairer estimated sales for Japanese and Chinese cards** (#152). The gap between CardTrader's asking prices and TCGplayer's sales is worked out for English, Japanese and Chinese cards separately once there are enough of each.

### Technical
**Updating:** no database steps, so 1.1.0 still starts on the same database if you need to go back. `DEXSTASH_VERSION=1.1` in `.env` picks this up; otherwise `sudo docker compose pull && sudo docker compose up -d` as usual.

- **dexGRID's on/off switch is gone from Account**: dexGRID is always on (#125).
- **Fewer repeat requests to TCGdex** (#125): a card it hasn't got and a language with no TCG Pocket sets are remembered for a week, and a set that fails to download waits for the nightly update instead of being asked for on every search. The Activity log names each failed set and why.
- **Estimated sales leave out Near Mint prices worked out from played listings** when learning the CardTrader to TCGplayer gap (#152).
- **Chases has its own See all pages** for single cards, Pokémon and artists (#125).

## 1.1.0

A new Home in your theme Pokémon's colours, a daily Pokémon puzzle, a new way to review scans and trade in person, every set ready to open, recent searches on Find, and prices that follow each card's condition.

### New
- **dexGRID, a daily Pokémon puzzle** (#150). Fill each square with a Pokémon that fits its row and column, like Fire type and Gen 4. Everyone gets the same grid each day, a Pokémon with fewer cards scores more, and filling 3 squares a day keeps your streak. It has its own tab, and Scan is now the round button in the middle of the tab bar.
- **A new way to review scans** (#62, #63). Each photo joins the batch the moment you take it, and the camera stays open. The batch shows its photos in piles (To review, Matched, Added, Duplicates), and the review page puts your photo beside the match with Use match, Skip and Back.
- **Duplicates you can settle** (#62). Photos of the same card show side by side, so you can drop repeat snaps or keep several.
- **Trade in person, on both phones** (#62). Each side has a name and a total, both people agree before Finish trade, and a card with no price can get a trade price. Invite the other person with a QR code or a 6-character code: they scan and review their own cards on their phone, with no login.
- **Every set, ready to open** (#125). English and the languages you use download once in the background, so any card opens at once, even from a set nobody has. Data sources › Card sets shows how far it is. Japanese and Taiwan cards take a few hours the first time.
- **Recent searches on Find** (#120). An empty Find shows your last searches and set pages above Recently viewed, each with ✕, and Clear all.
- **Spelling help for sets and artists** (#120). A misspelt set or artist name still finds it, and "Did you mean" suggests set and artist names too.
- **Release notes in the app** (#142). After an update, Home shows what's new until you close it, and Account › Release notes lists every version.

### Fixed
- **The header is sharp again in the iPhone Home Screen app** on iOS 26 and later. To pick this up, delete the Home Screen icon and add it again (#140).
- **TCG Pocket cards no longer show on Pokémon pages** (#121).
- **Prices show up straight away** while you review a batch, and a price you type for a scanned card shows at once on its tile and in the total (#62, #123).
- **Japanese and Chinese cards in scans and trades show their set in English**, or by its code when there's no English name (#62).
- **Back after Save on the review page goes to the batch** instead of back to the same page (#62).
- **Find stays quick with filters.** A filtered search checks more cards as you scroll, says "Checking more cards…" while it works, and says plainly when TCGdex can't be reached (#123).
- **A backup is made before you clear your collection** or import a file that removes cards, and only an admin can remove cards with an import (#123).
- **Shared binders load faster** and follow the visitor's light or dark setting (#123, #124).
- **"Add to a Pokémon set" saves every tick together** (#123).
- **Easier to read and tap.** Grey labels and teal text are darker in every theme, small buttons, links and tags are bigger, and screens fit small phones better. Log in and Change your password label each field, and Update prices has a $ icon so it doesn't look like Refresh (#124, #153).
- **Works better with screen readers and keyboards**: labelled boxes, visible focus, and card pictures that don't repeat their names (#124).
- **Shorter, plainer words** on Value, Import and Data sources, with a new [Data sources guide](docs/data-sources.md) (#124).

### Changed
- **A new Home in your theme Pokémon's colours** (#153). The header holds today's Pokémon and its fun fact, your collection's value, Update prices and a value chart. Today's movers come first, then your newest cards as a grid of pictures, Chases that got cheaper and Cards to review, with dexGRID, your most valuable card and the chase that got cheapest just under the header.
- **Each copy is valued at its condition** (#137). CardTrader gives a price for each condition; otherwise Lightly Played counts at 80% of Near Mint, Moderately Played 60%, Heavily Played 30% and Damaged 25%. Damaged used to count as nothing, and the rest at full price.
- **Fairer CardTrader prices** (#137). The cheapest listings count most, listings far from the rest are left out, and a card with only played copies for sale still gets a Near Mint price. A Chinese card with one $12,235 listing beside a $15.55 one no longer shows about $6,000.
- **Cards you don't own get a CardTrader price too** (#137). Open one with no price and it says "Checking CardTrader…", then shows the price a few seconds later.
- **Every price says what it is** (#137): Sales, Listings or Estimated sale. Cards with no sales price, like most Chinese ones, show an estimated sale worked out from CardTrader's listings. Data sources › Prices explains it all, with [How prices are worked out](docs/how-prices-work.md).
- **Recently viewed is per login** (#120). Each login sees the cards it opened.

### Technical
**Before updating:** press Account › Backups › **Back up now** and **Download photos**, and keep both off the server. 1.0.0 won't start on a database 1.1.0 has updated; to go back, restore the backup made before the update (`data/backups/…-upgrade.db`), as [Updating](docs/updating.md) explains.

**After updating:** database steps 21 to 28 add trade invites, trade prices, when each batch was last changed, Recently viewed per login (the cards viewed before are copied to every login), cards opened but not kept, a price for each condition, the whole card catalog, and dexGRID's tables. Background tasks then work out condition prices for every card, load the card catalog, and remove TCG Pocket cards from Pokémon pages and group those Pokémon's arts again (a Pocket card someone owns is kept). The container starts faster, as it only changes the data folder's owner when it isn't yours already. `DEXSTASH_VERSION=1.1` in `.env` follows the newest 1.1.x.

- **Trade invites from outside your home network**: to let a trade partner in while keeping the rest of the app at home, see [Letting a trade partner in](docs/deploy.md#letting-a-trade-partner-in) (#62).
- **An admin can turn dexGRID off** in Account. It replaces Home's PokéDoku link (#150).
- **Each request takes at most 50 photos**; batches stay unlimited. Wrong current passwords on Account count towards the sign-in lockout (#123).
- **Loading or refreshing a set no longer asks TCGdex card by card when its GraphQL refuses rarity** (as it does since 1 Dec 2026): the set is asked once more without it, and the rarities already stored are kept (#123).
- **All background work takes turns with other requests to each site**, including the photo reader, Enhanced Search, scan tile prices and followed-picture checks (#123).
- **Backups stay small as you browse** (#125): every set is kept in the catalog file, which backups leave out. The main file keeps only sets someone keeps a card from.
- **The Pokémon picker loads when you open it**, so Chases and Account pages are about 23 KB smaller; the Activity log says "Web server" instead of "uvicorn.error" (#124).
- **TCGplayer counts twice in a card's average price**, as its price comes from sales (#137).
- **Outdated notes** in NOTICE.md, `.env.example`, the deploy guide and two code descriptions now match what the app does (#58).
- **The secrets scan no longer flags a test token** (#134).
- **Pull requests are short and easy to read,** like issues: a few bullets on what changed, tests run on one line, and detail in the plan file (#132).
- **Release notes are written for collectors first**, with a Technical part like this one, and are reviewed with each release (#143).

## 1.0.0

The first public release: Find searches every language with one tile per art, arts match by the illustration, trade scans, and editing arts on the grid. Database step 20.

**Before updating:** press Account › Backups › **Back up now** and **Download photos**, and keep both off the server. 0.29 won't start on a database 1.0.0 has updated; to go back, restore the backup made before the update (`data/backups/…-upgrade.db`), as [Updating](docs/updating.md) explains.

**After updating:** with Enhanced Search on, a background task gives every picture an illustration fingerprint and groups every Pokémon's arts again. It takes a while; Data sources shows how far it is, and pages keep working meanwhile. `DEXSTASH_VERSION=1.0` in `.env` follows the newest 1.0.x.

### Added
- **Find searches every language at once, one tile per art.** With no language picked, a search covers English, Japanese and Chinese, and the same art in several languages shows once, with EN, JA and ZH tags (filled when you have that one). The language buttons under the search box are gone: pick a language in Filters, and it shows as a chip with ✕. A card page shows the languages its art is printed in near the picture, in each language's colour, filled when you have it, for any card (#95).
- **Arts match by the illustration, in every language.** Cards join an art when they have the same artist and the same illustration, compared without the card's frame and text, so the same art printed in English, Japanese and Chinese now groups by itself. Different artists never join. A rainbow or gold version joins its art as a card of its own, with its rarity in gold in the art sheet. With Enhanced Search on, every picture gets an illustration fingerprint in the background (Data sources shows how many), and every Pokémon's cards are grouped into arts, followed or not (#116).
- **Trade scans.** Scan has Start a trade: type who it's with, then scan Your cards and their cards on two tabs (switch any time, from the tabs or the camera). Each side shows its total and how much more one side is worth; Compare both sides lists them. Your cards show how many you have, and when you have a card more than one way its card view asks which copy you're trading. Finish trade warns about cards with no price, lets you pick a binder for each of their cards (None unless you pick one), takes your cards out of your stash and adds theirs. Each card's history says "Traded to <name>" or "Added from a trade with <name>" (#81).
- **Edit arts on the grid.** On a Pokémon or artist page, Edit arts lets you tick arts and Merge arts; sorts and filters keep edit mode and your ticks. The pencil opens a slim sheet of the art's cards, each with Not this art. Add a card to this art is gone: add a card from its card page with Add to a Pokémon set… (#96).
- **Filter a Pokémon or artist page by language** (English, Japanese or Chinese). It only narrows which arts show; owned and prices still count every language (#96).

### Fixed
- **The nightly update checks for updates too.** Each night it now checks for new sets and new cards of the Pokémon you follow first, then updates prices, then adds new sets to Enhanced Search and groups their arts, then does the backup and tidy-up. Before, new sets only reached Enhanced Search and arts when you pressed Check for updates (#95).
- **Arts and Find's groups work for English, Japanese and Taiwan cards.** TCGdex stopped sending each card's artist and Pokémon with its set, so only mainland Chinese cards were grouped into arts. Find's card catalog now fetches them card by card in the background after this update (a couple of hours, once), and groups the arts again when it's done (#95).
- **Arts match more reliably across English and mainland Chinese.** The illustration is now cut tighter, as mainland Chinese pictures have a wider border: the same art scored just under the bar before and well over it now. Every illustration is made again in the background after this update, once. Taiwan cards are fingerprinted from their own pictures, and get their Pokémon from their name when TCGdex has no Japanese twin (#95).
- **A CardTrader token saves.** A key can be up to 4,000 characters (CardTrader's is over 500, which was turned away, so Data sources kept saying "no key"). Spaces and line breaks that come with a paste are dropped, and what Save, Test or Remove did now shows in green or red on the key's own row instead of at the top of the page, out of view (#64).
- **opentelemetry-api raised to 1.45.2**, which fixes a known vulnerability pip-audit reported in 1.45.1 (#101).
- **Cards you add to an art by hand stay there.** Taking a card out with Not this art moves only that card, even when it's the card the others were added to. Your hand choices keep their place after ↻ Re-check and Check for updates (#71).
- **The Chasing section on a card page fits a phone.** The remove (×), Add and Add photo buttons are no longer cut off at the right edge (#68).
- **Refresh and Back on a Pokémon or artist page no longer reopen Edit art.** A fix in the Edit art sheet adds no step to Back, and a refresh shows the page as it was (#79).
- **A card or set TCGdex doesn't answer for no longer shows "Can't reach your server".** The app's own page says "Couldn't load this card" (or set) with Try again and Back, and writes why to the log. The offline screen is only for a server that really can't be reached, and the "upgrade didn't finish" page now shows on a phone too (#77).

### Changed
- **A shorter README.** Quick start now gets the app reachable, with the steps for your own reverse proxy or the bundled Caddy, where the setup code is, and a link to the full setup guide. Where data comes from is one table of sources, saying which are optional.
- **Set codes instead of Japanese and Chinese set names.** Find's tiles show the set code and number ("SV8a · 054/106") in every language, and Find's set results and the card view show a Japanese or Chinese set by its code, so they read the same whatever the language. English sets keep their names on the card view (#95).
- **The project scan reads private words only from `rules/private-words.txt`**, no longer from the `DEXSTASH_PRIVATE_WORDS` variable; move any words still set there into the file. It also finds Python on Windows (#108).
- **"Last price update" on Data sources › Prices shows the latest full run only.** Older ones (the last 30) are on a new Older price updates page, linked under it. A latest run with problems still opens by itself (#65).
- **The contributing and security guides moved to `.github/`, and the install guide to [docs/deploy.md](docs/deploy.md).** Lint settings moved from ruff.toml into pyproject.toml, and requirements.txt and requirements.lock into `requirements/`, so a build from source installs with `pip install -r requirements/requirements.lock`. Links to the old DEPLOY.md stop working (#101).
- **Find's first page is quicker to scan.** Recently viewed shows each card's picture and name, without the "No price" line. Search results and set pages keep their prices (#66).
- **Tapping a card's artist tag searches Find for the artist**, the same as typing their name: "Cards drawn by …", the link to their page, and every card they drew. Other tags still open a tag search. Typing an artist's whole name with a digit in it, like "5ban Graphics", now finds their cards too (#67).
- **Home on a phone shows the logo and the app's name** in place of "Home", as the top bar does on an iPad or computer. A test copy's name ("Test PR 78 0d0fd04") now shows on a phone too (#93).
- **Issues are short and easy to read.** Detail an assistant needs goes in a plan file in [docs/plans/](docs/plans/), linked from the issue and kept as a record of design context (#106).
- **An issue in progress can be amended.** When the maintainer says new work joins an open issue, it's added to that issue and its pull request instead of a new issue, after a go on the addition (#103).
- **Assistants keep the board and labels up to date.** They move an issue's card once the maintainer has said go or approved, and may add, remove and create labels. Go and Approved stay the maintainer's (#98).
- **Process docs agree with each other.** A release comes as its own pull request, and assistants never skip the git hooks (#84).
- **Background work goes easy on every source.** Downloads (following a Pokémon, loading sets, price runs) send each site at most 5 requests a second, and wait when a site says to slow down, so the pages you're using keep working. Big downloads take a little longer (#77).
- **A new way of working:** issues are Bug, Feature or Process change, and move through Define, Build, Validate and Done ([docs/lifecycle.md](docs/lifecycle.md)). The old required checks are gone; the secrets and personal-details scan runs on your machine (`tools/scan.sh`, from the git hooks). Private words now live in the git-ignored `rules/private-words.txt` instead of a repository secret. `rules/project.md` moved into AGENTS.md, and the Checks workflow, the description workflow and `tools/local_checks.py` are removed.

## 0.29.0

Round 29: one grid for a followed Pokémon's or artist's cards in every language, the release image under its new name, and images built without GitHub Actions. No database step.

**After updating:** the image's name changed to `ghcr.io/mags-ob/dexstash` (the repository moved to `mags-ob`). In your copy of `docker-compose.yml`, change `ghcr.io/obiehq/dexstash` to `ghcr.io/mags-ob/dexstash` on both `image:` lines (or download the file again from `main`), then run `sudo docker compose pull && sudo docker compose up -d`. The old name no longer gets new releases.

### Changed
- **A followed Pokémon's or artist's page is one grid**, like a set page (no rows by era), and every language counts: an art is yours when you have any card of it. Each tile has EN, JA and ZH tags for the languages it's printed in (filled when you have one) and its printings as owned of total (1/3). Sorts Value (the default), Number and Name are kept per login; the Pokémon's words start collapsed under "Tags". There's no language choice (#24).
- **Edit arts**: a pencil on each tile opens the Edit art sheet, listing the art's cards with their printings (✓ the ones you have), Not this art, and Add a card to this art, which searches the Pokémon's cards or All cards, for a card the Pokémon is in but isn't named on (#24).
- **Languages on the card page**: a card in an art printed in more than one language has a chip for each under Printings, ✓ when you have it (#24).
- The release image is `ghcr.io/mags-ob/dexstash`, and links and the User-Agent name `github.com/mags-ob/dexSTASH`.
- Release images are also pushed to the container registry, so `docker compose pull` updates (#1).
- `docker-compose.yml` runs the release image; `DEXSTASH_VERSION` in `.env` pins a version and `--build` builds from source. `DEXSTASH_IMAGE` and `DEXSTASH_PULL_POLICY` are gone (#39).
- **Pillow 13.0.0** (from 12.3.0) and **certifi 2026.10.18**, which fix known vulnerabilities pip-audit reported. Photo reading, pictures and thumbnails were checked with the new Pillow.
- **Images built on GitHub.** Each release carries the image ready-built (amd64 and arm64) to load with `docker load`, and a pull request with the `test image` label gets a test image (`pr-<number>`) a host can try before it's merged. See DEPLOY.md › Using a release image.
- GitHub Actions run less: checks on pushes to `main` and on pull requests (not every branch push), a newer push cancels the older run, a description edit reruns only the spec rule, and pull requests that only change specs or rules skip the tests (#49).
- **New checks on every pull request** (the Checks workflow): lint, the core rules, secret scanning and known-vulnerable packages. Contributors see what each one wants in AGENTS.md and the rules folder.

### Added
- `tools/local_checks.py` runs the pull request checks on a maintainer's machine and reports them to GitHub, for while Actions is off; the tests and pip-audit run in Docker where the packages can't be installed.
- `tools/release_image.py` builds a release's image (amd64 and arm64) on a maintainer's machine, attaches the image files to the Release and pushes it to the registry, for while Actions is off.
- Specs for each part of the app in `docs/specs/`, and the README's longer guides moved to `docs/`.

## 0.28.0

Round 28: prices for cards nobody keeps, sets matched to TCGplayer correctly, more card names in English, and API keys entered in the app. No database step (upgrade tasks 8 and 9).

**After updating:** if your `.env` has `DEXSTASH_CARDTRADER_TOKEN`, it is moved into Data sources › Prices › API keys at the first start. Check it's listed there, then remove the line from `.env`. Every set's TCGplayer products are read again at the next price update.

### Fixed
- **Cards you don't keep show a price** when TCGplayer has one. A card's price is looked up by the TCGplayer product TCGdex names for it first, in whichever TCGplayer set it was read, and by its number only when there's none. A card page uses TCGdex's own TCGplayer price when TCGCSV has none.
- **Sets matched to the wrong TCGplayer set** (Battle Styles was matched by the code BST to another set): a set code with zeros (SWSH05) matches swsh5, the name wins over a printed code that points elsewhere, and each set's match is checked against its cards' product ids when its products are read, so a wrong one is fixed by itself. Kept cards in a set matched wrongly are priced again.
- **Two TCGplayer products with one number** (POP Series 1's Holo and Non-Holo Tyranitar ex): the one TCGdex names is the card's.
- **A new set is matched to TCGplayer when it's stored**, not at the next weekly set-list read.
- **A TCGplayer price with only a lowest listing** (no sales, no mid) is used, labelled "TCGplayer · lowest listing".

### Added
- **API keys** on Data sources › Prices: CardTrader and PriceCharting, each with Save, Test and Remove. A key is stored encrypted with the install's secret key in `data/api_keys.json`, outside the database (backups, restores and exports never hold one), and only its last 4 characters are shown again. eBay sold prices is listed, greyed out, as coming soon. Only the admin sees the section.
- **PriceCharting prices**, through PriceCharting's official API with your own token (a paid plan): each kept card's product is found once a week (number, set and language must match; a bracketed printing like [Reverse Holo] is that printing) and its ungraded price read once a day. A price you type for PriceCharting wins over the API's. Without a token PriceCharting stays a link, and its pages are still never read.
- **Sets nobody matches**: Data sources lists your sets that matched no TCGplayer set, with a picker, and your sets with no price source at all (neither TCGplayer nor CardTrader), with Search links. Unmatched sets are tried weekly against TCGplayer sets with a similar name, by their cards' product ids.
- **More card names in English** from the Pokémon: TAG TEAMs (Pikachu & Zekrom GX), Radiant, XY-era M…EX, Mega X and Y, V-UNION, BREAK, LV.X, ☆, δ, and forms like Teal Mask Ogerpon and Single Strike Urshifu.

### Changed
- `.env.example` no longer lists `DEXSTASH_CARDTRADER_TOKEN` (a token already there keeps working until it's moved in).

## 0.27.0

Round 27: prices in scan review before you add a card, smarter Search links, English names for Japanese and Chinese sets, chase hearts on tiles, and Find's prices matching the card page. Database step 19.

**After updating:** if you use the Home Screen app in Light mode, remove its icon and add it again, so iOS uses the light status bar. iOS reads that only when the app is added, so do the same after switching between Light and Dark.

### Added
- **Prices in scan review before Add.** Once a batch's photos have their matches, the matched cards are priced in the background: TCGCSV and CardTrader for their sets, as after you add a card. Scan details lists each source's price with a link to where it came from ("Checking CardTrader…" while it runs; "No price found yet" when no source has one). Matched cards keep their prices while their photos wait; a skipped or deleted photo's card goes at the next clean-up. Data sources' Activity log lists each batch's job.
- **CardTrader in the short run after you add cards**: an added card gets its CardTrader price straight away (with a token).
- **Search CardTrader** on the card page, scan review and shared binders; the CardTrader card page itself when a price came from there.
- **English names beside Japanese and Chinese set names**, e.g. "Triplet Beat · 強化拡張パック トリプレットビート". They come from TCGplayer's Japanese set list (TCGCSV) and CardTrader's expansion list, both already downloaded; a set with neither shows its own name only. Data sources › Settings › "Names on Japanese and Chinese cards": English and original (default), English only, or original only. Find finds these sets by their English names too. Card text (attacks, Trainer wording) stays as printed.
- **Chased cards have a rose heart and ring** on tiles in Find and on set pages (it was a star); a card you own and chase keeps the green ring.

### Changed
- **One price rule for tiles.** Find's and set pages' tiles show the card page's main price: the printing you have, else Normal, Holo, Reverse Holo, 1st Edition in that order. A card nobody keeps uses TCGplayer's price for its own product, so Neo Discovery Tyranitar shows its Unlimited price, not 1st Edition's. Sorting a set by value uses the same price.
- **Find fills in missing prices.** Sets in the results with no prices yet are read in the background, one at a time behind your own pages; their tiles say "Checking price…" and fill in without a reload.
- **Search links use each site's own words**: TCGplayer gets name, number and set; PriceCharting name, set, the number without leading zeros and the language; Japanese and Chinese cards use the English set name when there is one.

### Fixed (from testing round 26)
- **Light mode's top strip** in the Home Screen app: an older rule still painted it dark.
- **A tag search shows only its cards**, not Recently viewed under them.
- **Describe a Pokémon keeps one size** while its results change, so the chips don't move.
- The eBay site picker is in Data sources › Settings (the notes said Prices).

## 0.26.0

Round 26: fixes and small features from the November audits. Database step 18.

**After updating:** glance at your shared binders once. Older versions could leave a deleted card's slot in a binder, where a new card could take it over; step 18 clears those, so a shared binder may show one card fewer than before. The app container now has a 2 GB memory cap (`DEXSTASH_APP_MEMORY` in `.env` changes it); `docker compose up -d --build` applies it.

### Fixed
- **A deleted card leaves its binder.** Its binder slot goes with it, so a card added later can't appear in someone else's binder in its place.
- **Price boxes refuse "inf" and "nan"**, and a Collectr file with such a cost, or a quantity that isn't a number, skips that row and says why.
- **Shared binders on one busy Wi-Fi**: a visitor who already entered the code isn't locked out because someone else on the same network typed it wrong. Only wrong codes count towards the lockout.
- **Scan language**: a card with only a little Japanese or Chinese text (a name, a number) is no longer read as that language, and an unsure photo also tries the batch's usual language and English. Sending the same photo twice is ignored quietly.
- **Scan photos no longer show cut off** while the row updates on an iPhone.
- **Light mode's top strip** on an iPhone Home Screen app is light, not dark.
- **Back goes back a page**, not through each filter chip you tapped.
- **Red text is readable in Dark mode** (a lighter red).

### Added
- **Bigger card pictures**: the card page's big view and scan review's lightbox use the large picture and fill the screen.
- **Compare a scan match**: the magnifier on each match shows your photo next to the card, with "Use this card".
- **Search eBay sold** on the card page, shared binders and scan review: a search of sold, ungraded, near-mint listings. Pick the eBay site in Account › Data sources › Settings (ebay.com unless you change it).
- **Did you mean** in My Stash when a search finds nothing.
- **Tags open Find** for every card with that tag.
- **Describe a Pokémon by two types**; a third tap drops the oldest.

### Changed
- Scanning help lists the languages it works out on its own (English, Japanese, Chinese) and how to mark a Korean card.
- The scanning switch says why On isn't available when the container has under 1.5 GB of memory.
- The welcome's "where to start" step offers Collectr or Not now.
- Home's value and movers boxes are the same height on a computer.
- The "Preview only" line on a card you don't have is gone.
- Tests run on every push and before a release image is built; they also run on Windows.
- Tidying: settings read the same way everywhere, unused code removed, smaller labels raised to 11-12px.

## 0.25.1

Round 25, second part: fixes from testing the design polish.

### Fixed
- **My Stash's tabs fit a phone screen**: the five tabs share the width, so Spending is no longer off the edge and the bar doesn't scroll sideways.
- **My Stash's tabs sit in the same place on every tab** on a wide screen (centred, as wide as the labels), on Cards, Binders, Sets, Chases and Spending alike.
- **More room at the bottom of pages** on a wide screen.

### Changed
- **Add and Chase are under the price on a computer too**, as on a phone; they left the top bar, which is less crowded.
- **Card page on a computer**: your copies and the chase stay in the centred column. The chase is its own section under your copies, not beside them, and its heading's tint is lighter, like the copies' headings.

## 0.25.0

Round 25: a design polish so the app looks less generic. No feature, page layout or database change.

### Changed
- **Theme colours stay on the Pokémon tile.** The menu bar, the value card, segmented controls and chips are neutral surfaces with a thin line. The theme gives one accent: the main buttons, Update prices, the open tab and the selected chip (a light tint). A selected segment is a raised neutral piece. Chases use one rose colour.
- **Four corner sizes** (4, 8, 12 and 16) instead of pills; only real circles stay round.
- **Lighter type**: weights 400, 500 and 600 only. The uppercase, letter-spaced labels are now sentence case. Prices use even-width numbers.
- **The phone menu bar is docked** to the bottom edge with a hairline, not floating. My Stash's tab has a line icon like the others; the box logo stays the brand and app icon.
- **Add and Chase on the card page** are buttons in the row under the price instead of floating round buttons.
- **A missing price is quiet**: "No price yet" in muted text, and Cards to review's reasons are plain text.
- **Collector numbers in IBM Plex Mono** (shipped with the app, SIL Open Font License) in grids, lists, Home, the card page, scan review and shared binders. The no-picture card is flat with its number in mono.
- **Smaller clean-ups**: neutral shadows (none in dark mode), see-through lines, no header blur, no gradients, 4px spacing steps, a slight shrink when pressed, 120 ms animations with one easing, a small spinner instead of the fake page-loading bar, an accent-tint filter count.
- **Home's Update prices** is a plain round button with the refresh icon. "Prices updated never" reads "No price update yet", and the value lost its stray "›".
- "🎉 You got Charizard ex!" reads "You got Charizard ex" (the confetti stays).

## 0.24.0

Round 24: Home's price area (option B from the mockups).

### Changed
- **Your Pokémon of the day stays at the top of Home**, with its big sprite, number, name and colours. It now also shows a **fun fact of the day** about that Pokémon and a **PokéDoku of the day** link. Facts come from the English Pokédex entries already downloaded for Describe a Pokémon (nothing new is downloaded) and take turns, one a day. With "New every day" the fact goes with that day's Pokémon. The PokéDoku link only opens pokedoku.com; nothing is read from the site.
- **The green card**: the total value, its change with the date it's measured from ("since Oct 1"), the number of cards on the line under it, the Update prices button top right, and the most valuable card. **Spent left Home**; it's still under My Stash › Spending.
- **Cards to review** comes straight after the price area, before Recently added.
- **Your Pokémon (the Pokémon you follow) left Home**; they're still on Chases.

### Added
- **Today's movers** on Home, beside the green card on a wide screen and under it on a phone: the 3 cards that went up most and the 3 that went down most since the day before, by amount, with Up and Down tabs. Cards under the usual minimum price are left out, as on Value over time. See all opens Value over time's Top movers since the day before (`/value?moves=1d`).

## 0.23.0

Round 23: one job system. Background work runs one job at a time, pages come first, and a new install waits for its basic downloads.

### Changed
- **One job system** (`app/jobs.py`). Every long piece of work is a job in one table: price updates, the nightly chores, saving card pictures, looking pictures up, Find's card catalog, import matching, and the jobs Data sources starts. Each process (the app, the scanner) runs one job at a time: the ones you asked for first, then scheduled ones, oldest first. "Running now" lists them all, with what's waiting its turn.
- **Pages come first.** While a page is being answered, background jobs wait between their steps and before each download, a few seconds at most each time. Status checks (Running now, picture and price polls) don't count. Scanning works as before.
- **A restart stops jobs.** Scans pick up where they were. Every other job that was running or waiting shows "Stopped by a restart", and you start it again yourself. An import that was matching gets a Start matching again button. A night missed while the server was off isn't caught up: prices update the next night, or when you press Update prices.
- **One scheduler** adds the nightly update and then its chores (backup, picture tidy and weekly recheck, history roll-up, Value over time) as jobs.
- **The nightly update asks TCGdex less.** It asks only about cards TCGCSV doesn't price and cards with no picture, and about every card once a week.
- **Each card's prices are worked out once per run**, at the end, not again after each source.
- **The picture saver wakes only when your stash, chases or followed Pokémon change**, and picks the cards that are due in the database.
- **Today's prices in your currency are rewritten only when the rate changed.**
- **The scanner looks at the database only when something changed** (SQLite's change counter), not every 2 seconds.

### Added
- **Getting your stash ready**, after the wizard's Finish. It downloads the basics one at a time: exchange rates and TCGplayer's set list, Pokémon names and sprites, Find's card catalog (English first, Japanese last), then mainland Chinese sets if picked. Continue opens when they're done. The first price update, Bulbapedia descriptions and Enhanced Search then run in the background.
- **Database step 17**: the scanner's `worker_jobs` become rows of `jobs`.

## 0.22.0

Round 22: startup clean-up. Nothing changes on screen unless an upgrade fails or takes a while.

### Changed
- **The app starts in three phases** (`app/startup.py`), from its start-up hook, never just by importing it. The activity log starts first, so upgrade messages show under Data sources › Activity log. Each phase logs how long it took.
- **One list of after-upgrade tasks** (`app/upgrades.py`), each run once and recorded, next to the numbered database steps. It replaces the price re-work flag, 0.20.2's TCGplayer re-read flag and the one-offs that ran at every start.
- **Slow upgrade work runs in the background.** The app opens at once, and pages say "Finishing the upgrade" until it's done.
- **Every-start tidies run at night instead:** forgetting prices of cards nobody keeps, and Chinese pictures nobody needs.
- **Database step 1 is one transaction.** A failure part way leaves an old database as it was.

### Added
- **"The upgrade didn't finish" page.** If the upgrade at start fails, every address shows the error and which backup to put back, instead of the app stopping with only a log line.
- **A test that an upgraded database matches a new one**, from the tables 0.11 made.

## 0.21.0

Round 21: speed fixes. Nothing changes on screen.

### Changed
- **Asking for pictures from Find doesn't hold up other pages.** Its database writes run on a worker thread.
- **Set, binder and My Stash grids ask the database less.** Each tile uses the extras the page already loaded.
- **Scrolling My Stash doesn't build the whole list again.** The next tiles come from the list the page showed (kept for 10 minutes); loading the page builds it afresh.
- **A followed Pokémon's card stored in a set has one copy of its prices,** in the prices table, and isn't fetched a second time by Update prices.
- **Query results are read as they're used** instead of copied into memory first.

### Database
- **Step 16:** an index on the stash by card and printing, and the second copy of followed cards' prices removed. 0.20.x won't start on the database afterwards.

## 0.20.3

### Changed
- **The offline page speaks to any device:** "this device just can't reach it right now. Check your connection, if the server is on, and try again."

## 0.20.2

### Fixed
- **Japanese cards listed with other patterns get TCGplayer's price.** Sets such as MEGA Dream ex list each card beside its "(Quick Ball Pattern)", "(Love Ball Pattern)" or "(Energy Symbol Pattern)" copies, and the card wasn't matched at all. Patterns other than Poké Ball and Master Ball are now left out, and every set's products are read again at the next price update.
- **"Some problems" says which.** A problem with Find's card catalog or the cards of Pokémon you follow is now listed under Last price updates, with its first errors.

## 0.20.1

Rounds 20b, 20c and 20d together: reliable runs, history and currency, flags.

### Changed
- **CardTrader's price is the median of its Near Mint listings** in the card's language (of the cheapest 25 or so its API sends), not the single cheapest. A printing with no Near Mint listing gets no CardTrader price; a listing that doesn't say its language is left out and counted. The "far too high" check compares dollars with dollars.
- **A CardTrader slowdown no longer wipes prices.** Only the printings whose listings were read are replaced; the rest keep last night's.
- **Pages never look prices up.** A card page, preview or Find result shows the stored price, else TCGCSV's from the last read of its set, else no price yet, and the set is read in the background. Adding a card doesn't wait on TCGdex: the short run prices it.
- **Price history keeps each day's low and high** (with their sources) and how many days a point covers. Thinning old history into weeks and months keeps them, and keeps the amount saved in your currency (it was lost before). The card page chart shades the low-to-high band behind the average.
- **Changing currency redraws all of history** at each day's own exchange rate. Points older than every kept rate keep what they had.
- **Cards to review** lists printings you have or chase with no price, a stale price (newest downloaded price older than 7 days, a setting in Data sources › Settings), and PriceCharting prices over 90 days old, with a filter for each.

### Added
- **A summary of each price update** on Data sources › Prices: when, whether it went fine, had problems or stopped, and per source what it did and what went wrong. The last update for cards just added has its own line.
- **Every day's exchange rates are kept** (`fx_rates`). The first update after installing reads the ECB's history file once for past days. Running `python -m app.sync` by hand loads the saved rates first.
- **A coverage line** on Data sources › Prices: how many of your printings each source prices, and how many have no price or a stale one.

## 0.20.0

Round 20a: correct prices. Each printing's price comes only from the sources that price that printing.

### Changed
- **No more card-level prices spread over every printing.** A printing's price is the average of the sources that priced it: TCGplayer (from TCGCSV, else TCGdex), CardTrader and what you typed for it. CardTrader's listing for the whole card counts only for the card's one Normal or Holo printing. A printing with none of its own uses ≈ its closest printing's, as before; a printing you chase as a specific printing does too now.
- **Ex cards saved as Normal** get TCGplayer's Holofoil price when TCGplayer lists only that one printing (and the other way round).
- **A typed price is for one printing.** Your price and the PriceCharting price (also in "Found it on PriceCharting?") ask which printing, defaulting to the one you own. Each is listed under its printing with Remove. On the first start each typed price moves to the printing you own, or the card's first printing; Data sources › Prices lists the cards it had to guess for.
- **TCGdex's TCGplayer price only fills printings TCGCSV has no price for**, and never replaces TCGCSV's.
- **TCGCSV:** a good read replaces a set's prices, so a printing TCGplayer stopped listing loses its price; a failed or empty read keeps the last ones. Poké Ball and Master Ball pattern products price those printings. Each price keeps its TCGplayer link and TCGplayer's own updated date.
- **New and imported cards are priced straight away.** After an add or an import a short update reads only those cards' sets (matched to TCGplayer, products and prices, then TCGdex for gaps); adds close together share one. CardTrader for them waits for the next full update. The first-run wizard starts one full update once its downloads finish.
- **Cardmarket's price code is gone** (the 0.19.2 switch, the movers fallback and the card page's Cardmarket line). Search Cardmarket stays.
- One list of price sources (`prices.SOURCES`) drives the update, the price math and the history keep-list.

### Database
- Step 15: source prices keep the source's updated date and link; a daily exchange rate table (`fx_rates`, seeded with today's); history and price runs get columns used from 20b and 20c; TCGCSV's card table keys a card by printing (rebuilt from downloads); `typed_prices` holds typed prices per printing. An older version won't start on the database afterwards.
- The first start works every price out again and keeps the price history (only a database from before 0.19.2 loses its Cardmarket history).

## 0.19.2

### Changed
- **Cardmarket's prices are off for now.** Its trend price isn't counted in a card's range or average, isn't shown, and isn't kept in price history; cards it was the only price for show no price until another source has one. The Search Cardmarket link stays.
- On the first start, every price is worked out again without Cardmarket, and the saved Cardmarket history and the averages it was counted in are cleared. Charts and movers carry on from the TCGplayer history until new averages build up.

## 0.19.1

### Changed
- **CardTrader's link** shows on the card page whenever the price update found a CardTrader price for the card, for any of its printings.
- **Cardmarket's link follows TCGplayer's and PriceCharting's rules.** Search Cardmarket always shows; after a search it asks for the card's link, and once you save one, the button opens that page instead. Nothing is read from Cardmarket.

## 0.19.0

Round 19: tabs, downloads, Home Screen and clean-up.

### Changed
- **Prices are converted when they're fetched, not when a page draws.** At each price update every source (Cardmarket's euros, CardTrader, a price you typed in another currency) is converted at that day's ECB rate and saved in US dollars and in your currency, with the rate used. A source with no rate yet isn't counted. Pages only show what's saved, in your currency: no euro amounts anywhere. The nightly update fetches the rates first and saves every price again at the new rate; changing the currency does the same in the background. Price history keeps each day's amount in your currency.
- **Data sources is in five tabs:** Cards (Update everything, Card sets, Pokémon data), Prices (Prices, Price and picture sites), Pictures & scanning, Settings and Activity log. The page opens on the tab you last used, and a link to a section opens its tab.
- **Toggles are pills.** Light/Dark, Card/Notes, Scanning Off/On, Pages/Grid, the scan review tabs and the Data sources tabs: the chosen side sits inside the pill in the theme's highlight colour.
- **Card page on a wide screen** keeps the phone layout in a centred column, with your copies and the chase card in a grid beside each other.
- **Chase or Add on a Find preview** replaces the preview in the back history, so Back doesn't land on it again.

### Added
- **Remove on the Select bar** in My Stash and binders. It asks first ("Remove 3 cards (5 copies) from your stash?"); in a binder it asks whether to take them out of your stash or only out of this binder. Chases, notes, tags and history stay.
- **Download as CSV:** your stash (Account), a binder (its ⚙ menu) and your chases (Chases page), in dexSTASH's columns or Collectr's. The file opens in Excel and Numbers with accents intact.
- **Home Screen app:** launch screens for every iPhone and iPad size, more icon sizes (maskable and monochrome too), shortcuts, the phone's status bar over the header, and a "Can't reach dexSTASH" page that tries again by itself when the server is off. A tap that can't reach the server says so in a bar instead of doing nothing. Account has the Add to Home Screen steps.

### Security
- **A strict Content-Security-Policy** on every page: only the app's own scripts run. The inline scripts and `onclick`-style handlers moved into the app's script files.

### Database
- Step 13 saves each price in your currency with the rate used. Step 14 rewrites every stored time in one format, `2026-10-28T19:56:42Z`. The first start works every card's price out again.

### Internal
- Code comments say what the code does; version history is only here.

## 0.18.2

### Fixed
- **Find no longer gives up with "Couldn't search TCGdex" while TCGdex is slow.** A set TCGdex wouldn't send kept Find's card catalog from being used at all, so every search went to TCGdex and waited on it. Now a set that failed in the last two days doesn't hold the rest back (it's tried again at each fetch), and a search TCGdex doesn't answer is answered from the catalog's cards so far.

## 0.18.1

### Changed
- **A shorter `.env.example`.** One line for each setting, in groups, with a short note beside it. Every setting is listed, commented out at its default, except the time zone and the data folder's owner. Nothing changes for an existing `.env`.

## 0.18.0

Round 18: a price from every source.

### Changed
- **Every source counts.** TCGplayer's market price, CardTrader's lowest listing, Cardmarket's trend price (converted from euros), your typed price and the PriceCharting price you typed all count toward a printing's price. Before, the first one found was used. A downloaded price far above the others (20 times and $20 over TCGplayer's) is left out. A price you typed always counts.
- **Card page:** the big number is the range from the lowest source to the highest, with "Average · N sources" under it. **Every price** lists each source with its date, your typed price included.
- **Everywhere else** (Find, Pokémon pages, My Stash, binders, sorting, your stash's worth, set values, Home) uses the average.
- **Price history** keeps each printing's average from now on, and the charts, top movers and Home's 30-day change read it. Before the update they carry on from the TCGplayer price history you already have.

### Added
- **Search Cardmarket** link on the card page when Cardmarket has a price (unless you saved a Cardmarket link of your own).

### Database
- Step 12 adds the range and sources to each price. The first start works every card's price out again.

## 0.17.2

### Changed
- **Cards you don't have show any price we know** instead of "No price": on the card page, TCGplayer's price from TCGCSV's last run comes first (for sets you keep cards from), then TCGdex's, then Cardmarket's converted from euros. Pokémon pages and Find use Cardmarket's too when TCGplayer has none.

## 0.17.1

### Changed
- **Cardmarket's price counts when there's no other.** A card with no TCGplayer, CardTrader or typed price (Galarian Gallery cards before the first price update, for example) now shows Cardmarket's trend price, converted from euros into your currency, as its price, with "Cardmarket · today" under it. It counts in your stash's worth. Any other price still comes first, and no dollar price is made up before the euro rate is known.

## 0.17.0

Round 17: the card page, binder pages, Pokémon eras, My Stash, and turning scanning off.

### Added
- **Binder pages.** A binder opens as pages of 4, 9 or 12 pockets, one copy in each, with empty sleeves after the last card. Swipe or tap Turn page; the page is kept in the address, so Back comes back to it. On iPad and PC two pages show side by side. The header says how many cards, their worth and the order, with Share and a gear (name, pockets a page, order, Delete binder). A **Pages / Grid** toggle switches to the usual grid with search, Filter and bulk select; each login's last choice is remembered. In Pages view the search icon finds a card by name or number and opens its page. Not in a binder and the shared link get pages too, in the owner's layout and order (database step 11).
- **Scanning switch.** With `DEXSTASH_SCANNER` not set in `.env` (the new default), Account › Data sources › Scanning turns scanning on or off with no restart. On reads photos inside the app's container at the lowest priority (about 2 GB of memory). When `.env` sets it, that wins and the switch is greyed out.
- **"You got it!"** When the first copy of a card you're chasing goes into your stash (by hand, a scan, an import or Find), a pop-up with a short confetti burst asks whether to stop chasing it. Several at once (a batch or an import) share one pop-up. Phones set to reduce motion get no confetti.
- **Search found nothing:** a number on its own lists that number in other sets, newest first; when a filter leaves nothing there's a heading, Search without the filter and close matches worked out without it. "Add it by hand" shows with a set filter too.

### Changed
- **Card page.** One price with a chip saying where it came from and how old it is ("TCGplayer · 2 days ago", "Your price · 12 Oct", "≈ Holofoil price"). Link buttons under the top, then + Link. A "Things to check" box when a card you have has no price for any printing. Card and Notes & history tabs (`#notes` opens Notes). A Printings row (✓ the ones you have). One card per printing and condition you have, with an Edit sheet for all or one copy: printing, condition, binder, where you got it, paid and a copy note. A chase is its own card with Where to buy and Photos (♥ instead of ★). On iPad and PC the page is two columns, with Add and Chase in the top bar.
- **Pokémon and artist pages** show arts in rows by era, newest first, each with View all. The language moved into Filters, and Show has Owned, Missing, ♥ Chased, Full art and Promo. Newest first is the default order.
- **"My cards" is "My Stash"** everywhere, and the tab has its name under the box.
- **Scanning off** hides the Scan tab and links, so there are three tabs.
- Every form that comes back to the page it was sent from replaces that page in history, so Back doesn't land on it twice.
- Searching My Stash and binders by a Pokémon's English name also finds its Japanese, Chinese and Korean cards.
- Recently viewed shows 9 cards.
- Going back to 0.16.0 after this means restoring the backup made before the upgrade.

## 0.16.0

Round 16: a first-run wizard.

### Added
- **First-run wizard.** After their first sign-in, the first admin goes through `/welcome` before any other page: change your password (always first, however the account was made; an account from `.env` is also told to take `DEXSTASH_ADMIN_PASSWORD` out), time zone and currency, the languages you collect with the extra sites and the nightly price update (and whether a CardTrader token is set in `.env`), the downloads, your first cards, and an optional login for someone you collect with. There's no Skip. Anyone else who signs in before it's finished sees that the admin is still setting up.
- **Downloads step.** Each download shows its estimated size and time, with a running total of what's ticked: Find's card catalog for each language picked, Pokémon data (the Pokédex and sprites, about 13 MB), Bulbapedia descriptions (with that site on), the mainland Chinese sets (with Chinese (mainland) and the Chinese datasets ticked) and Enhanced Search (only when scanning is on; off unless ticked). They start in the background when you press Finish.
- **Getting started** on Home after the wizard: basics, card catalog, Pokémon data, 10 cards and a first binder, each ticking itself, with a hint to pick your theme once the sprites are in. Hide removes it for good.

### Changed
- An install already in use (cards, chases or scans, or more than one login) is marked as set up (database step 10), so it never sees the wizard. Going back to 0.15.3 after this means restoring the backup made before the upgrade.
- Data sources › Pokémon data › Download missing only fetches Bulbapedia descriptions while that site is on.

## 0.15.3

The last part of round 15: one price table, and a card catalog on your own server for Find.

### Added
- **Card catalog for Find.** Every card of every TCGdex set in a language is kept in `dexstash-catalog.db` (one request per set, with a full-text index of names and artists). Once a language has every set, Find, the search behind the scanner's close matches and number searches answer from it instead of asking TCGdex, and Find's rarity and kind filters no longer fetch cards one by one. A language is fetched in the background the first time someone searches in it; the price update fetches new and grown sets each night. Data sources › Prices shows what's kept. `DEXSTASH_CARD_INDEX=0` turns it off.
- Find prices cards nobody keeps from TCGCSV's stored product lists before asking TCGdex.

### Changed
- **One price table.** Every downloaded price (TCGplayer's through TCGCSV or TCGdex, CardTrader's lowest listing) is kept as a quote, and one rule picks the price each printing shows: TCGplayer's, then CardTrader's, then your price or the PriceCharting price you typed, then ≈ another printing you have. Each shown price says where it came from (database step 9; every price you saw before is kept).
- CardTrader matches more cards: Classic Collection cards by their first printing's number ("NVI 101"), promos numbered with their set code ("MEP 101") by name, and cards added by hand when CardTrader's name agrees.
- `.env.example` lists every setting, and the README, DEPLOY.md, CONTRIBUTING.md and the architecture notes and diagrams describe the price rule and the card catalog. Going back to an older version is now described as it works: put the pre-upgrade backup back by hand, then install the older version.
- Going back to 0.15.2 after this means restoring the backup made before the upgrade.

## 0.15.2

Ready for one-container hosts like PikaPods, and fixes from the architecture review.

### Fixed
- A new scan could show an older scan's photo: deleting a batch frees its scan numbers, and the phone kept the photo for an hour under the same address. Each photo now has its own address.

### Added
- **Scanning modes** (`DEXSTASH_SCANNER`): `off` (the default for new installs: one small container, about 0.5 GB), `inside` (one container; the photo reader runs as a lowest-priority child of the app, started again if it stops, and not at all under 1.5 GB of memory) and `separate` (the scanner container, now started with the `scanner` Compose profile). `external` and `inline` still work.
- The setup code is also written to `setup-code.txt` in the data folder until the first account exists, for hosts where you can't read the log.
- **Rebuild downloaded data** under Data sources › Prices › ⋯.
- A **CardTrader** link on a card's page when the price update matched the card there. It only opens the page.
- Images are also tagged with the minor version (`0.15`), alongside `0.15.2` and `latest`. The README has memory guidance and update notes.

### Changed
- Card data and prices downloaded from TCGdex, TCGCSV and CardTrader, and the sprite colours, move to `dexstash-catalog.db` next to the database (database step 8), so backups hold only your own data and are much smaller. The database is compacted once afterwards.
- The app reads the visitor's address and https from its reverse proxy itself (from `DEXSTASH_PROXY_IPS` only), so it works behind a host's proxy on another domain, and the sign-in cookie is marked secure there.
- Tables and columns left by page reading and the old English price are removed (database step 7). An English name found for a Japanese card is kept on the card.
- Going back to 0.15.1 after this means restoring the backup made before the upgrade.

## 0.15.1

dexSTASH stops reading other sites' pages, and adds CardTrader's official API.

### Removed
- Reading TCGplayer's and PriceCharting's pages, in every form: the link finder (and TCGplayer's search service it used), reading prices and pictures from pasted links, the nightly PriceCharting queue, "Links to confirm" and "Needs an English name". Requests to either site are now refused in `app/sites.py`; only TCGplayer's product pictures, listed by TCGCSV, are fetched.
- The TCGplayer and PriceCharting switches under Price and picture sites (there's nothing left to switch).
- Pictures saved from PriceCharting's pages before no longer show.

### Added
- **CardTrader prices**, with a token in `.env` (`DEXSTASH_CARDTRADER_TOKEN`). The lowest Near Mint listing in the card's language, else the lowest of any condition (marked). It shows beside TCGplayer's price on English and Japanese cards, prices printings TCGplayer has none for, and covers mainland Chinese sets. Reverse holo, 1st edition, Poké Ball and Master Ball printings are priced only from listings of that printing. Sets are matched by code or name; Data sources lists any that didn't match, to pick. A refused or expired token is named on Data sources, and the other prices carry on.
- **Price on PriceCharting**: when you paste a PriceCharting link you can type the price you see there. It shows as "PriceCharting · you, 26 Oct", joins the list of prices, and is the card's price only when TCGplayer and CardTrader have none. Cards to review lists cards whose PriceCharting price is over 90 days old.

### Changed
- Prices read from PriceCharting before are kept as that card's PriceCharting price, marked "last read" with their date. Pictures found on PriceCharting are looked up again from TCGdex or TCGCSV. Nothing else in the database changes (database step 6).
- Search TCGplayer and Search PriceCharting always show; links you paste are saved for you to open and never read.
- "Update prices and links" is "Update prices".
- A printing's price that moves from one source to another (say PriceCharting to CardTrader) isn't counted as a price change in top movers.
- On an iPhone home-screen app, the tab bar, Add button and camera button stay at the bottom of the screen on short pages (a scan batch with one photo) instead of floating up.
- CardTrader skips a price over 20x TCGplayer's and $20 more for the same printing (a parked listing), and more sets match: mainland Chinese codes as CardTrader writes them (CS2.5C is cs25, CSVE1C1 is csve1), the EX sets ('EX Delta Species'), Trainer Gallery, Galarian Gallery, Shiny Vault and Classic Collection cards (in the main set there, matched by number and name), and a few named differently (Pokémon GO, SV promos, McDonald's 2021 and 2024, Japanese M-P promos and Leaders' Stadium). A set with no match is looked for again at each update.
- Going back to 0.15.0 after this means restoring the backup made before the upgrade.

## 0.15.0

Fixes, a new logo, and exact TCGplayer links from open data.

- Scan review: Change match, tapping a photo or card picture for full screen, the price following the printing and condition, and the tabs work again (broken since 0.13). A test now parses every inline script with Node.
- Scan review on a phone: the card view's header starts below the status bar.
- New logo: an open box of cards. It's the home-screen icon, the favicon and the header logo, and it replaces the words "My cards" in both menus (screen readers still hear "My cards"). Icon addresses now change when the icon does; iOS may keep the old home-screen icon until the app is added again.
- A set's sticky header (count, sort, price note) has room below it before the cards start.
- The TCGplayer button opens the card's own TCGplayer page whenever TCGCSV's product list has it, instead of a search. Nothing is requested from TCGplayer.

## 0.14.0

The first numbered version, getting the code ready to share.

### Added
- **Price and picture sites** under Account › Data sources: a switch each for TCGplayer, PriceCharting, Limitless TCG, the Chinese card datasets and Bulbapedia. A switched-off site gets no request at all. A new install starts with them off; an install that already had accounts keeps them on. Turning one off deletes nothing.
- One **"Paste a price link for this card"** box works out the site from the address. Saved links are listed by site name, each with Remove. A link to a site dexSTASH can't read is kept as your own note.
- Account › About shows the version, a link to the source code, and where the app's data comes from.
- A new logo and app icons (two stacked pixel cards).
- GitHub Actions: tests on every pull request, and a multi-arch image built from a version tag.
- `tools/demo_data.py` for a demo collection, and `docs/architecture.md`.

### Changed
- Every outside request uses one honest User-Agent, `dexSTASH/<version> (+<repository>)`.
- Settings in `.env` are read only with the `DEXSTASH_` prefix. A setting with another prefix is named in the log at start, with the name to use.
- Backups from before the rename are renamed on start and can still be restored.
- The Docker network alias for the earlier name is gone: point your reverse proxy at `dexstash:8000`.
- The web routes moved from one large file into `app/web.py` and `app/routes/`. No address or page changed.
- README, DEPLOY.md and the architecture diagrams were rewritten for people setting it up themselves.

## Before 0.14

dexSTASH was built in numbered rounds from September to October 2026, before it had version numbers. In short:

- Accounts shared by several people, set completion, typed entry, Find a card in any language, cards added by hand, My cards, chases, spending and pack pulls, notes, binders and shared binders, and Collectr CSV import.
- Card scanning in batches with RapidOCR in a separate low-priority container, and Enhanced Search by picture (CLIP).
- Prices from TCGdex, TCGCSV and saved links, a nightly update, value over time, top movers and price history settings.
- Pokémon colour themes, light and dark mode, the Nunito font and htmx shipped with the app.
- Automatic backups before upgrades and every night, an activity log, numbered database changes, an automatic secret key and a setup code for the first account, time zone and currency settings, and the AGPL-3.0 licence.
