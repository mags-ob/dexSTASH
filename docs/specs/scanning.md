# Scanning

## Purpose

Add a pile of cards by photographing them: the server reads each photo, works out which card it is, and waits
for a person to check and add them, all on the household's own server with no cloud service.

## Behaviour

### Running the scanner

1. Scanning is off on a new install. It runs in one of three ways, set by `DEXSTASH_SCANNER` or, when that's
   unset, by the Scanning switch in Data sources (Off or On, which is `inside`):
   - `off`: photos aren't read and Enhanced Search doesn't run. Picture lookups for followed Pokémon's cards
     (without comparing artwork) run on one low-priority thread of the app.
   - `inside`: the app starts the scanner as a child process at the lowest priority. If memory runs short the
     child is stopped before the app, and started again later (waiting longer after each failure). It isn't
     started at all when the app's memory cap is under about 1.5 GB.
   - `separate`: the `dexstash-scanner` container (Compose profile `scanner`), at low priority with one CPU
     and a 1408 MB cap.
2. The scanner does the heavy work: reading photos, Enhanced Search, fingerprinting card pictures, grouping
   a followed Pokémon's cards by artwork, and looking up missing pictures. The app only queues it; both share
   the database. A heartbeat tells Data sources whether the scanner is running.
3. Reading a photo needs about 500 MB while photos are queued; the picture model another 400 to 600 MB while
   loaded, and it unloads after 5 idle minutes. The two never run at the same time.

### Batches and photos

4. The Scan tab (#62) has Start Scan and ⇄ Start Trade, then the batches in **To review** (being read, or
   something left to review) and **Completed** (every photo added or removed). Each line shows the note (or the
   date), the weekday and date, the photo count, the value and "N to review"; a trade shows both people's
   totals. A batch being read shows a spinner. A batch with something left to review that nobody has changed
   for 24 hours moves under **Inactive batches**; any change to it (a photo, a match, the note) brings it back
   to To review. Each line has a trash button that asks first, then deletes the batch. Start Scan starts a batch and opens the camera. Photos are taken with the live camera or uploaded, one or
   many at a time, up to 20 MB each, and shrunk to 1600 pixels on the long side before they're saved. Each
   shot goes to the batch the moment it's taken (#63); the camera stays open. Its strip shows this session's
   shots, each marked sending (a spinner) or sent (an upload arrow), never whether it's been read, with
   "N in this batch · N sending". ✕ on any shot takes it out of the batch (to Deleted scans; one not sent yet
   is never sent). Done closes the camera; anything still sending carries on, with the leave warning.
5. A photo sent twice (a retry from a weak connection) is added once. When the server is busy, the phone keeps
   the photo and tries again.
6. Each photo is read in the background, one at a time, and the batch screen updates as they finish. A photo
   is waiting, being read, ready (a match), no match, or failed.
7. A batch's note is its title on the batch screen, changed in place (60 characters; empty shows the date).
   A trash button beside the pencil asks first, then deletes the batch.

### Reading a photo

8. The photo's text is read on the CPU (RapidOCR): the name near the top and the bottom line with the set
   code, language and number, like `POR EN 037/088` or `MEP EN 054`. Older cards have only `037/088`.
9. Each photo's language is worked out from that text: a printed `EN`, kana for Japanese, Hangul for Korean,
   and for Chinese the set code or simplified against traditional characters. Text that is mostly English
   letters stays English even when a few Chinese characters are read, often from the copyright line. The language can be changed by
   hand, and the card is looked up again in it.
10. Japanese and Chinese cards print no language after the set code (`M1S 014/063`, `CBB4C 0602/07`), so the
    code is picked out by comparing with that language's set codes, and the name can be in kana or Chinese
    characters.
11. The card is looked up by set code and number when there's a code, else among sets with that many cards,
    else by name across every set. Up to three guesses come back, best first.

### Enhanced Search

12. When the text can't settle the card, Enhanced Search compares the photo with fingerprints of every set's
    card pictures in English, Japanese and mainland Chinese (Taiwan sets' own pictures are fingerprinted too,
    for arts only; scans read the Japanese ones for Taiwan cards). It's turned on from Data sources, which
    downloads the picture model (CLIP ViT-B/32 as ONNX, about 350 MB) into `data/models/`.
13. Pictures are downloaded one at a time, fingerprinted and dropped: only the fingerprints are kept, one
    index per language in `data/index/`. Each picture gets two: the whole card (`<lang>.npy`, what Enhanced
    Search compares) and the illustration only (`<lang>.art2.npy`, row for row, for arts; zeros until it's made;
    the 2 is `pictures.ART_VERSION`, raised when the crop changes so every illustration is made again).
    Pictures fingerprinted before illustrations existed are downloaded once more in the background
    ("Fingerprinting illustrations", after new sets, part of Check for updates and once after upgrading); a
    restart picks up where it stopped. A picture that can't be downloaded again counts as tried, so the fill
    finishes; it's tried again when its set's pictures are fingerprinted again. Data sources shows
    "Illustrations (for arts) N of M". Photos you added never get an illustration.
14. A photo can be sent to Picture search by hand, for a closer look by picture alone.

### Review and Add

15. The batch screen (#62) shows one panel with Batch value (every matched card's price times quantity, added
    ones too), Matched and No price, with From · Binder as its last row. Under it the photos as piles, each a
    row with a small stack, its name and count: **To review** (no match, or an unsure match not yet answered;
    Review), **Matched** (sure or answered matches; its value; opens the list, where each row shows your
    photo's small copy, then the match's picture, name and price), **Added** (count and value;
    opens the list, each card opening its card page), **Duplicates** (Compare) and on a trade **No price**
    (Add price). **Reading** is its own panel with "N of M read" and a bar while photos are read. A
    **Removed** row with Put back shows when something was removed. Empty piles hide. The page asks every few
    seconds and draws the piles again only when a photo changed. The footer has Add N to My Stash and a round
    camera button. There's no banner at the top.
16. Review opens the review page on a pile's first photo: ✕ on the left, "Review · To review · 3 of 5" and a
    progress bar; the photo beside the match (with its likeness word, and the photo's language tag; the page
    shows the photo's small copy, at most 480 px, and tapping it opens the full photo); the
    card's name, set, number, printing, condition and price; each source's price and the TCGplayer,
    PriceCharting, CardTrader and eBay sold links; right under them "Not this card? Other matches" (at most
    four, then Search) and "Not there?" (Enhanced Search, Read again, Add by hand); then printing, condition
    (NM, LP, MP, HP, DMG), quantity, paid each and a Remove photo from batch button. With no match, other
    matches and Not there? come right under the photos. Tapping another match puts it in the match's place
    without answering. The footer starts with Back (the photo you were on before, even one Use match has moved
    on; from the first, where review was opened). From To review it then has Skip (unchanged; on to the next)
    and Use match (answers it and opens the next, with an Undo bar for 5 seconds); from Matched it's Save
    (back to the list, whose back arrow then goes to the batch) and Save & next (saves and opens the next
    matched card, with the Undo bar; after the last one, back to the list). Buttons and links press in when tapped. Back and ✕ throw away changes since it opened; ✕ goes to the batch, or to the Matched or Added list it
    was opened from. On a
    trade, the next photo and the count keep to that side. Search opens the Find this card sheet: Name,
    Number and Set (typing in Set suggests sets by name or code), one results list (all three boxes first,
    then two, then one); tapping a card selects it and Use confirms. Enhanced Search and Read again send the
    photo back to Reading. Each card has a printing
    (starting on one with a price), condition, quantity and price paid; the batch's From and Binder choice
    applies to every card added from it.
16a. Duplicates shows only once every photo in the batch is read. A set is every photo matched to the same card
    and printing on the same side, cards already added from this batch included (marked Added). Compare shows
    one set at a time ("1 of 2 cards"): ✕ drops a photo as a repeat snap (the arrow puts it back), Keep N keeps
    the rest as that many copies counting any already added, and Not this card sends the photo picked to To
    review.
16b. A Japanese or Chinese match shows its set by its English name (as Data sources › Names on Japanese and
    Chinese cards says) or else its printed code ("CSV1C"), never its own name alone unless Original only is
    picked; its card name is in English when the Pokémon's is known. This holds on every scan and trade page,
    both phones.
17. While a photo waits in review its matched card's prices are fetched (a short price run for those sets),
    so the price shows before Add; the piles, Batch value and a trade's totals update when that run ends. A
    Chinese card is priced this way once its set is stored here. A price for the whole card (CardTrader's) goes on the printing the scan
    shows when nobody has or chases the card yet. A price typed for a scanned card shows in its pile and in the
    batch or trade total at once. Pile prices take turns with other requests to TCGdex and stop for a minute
    after three failed lookups in a row. One request takes at most 50 photos; the app sends each photo on its own, so a batch has no limit (#123). Links to a TCGplayer or
    PriceCharting search are offered; a link found there can be saved on the card.
18. Add puts every matched photo not yet added into the stash, logged as scanned. It asks first when some cards
    aren't saved yet or have no price yet. Photos still being read or with no match stay in the batch.
19. Adding a card deletes its photo and the text read from it. Removing a photo moves it to Deleted scans,
    where it can be put back. Clear completed batches deletes the batches with nothing left to read or check; the cards
    added stay.

### Trade scans

21. Start Trade asks only who the trade is with. The batch is named "Trade with <name>" and has two sides named
    after the two people. Scanning starts on yours; the switch under the totals and the one at the top of the
    camera move between sides at any time, and the camera button and switch take that person's colour. A
    photo goes to the side it was taken for, even when the phone sends it later.
22. A totals bar shows each person's name and total (the prices in the piles times quantity, with "N no price"),
    a bar split in each person's colour, and who's ahead by name ("Brock +$1.70"). Each side has the same piles
    as a batch plus **No price**: Add price keeps a trade price for that card in this trade only (never the card
    page's typed prices). It counts in the total, marked "trade price", until a price source has a price for the
    card, which then takes over; it isn't the price paid. A card priced this way stays on the No price list with
    Change and Remove. Choosing another match for the photo drops its trade price (Undo brings both back). The
    other person can add one for their own cards. Invite opens the invite sheet (item 26).
23. A photo of your card says which copy leaves on its review page: the only one, or, when you have the card
    more than one way (printing, condition), a warning and a choice. Finishing waits until each is picked.
24. Review and agree stays off while anything on either side is being read or left to review, saying what it
    waits for ("2 cards still reading", "1 to review"). The Agree page shows both sides ("Misty gives 6 cards"
    and the total) with each person's Agree, who's ahead, where the other person's cards go (a binder for all,
    or one per card; None unless picked), which of yours leave your stash, and how many have no price. Finish
    trade unlocks once both have agreed: on this phone, or for the other person on their own phone once they
    have joined (item 29). A change to the trade's cards since an agreement clears it, a price update included.
25. Finish takes Your cards out of the stash (history: in a trade; copies leave Not in a binder first, then
    the fullest binder) and adds the other person's cards (From: Trade) to the binders picked. A card of yours
    that isn't in the stash is skipped. History entries say "Traded to <name> at $4.20" and "Added from a trade
    with <name> at $3.10 (trade price)", with each card's price in the trade; the name isn't kept on the copies.
    A card received at a trade price keeps it as its value (source: Trade price) until a source has a price. Photos still being read or with no match stay in the batch.

### The live link (the other person's phone)

26. Invite (the link button at the top of a trade) opens a sheet with a QR code, the link and a 6-character code
    (K7Q-4ZP; case, spaces and dashes don't matter; the other person types it into six boxes with the dash shown), when it ends, Copy link, New invite, and a "<name> can add to
    their side" switch, on by default. The code shows only when the invite is made; only its hash is kept. New
    invite ends the old one. The button turns on while the other person's screen is open.
27. The other person opens the link on their own phone with no login and enters the code. The first phone to
    enter it is the only one the invite works on. The invite ends after 4 hours, when the trade is finished or
    deleted (Clear completed batches included: a deleted trade's invites and agreements are removed, as a new
    trade can get the same number), when a new invite is made, or after 10 wrong codes in all (kept in the database, so a restart
    doesn't reset them); each ended invite says why and to ask for a new one.
28. Their screen is the trade, headed "Trade with <owner>": both sides' cards, printings, conditions, prices,
    price links and the photos taken, updated every 3 seconds. Never binders, notes, paid prices, other batches
    or the owner's copies. The screen is the trade screen (totals, sides, piles, footer) with a Live dot. They
    take photos only for their own side, with the same live camera and card outline (300 per trade, 30 a minute,
    kept on the phone and sent a minute later past that; a photo the server can't re-save is refused) and review only their own side's photos (Use match, Skip, Remove, Find,
    with Undo and back). Find searches and picks together are limited to 30 a minute. Card pictures saved on this
    server reach them through their own link; nothing else behind the login does. With the switch off, their camera hides and uploads are refused. While their screen is
    open, the owner's camera hides on their side, and the owner's phone shows their cards on a **View** page
    (the card, its price, sources and links, and the printing, condition and quantity picked) with a note that
    the cards are theirs to change; every change to them from the owner's phone is refused. Once their screen
    closes, the owner can change both sides again. Their own review page has the same layout as the owner's
    (✕, Back, Skip, Use match, other matches and Search under the prices, a Remove photo button); Enhanced
    Search, Read again and Add by hand need a login, so they aren't there. Tapping one of the owner's cards
    opens the same View page, look only. Each of their pages ends with the app's logo and name. Duplicates shows on their phone too: they settle their own side's sets (✕, put back, Not this card,
    Keep N) and see yours look only; while they're on, your Compare page for their side is look only and refuses
    changes. A mainland Chinese card's picture reaches them through their own link, only for a card matched in
    this trade.
29. They agree on their phone; the Agree page then shows "On their phone" or "Agreed" for them instead of a tick.
    An agreement counts only while the trade hasn't changed since. Finish and every change they make take turns,
    so a change at the same moment as Finish clears the agreement instead of slipping through.
30. Their actions show in the Activity log for the owner (invite opened, photo added or removed, match changed,
    agreed) with the trade and time only: no internet address or device. Deleting the trade deletes their
    photos and the invite with it. The phone must reach the server over the internet; see
    [deploy](../deploy.md#letting-a-trade-partner-in).

### After a restart

31. A restart carries on with scans: photos that were being read are read again, and photos waiting in a
    batch stay until someone adds, removes or deletes them.

## Rules and limits

- Nothing is sent to a cloud service; photos are read on the server's CPU.
- Searches and page loads always come before reading photos.
- A photo is kept only until its card is added or the photo is deleted; scan photos aren't in backups.
- The scanner never gets the CardTrader token or the admin password from the environment.
- Live camera support on desktop Safari isn't a goal; upload works there.

## Interfaces

- Pages: `/scans`, `/scans/trade`, `/scans/{batch_id}` and its `photos`, `photos/remove`, `piles`, `pile/{pile}`,
  `review`, `duplicates`, `duplicates/keep`, `duplicates/doubt`, `agree`, `agree/status`, `invite`,
  `invite/add`, `invite/qr.svg`, `name`, `from`, `add`, `finish` and `delete` routes; `/t/{token}` (the other
  person's pages: `code`, `live`, `photos`, `photos/remove`, `photo/{id}`, `card-picture/{name}`, `pile/{pile}`, `agree`, `item/{id}/price`, `view/{id}`, `duplicates` and its keep, doubt, drop and put-back routes, `chs-img/{collection}/{number}`, `review`, `item/{id}` and its match, save,
  undo, pass, remove, cancel, find and found routes); `/scans/item/{scan_id}/details` (the review page) and its language, use, match, save, undo,
  pass, cancel, skip, put-back, retry, picture, price, found, sets and link routes; `/scans-finished/clear`;
  `/account/data/scanning`.
- Code: `app/scans.py`, `app/scanner.py`, `app/scan_worker.py`, `app/scanning.py`, `app/pictures.py`,
  `app/settings.py` (`scanner_mode`), `app/routes/scans.py`, `app/trade_link.py`, `app/routes/trade_link.py`.
- Tables: `scan_batches` (`touched_at`), `scans` (`by_guest`, `trade_price`), `trade_invites`, `trade_agreed`, `scan_matches`, `jobs`, `picture_lookups`, `app_meta` (heartbeat).
- Settings: `DEXSTASH_SCANNER`, `COMPOSE_PROFILES`, `DEXSTASH_APP_MEMORY`, `DEXSTASH_PICTURE_MODEL_URL` (see
  [deploy](deploy.md)).
- Related specs: [architecture](architecture.md), [My Stash](my-stash.md), [prices](prices.md),
  [sets and search](sets-and-search.md), [data sources](data-sources.md).

## Open questions

- None yet.
