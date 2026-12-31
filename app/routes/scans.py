"""Scans pages."""
from datetime import timedelta
from html import escape
import re
import sqlite3
import threading
import time
from urllib.parse import quote, unquote, urlsplit

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from .. import catalog, db, display, extras, inventory, prices, scans, search, spending
from .. import binders, celebrate, clock, fx, jobs, sync, tcgdex, trade_link
from ..tcgdex import LANGUAGES
from .. import web
from .imports import import_match_row
from ..web import (_Route, _binder_choice, _chinese_set_to_load, _ensure_card, _in_thread, _is_owner, _links,
                   _picture_reply, _pictures_ready, _price, _prices_for, _scan_problem, _store_price, background,
                   conn, current_user, link_label, log, picture_saver, templates)

router = APIRouter(route_class=_Route)


def _scan_batch_or_404(user, batch_id: int) -> dict:
    batch = scans.get_batch(conn, user["collection_id"], batch_id)
    if batch is None:
        raise HTTPException(404)
    return batch


def _scan_or_404(user, scan_id: int) -> dict:
    scan = scans.get_scan(conn, user["collection_id"], scan_id)
    if scan is None:
        raise HTTPException(404)
    return scan


def guest_has(scan: dict, batch: dict | None = None) -> bool:
    """A trade's photo on the other person's side while their phone has the trade open (the Live dot): theirs to
    change (#62, 4 Dec). Once they close it, you can drive both sides again."""
    if scans.side_of(scan) != "theirs":
        return False
    batch = batch or scans.get_batch(conn, scan["collection_id"], scan["batch_id"])
    return bool(batch and scans.is_trade(batch) and trade_link.connected(trade_link.open_for(conn, batch["id"])))


def _changeable_or_409(user, scan_id: int) -> dict:
    """The photo, if you may change it now: not one of the other person's while they're on the trade."""
    scan = _scan_or_404(user, scan_id)
    if guest_has(scan):
        batch = scans.get_batch(conn, scan["collection_id"], scan["batch_id"])
        raise HTTPException(409, f"{batch['trade_with']} is on the trade now, so their cards are theirs to change.")
    return scan


def _scan_item_context(user, scan: dict, batch: dict, message: str | None = None) -> dict:
    return {"user": user, "s": scan, "batch": batch, "languages": LANGUAGES, "scan_languages": tcgdex.SCAN_CHOICES,
            "scan_tags": scans.SCAN_LANGS, "slang": scans.lang_of(scan or {}, batch),  # The photo's own language
            "pictures_ready": _pictures_ready(),
            "variants": inventory.VARIANTS,
            "conditions": inventory.CONDITIONS, "origins": inventory.ORIGINS, "message": message}


INACTIVE_AFTER = timedelta(hours=24)


def _inactive(batch: dict, quiet_since: str) -> bool:
    """Nothing in the batch changed since quiet_since (24 hours ago); a photo still being read keeps it active."""
    return not batch["reading"] and (batch.get("touched_at") or batch["created_at"]) < quiet_since


@router.get("/scans")
def scans_view(request: Request, user=Depends(current_user)):
    """The Scan tab (#62): Start Scan and Start Trade, then the batches To review, Inactive and Completed. A batch is
    Completed once every photo is added or removed; Inactive when it isn't and nothing in it changed for 24 hours."""
    batches = scans.batches(conn, user["collection_id"])
    quiet_since = clock.since(INACTIVE_AFTER)
    for b in batches:
        b["review"] = scans.review_count(conn, b["id"]) if b["to_confirm"] else 0
        b["totals"] = _trade_totals(b) if scans.is_trade(b) else None
        b["value"] = None if b["totals"] else _batch_value(b)
    return templates.TemplateResponse(request, "scans.html", {
        "user": user, "origins": inventory.ORIGINS,
        "to_review": [b for b in batches if (b["reading"] or b["to_confirm"]) and not _inactive(b, quiet_since)],
        "inactive": [b for b in batches if (b["reading"] or b["to_confirm"]) and _inactive(b, quiet_since)],
        "completed": [b for b in batches if not b["reading"] and not b["to_confirm"]],  # as Clear completed sees it
        "languages": LANGUAGES, "scan_languages": tcgdex.SCAN_CHOICES, "error": request.query_params.get("error"),
        "problem": _scan_problem() if web.scan_worker.available() else "The photo reader isn't installed yet. "
                   "Run pip install rapidocr onnxruntime, then restart the app. Photos you take wait until then.",
    })


@router.post("/scans")
def scans_start(request: Request, user=Depends(current_user)):
    """One New batch button; each photo's language is worked out as it's read."""
    batch_id = scans.create_batch(conn, user["collection_id"], user["id"], None, "auto")
    return RedirectResponse(f"/scans/{batch_id}?camera=1", status_code=303)


@router.post("/scans/trade")
def scans_start_trade(trading_with: str = Form(""), user=Depends(current_user)):
    """Start a trade: a batch with two sides, named after who it's with. Scanning starts on Your cards."""
    if not trading_with.strip():
        return RedirectResponse(f"/scans?error={quote('Type who you are trading with.')}", status_code=303)
    batch_id = scans.create_batch(conn, user["collection_id"], user["id"], None, "auto", trade_with=trading_with)
    return RedirectResponse(f"/scans/{batch_id}?camera=1&side=mine", status_code=303)


@router.post("/scans/item/{scan_id}/language")
def scan_language(request: Request, scan_id: int, lang: str = Form(...), user=Depends(current_user)):
    """The row's language tag, changed by hand. The card is looked up again in that language."""
    scan = _changeable_or_409(user, scan_id)
    if scans.set_language(conn, scan, lang):
        web.scan_worker.start()
    return _after_scan_action(request, user, scans.get_scan(conn, user["collection_id"], scan_id))


@router.get("/scans/photo/{scan_id}")
def scan_photo(scan_id: int, size: str = "", user=Depends(current_user)):
    """A scan's photo; size=small gives its small copy (#184), for the review page and lists."""
    scan = _scan_or_404(user, scan_id)
    path = scans.preview_path(scan) if size == "small" else scans.photo_path(scan)
    if path is None:
        raise HTTPException(404)
    return _picture_reply(path, {"Cache-Control": "private, max-age=3600"})


def _after_scan_action(request: Request, user, scan: dict, message: str | None = None, back: str = ""):
    """Back to the batch, or to the page the action came from (back: a path on this site)."""
    to = back if back.startswith("/scans/") else f"/scans/{scan['batch_id']}"
    if request.headers.get("HX-Request"):
        trigger = "dsGot" if celebrate.waiting(user) else "scan-changed"  # a chased card just added: /got
        return Response(status_code=204, headers={"HX-Trigger": trigger})
    return RedirectResponse(to, status_code=303)


def _first_printing(card_id: str) -> str:
    """The printing a quick Add uses: the first one TCGplayer lists for the card."""
    card = conn.execute("SELECT * FROM cards WHERE id = ?", (card_id,)).fetchone()
    card_prices, pricing = _prices_for(card_id, card)
    priced = [v for v in prices.by_variant(card_prices) if v in prices.real_variants(card_prices)] or prices.listed(pricing)
    if not priced:  # an Add (not a page): TCGdex says which printings TCGplayer lists
        priced = prices.listed((web._live_card(card_id) or {}).get("pricing"))
    return inventory.default_variant(inventory.offered_variants(card, set(priced)), priced)


@router.post("/scans/item/{scan_id}/add")
def scan_add(
    request: Request, scan_id: int, pick: int = Form(0), variant: str = Form(""), condition: str = Form(""),
    quantity: int = Form(0), origin: str = Form(""), user=Depends(current_user),
):
    """Adds the scan's card. Without a printing, condition or quantity, it uses
    what was picked in Text search, else Near Mint, 1, the first TCGplayer printing."""
    scan = _changeable_or_409(user, scan_id)
    if not 0 <= pick < len(scan["guesses"]):
        raise HTTPException(400, "Pick one of the cards, or use Find it.")
    guess = scan["guesses"][pick]
    our_card_id = _ensure_card(guess.get("lang", "en"), guess["set_id"], guess["id"])
    chosen = pick == 0 and scan["variant"]
    variant = variant or (scan["variant"] if chosen else "") or _first_printing(our_card_id)
    condition = condition or (scan["condition"] if chosen else "") or "NM"
    quantity = quantity or (scan["quantity"] if chosen else 0) or 1
    try:
        scans.add_card(conn, scan, user["id"], our_card_id, variant, condition, quantity, origin or scan_batch_origin_of(scan))
    except ValueError as e:
        raise HTTPException(400, str(e))
    _store_price(our_card_id)
    return _after_scan_action(request, user, scan)


def scan_batch_origin_of(scan: dict) -> str | None:
    row = conn.execute("SELECT origin FROM scan_batches WHERE id = ?", (scan["batch_id"],)).fetchone()
    return row["origin"] if row else None


@router.post("/scans/item/{scan_id}/skip")
def scan_skip(request: Request, scan_id: int, back: str = Form(""), pile: str = Form(""), user=Depends(current_user)):
    """Remove photo from batch: it moves to Removed (Put back still works). From the review page (pile), the next
    photo in that pile opens; a ✕ in Duplicates (back) returns there."""
    scan = _changeable_or_409(user, scan_id)
    batch = _scan_batch_or_404(user, scan["batch_id"])
    following = scans.step(conn, scan, batch, pile) if pile else None
    scans.skip(conn, scan)
    if pile:
        return _review_next(scan, batch, pile, following)
    return _after_scan_action(request, user, scan, back=back)


@router.post("/scans/item/{scan_id}/put-back")
def scan_put_back(request: Request, scan_id: int, back: str = Form(""), user=Depends(current_user)):
    """Removed › Put back."""
    scan = _changeable_or_409(user, scan_id)
    if scans.put_back(conn, scan):
        status = scans.get_scan(conn, user["collection_id"], scan_id)["status"]
        if status == "waiting":
            web.scan_worker.start()
        elif status == "picture_waiting":
            web.picture_worker.start()
    return _after_scan_action(request, user, scan, back=back)


@router.post("/scans/item/{scan_id}/retry")
def scan_retry(request: Request, scan_id: int, user=Depends(current_user)):
    """Read again. From the review page it goes back to the batch, which shows the photo in Reading (#62)."""
    scan = _changeable_or_409(user, scan_id)
    if scans.retry(conn, scan):
        web.scan_worker.start()
    return _after_scan_action(request, user, scan)


def _find_ref(ref: str) -> tuple[str, str, str]:
    """A Find tile's own link as (lang, TCGdex card id, TCGdex set id): /cards/<id> for a stored card,
    /preview/<lang>/<TCGdex id> otherwise."""
    path = urlsplit(ref).path
    if path.startswith("/cards/"):
        card = conn.execute("SELECT c.id, c.set_id, s.language FROM cards c JOIN sets s ON s.set_id = c.set_id WHERE c.id = ?",
                            (unquote(path[len("/cards/"):]),)).fetchone()
        if card is None:
            raise HTTPException(404)
        lang, card_id, set_id = card["language"], catalog.tcgdex_set_id(card["id"]), catalog.tcgdex_set_id(card["set_id"])
    elif path.startswith("/preview/") and path.count("/") >= 3:
        lang, card_id = path[len("/preview/"):].split("/", 1)
        card_id, source = unquote(card_id), web.api_for(lang)  # an unknown language is a 400, not TCGdex's fault
        try:
            set_id = search.preview(source, card_id)["set_id"]
        except Exception as e:
            log.warning("couldn't load card %s from TCGdex: %s", card_id, e)
            raise HTTPException(502, "Couldn't load this card from TCGdex. Try again in a minute.")
    else:
        raise HTTPException(400)
    return lang, card_id, set_id


@router.post("/find/use")
def find_use(ref: str = Form(...), scan: str = Form(""), fix: str = Form(""), user=Depends(current_user)):
    """"Use this" on a Find result while finding the card for a photo or an import row."""
    lang, card_id, set_id = _find_ref(ref)
    if scan.isdigit():
        return scan_use(int(scan), card_id, set_id, lang, user)
    if fix.isdigit():
        return import_match_row(int(fix), card_id, set_id, lang, user)
    raise HTTPException(400)


@router.post("/scans/item/{scan_id}/use")
def scan_use(scan_id: int, card_id: str = Form(...), set_id: str = Form(...), lang: str = Form("en"),
             user=Depends(current_user)):
    """A card found by hand (card_id and set_id are TCGdex ids in lang) becomes the scan's pick; its review page
    opens, where Use match or Save answers it."""
    scan = _changeable_or_409(user, scan_id)
    if scan["status"] not in scans.OPEN:
        raise HTTPException(400, "This photo was already dealt with.")
    our_card_id = _ensure_card(lang, set_id, card_id)
    card = conn.execute("SELECT c.*, s.name AS set_name FROM cards c JOIN sets s ON s.set_id = c.set_id WHERE c.id = ?",
                        (our_card_id,)).fetchone()
    scans.use_card(conn, scan, {"id": card_id, "set_id": set_id, "lang": lang, "number": card["number"],
                                "name": card["name"], "image": card["image_url"], "set_name": card["set_name"],
                                "score": None, "sure": False, "by_hand": True})
    # Back to its review page as it was left (not opened afresh), so Skip or ✕ still puts the earlier match back.
    return RedirectResponse(f"/scans/item/{scan_id}/details?pile={_pile_name(scans.pile_of(_scan_or_404(user, scan_id)))}",
                            status_code=303)


_lookup: dict = {}


def _local_name(text: str, lang: str) -> str | None:
    """A Pokémon name typed in English, as it's printed on cards of lang (for Scan Details' Name box)."""
    if not web.names.available():
        return None
    t = web.names.translate(text, lang)
    return t.name if t else None


def _scan_lookup() -> scans.CardLookup:
    """One lookup shared by Text searches for a couple of minutes, so typing
    doesn't ask TCGdex for the set list on every key."""
    if "lookup" not in _lookup or _lookup["at"] < time.monotonic() - 120:
        _lookup.update(at=time.monotonic(), lookup=scans.CardLookup(conn, lambda lang: web.api_for(lang), _local_name))
    return _lookup["lookup"]


def _found_context(user, scan: dict, batch: dict, name: str | None, number: str | None, code: str | None,
                   edited: str = "") -> dict:
    """Scan Details' three boxes and tabs: filled from what was read until you type."""
    reading = scan["reading"]
    if name is None and number is None and code is None:
        name = reading.name or ""
        number = (reading.number or "") + (f"/{reading.total}" if reading.total else "")
        code = reading.code or ""
    q = {"name": (name or "").strip(), "number": (number or "").strip(), "code": (code or "").strip()}
    lang = scans.lang_of(scan, batch)
    return {"q": q, "results": scans.batch_results(_scan_lookup(), lang, **q), "lang": lang, "edited": edited,
            "load_set": _chinese_set_to_load(lang, q["code"] or reading.code), "owner": bool(user) and _is_owner(user),
            "loading": background.running("chs")}


@router.get("/scans/item/{scan_id}/found")
def scan_found(request: Request, scan_id: int, name: str | None = None, number: str | None = None,
               code: str | None = None, pile: str = "", edited: str = "", user=Depends(current_user)):
    """Find this card's results for what's typed in the three boxes (searched again as you type)."""
    scan = _scan_or_404(user, scan_id)
    batch = _scan_batch_or_404(user, scan["batch_id"])
    return templates.TemplateResponse(request, "_scan_found.html", {
        **_scan_item_context(user, scan, batch), **_found_context(user, scan, batch, name, number, code, edited),
        "pile": _pile_name(pile)})


@router.get("/scans/item/{scan_id}/sets")
def scan_set_suggestions(request: Request, scan_id: int, code: str = "", user=Depends(current_user)):
    """#62: sets whose name or code holds what's typed in the Set box; tapping one fills the box."""
    scan = _scan_or_404(user, scan_id)
    batch = _scan_batch_or_404(user, scan["batch_id"])
    return templates.TemplateResponse(request, "_scan_sets.html", {
        "sets": scans.set_suggestions(_scan_lookup(), scans.lang_of(scan, batch), code), "typed": code.strip()})


@router.post("/scans/item/{scan_id}/found")
def scan_found_pick(request: Request, scan_id: int, card_id: str = Form(...), set_id: str = Form(...), lang: str = Form("en"),
                    pile: str = Form(""), user=Depends(current_user)):
    """Use in Find this card: the card becomes the photo's match (Skip or back still put the old one back)."""
    scan = _changeable_or_409(user, scan_id)
    if scan["status"] not in scans.OPEN:
        raise HTTPException(400, "This photo was already dealt with.")
    our_card_id = _ensure_card(lang, set_id, card_id)
    card = conn.execute("SELECT c.*, s.name AS set_name FROM cards c JOIN sets s ON s.set_id = c.set_id WHERE c.id = ?",
                        (our_card_id,)).fetchone()
    scans.use_card(conn, scan, {"id": card_id, "set_id": set_id, "lang": lang, "number": card["number"],
                                "name": card["name"], "image": card["image_url"], "set_name": card["set_name"],
                                "score": None, "sure": False, "by_hand": True})
    if request.headers.get("HX-Request"):
        return _card_view(request, user, scan_id, pile=pile)
    return RedirectResponse(_review_url(scan_id, pile), status_code=303)


@router.post("/scans/{batch_id}/name")
def scan_batch_name(request: Request, batch_id: int, name: str = Form(""), note: str | None = Form(None),
                    user=Depends(current_user)):
    """Renames a batch from its screen (the box is sent as note)."""
    if scans.get_batch(conn, user["collection_id"], batch_id) is None:
        raise HTTPException(404)
    scans.set_batch_name(conn, batch_id, name if note is None else note)  # #62: the batch's note, its title
    if request.headers.get("HX-Request"):
        return Response(status_code=204)
    return RedirectResponse(f"/scans/{batch_id}", status_code=303)


@router.post("/scans/item/{scan_id}/picture")
def scan_send_to_pictures(request: Request, scan_id: int, back: str = Form(""), user=Depends(current_user)):
    """Moves the photo into the Picture search queue."""
    scan = _changeable_or_409(user, scan_id)
    if not _pictures_ready():
        raise HTTPException(400, "Enhanced Search isn't turned on. An admin can turn it on in Data sources.")
    if scans.send_to_pictures(conn, scan):
        web.picture_worker.start()
    # #62: from the review page it goes back to the batch, which shows the photo in Reading until it's done.
    return _after_scan_action(request, user, scan)


def _offer(lang: str, card_id: str, quiet: bool = True) -> dict:
    """A match's printings and prices (card_id is TCGdex's id in lang). Nothing is stored for a card you don't have.
    quiet: when TCGdex can't be reached the offer has no price; otherwise the error is raised (tile prices count them)."""
    our = catalog.local_id(lang, card_id)
    card = conn.execute("SELECT c.*, s.name AS set_name FROM cards c JOIN sets s ON s.set_id = c.set_id WHERE c.id = ?",
                        (our,)).fetchone()
    card_prices, pricing, extra, twin = [], None, None, None
    if card is not None:
        card_prices, pricing = _prices_for(our, card)
        extra = extras.get(conn, our)
        offered = inventory.offered_variants(card, prices.real_variants(card_prices))
        twin = card["twin_name"]
    elif lang in LANGUAGES:
        try:
            found = search.preview(web.api_for(lang), card_id)
            card_prices, pricing = _prices_for(our, found, found["detail"])
            flags = {"has_normal": "normal", "has_reverse": "reverse", "has_holo": "holo", "has_first_ed": "firstEdition"}
            card = {f: bool((found.get("variants") or {}).get(k)) for f, k in flags.items()}
        except Exception:
            if not quiet:
                raise
            card = None  # TCGdex can't be reached: no price, links still work
        offered = inventory.offered_variants(card, prices.real_variants(card_prices))
    else:
        offered = ["normal"]
    price_map = prices.by_variant(card_prices)
    priced = [v for v in price_map if v in prices.real_variants(card_prices)] or prices.listed(pricing)
    return {"our": our, "stored": card is not None and not isinstance(card, dict), "rows": card_prices, "pricing": pricing,
            "extra": extra, "twin_name": twin, "offered": offered, "price_map": price_map,
            "default": inventory.default_variant(offered, priced)}


def _offer_price(offer: dict, variant: str, condition: str = "NM") -> float | None:
    price_map = offer["price_map"]
    if variant not in price_map and price_map:  # ≈ English only: the closest printing's
        variant = prices.nearest(variant, price_map) or variant
    row = next((r for r in offer.get("rows") or [] if r.get("variant") == variant), {})
    return prices.copy_price(price_map.get(variant), condition, row.get("by_condition"))


def _match_info(user, lang: str, card_id: str, name: str, number: str, set_name: str, offer: dict | None = None,
                variant: str | None = None) -> dict:
    """Price, links and how many you have, for a match in the card view.
    card_id is TCGdex's id in lang. Nothing is stored for a card you don't have."""
    offer = offer or _offer(lang, card_id)
    our = offer["our"]
    # user None: the other person on a trade's live link, who never sees what's in your stash
    owned = sum(h["quantity"] for h in inventory.holdings(conn, user["collection_id"], our)) if offer["stored"] and user else 0
    about = {"id": our, "name": name, "number": number, "set_name": set_name, "twin_name": offer["twin_name"]}
    variant = variant if variant in inventory.VARIANTS else offer["default"]
    price_map = offer["price_map"]
    shown = variant if variant in price_map or not price_map else (prices.nearest(variant, price_map) or variant)
    links = _links(about, lang, offer["pricing"], offer["extra"], our)
    source = prices.sources(offer["rows"], offer["extra"], links["tcg_url"]).get(shown)
    mine = offer["extra"] or {}

    def check(site: str, exact: bool) -> str | None:
        """After a Search link is tapped, ask for the link you found. Only searches ask."""
        return None if exact or mine.get(f"{site}_url") else "search"
    # Round 27: one line per source (as the card page's Every price), each linking to where its price came from.
    more = web._price_more(about, offer["rows"], offer["extra"] or {}, links, shown)
    lines = more["lines"].get(more["shown"]) or []
    if not lines and price_map.get(shown) is not None:  # TCGCSV's price for a set someone browsed (nothing stored)
        lines = [{"name": "TCGplayer", "kind": "sales", "note": "TCGCSV", "url": links["tcg_url"] if links["tcg_exact"] else None,
                  "left_out": False, "amount": display.money(price_map[shown]), "at": None}]
    return {"lines": lines, "kinds": web.kinds_line(lines),
            "price": price_map.get(shown), "variant_label": inventory.VARIANTS.get(shown) if shown in price_map else None,
            "source": source, "owned": owned, "tcg_url": links["tcg_url"], "pc_url": links["pc_url"],
            "ebay_url": links["ebay_url"], "ct_url": links["ct_url"], "ct_exact": links["ct_exact"],
            "tcg_check": check("tcgplayer", links["tcg_exact"]), "pc_check": check("pricecharting", links["pc_exact"]),
            "tcg_exact": links["tcg_exact"], "pc_exact": links["pc_exact"],
            "view": f"/preview/{quote(lang)}/{quote(card_id)}",
            "sources": prices.sources(offer["rows"], offer["extra"], links["tcg_url"])}


class TilePrices:
    """Prices on the batch grid's tiles. A card whose prices are stored here is priced at once;
    any other is looked up on a background thread, taking turns with other requests to TCGdex, and its tile is
    drawn again when the price is in. After a few failed lookups in a row the thread stops for a while."""

    FRESH = 1800
    FAILURES = 3   # failed lookups in a row before the thread stops,
    REST = 60      # and no new lookups for this many seconds

    def __init__(self):
        self.offers: dict[str, tuple[float, dict]] = {}
        self.waiting: dict[str, tuple[str, str, int]] = {}
        self.lock = threading.Lock()
        self.thread: threading.Thread | None = None
        self.resting_until = 0.0

    def get(self, lang: str, card_id: str, batch_id: int) -> dict | None:
        our = catalog.local_id(lang, card_id)
        hit = self.offers.get(our)
        if hit and hit[0] > time.monotonic() - self.FRESH:
            return hit[1]
        if conn.execute("SELECT 1 FROM prices WHERE card_id = ? UNION ALL SELECT 1 FROM typed_prices WHERE card_id = ? "
                        "LIMIT 1", (our, our)).fetchone():
            return self._keep(our, _offer(lang, card_id))
        with self.lock:
            if time.monotonic() < self.resting_until:
                return None
            self.waiting.setdefault(our, (lang, card_id, batch_id))
            if self.thread is None:
                self.thread = jobs.thread(self.run, "tile-prices")
        return None

    def forget(self, our: str) -> None:
        """A price was typed or removed for this card: its tiles work it out again at the next look."""
        with self.lock:
            self.offers.pop(our, None)

    def _keep(self, our: str, offer: dict) -> dict:
        now = time.monotonic()
        with self.lock:
            for old in [k for k, (at, _) in self.offers.items() if at < now - self.FRESH]:
                del self.offers[old]
            self.offers[our] = (now, offer)
        return offer

    def run(self) -> None:
        failed = 0
        while True:
            with self.lock:
                if not self.waiting:
                    self.thread = None
                    return
                our, (lang, card_id, batch_id) = next(iter(self.waiting.items()))
            try:
                self._keep(our, _offer(lang, card_id, quiet=False))
                failed = 0
                # the batch page fetches rows whose rev changed, so its tiles get the price
                conn.execute("UPDATE scans SET rev = rev WHERE batch_id = ? AND guesses_json LIKE ?",
                             (batch_id, f'[{{"id": "{card_id}"%'))
                conn.commit()
            except Exception as e:
                log.info("tile price for %s: %s", our, e)
                # not asked again at once; an empty price list, as the tile's condition price reads it (#162)
                self._keep(our, {"our": our, "rows": [], "price_map": {}, "offered": ["normal"], "default": "normal"})
                failed += 1
                if failed >= self.FAILURES:
                    with self.lock:
                        self.waiting.clear()
                        self.resting_until = time.monotonic() + self.REST
                        self.thread = None
                    log.info("tile prices stopped for %d seconds after %d failed lookups", self.REST, failed)
                    return
            finally:
                with self.lock:
                    self.waiting.pop(our, None)

    def wait(self) -> None:
        thread = self.thread
        if thread:
            thread.join()


tile_prices = TilePrices()
# A typed price shows on its tiles and in the totals at once.
extras.PRICE_CHANGED.append(lambda card_id: tile_prices.forget(card_id))


def _tile(scan: dict, batch: dict) -> dict | None:
    """A matched photo's tile: the price for the chosen printing and condition, and the printing · condition · ×qty line."""
    if not scans.matched(scan):
        return None
    g = scan["guesses"][0]
    offer = tile_prices.get(g.get("lang") or scans.lang_of(scan, batch), g["id"], batch["id"])
    variant = scan["variant"] if scan["variant"] in inventory.VARIANTS else (offer["default"] if offer else None)
    condition = scan["condition"] or "NM"
    price = _offer_price(offer, variant, condition) if offer and variant else None
    # A trade price (#62) counts only while no source has a price; a source's price takes over once it comes.
    traded = price is None and scan.get("trade_price") is not None
    return {"known": offer is not None or traded, "price": scan["trade_price"] if traded else price, "trade_price": traded,
            "variant": variant, "label": inventory.VARIANTS.get(variant or ""), "condition": condition,
            "quantity": scan["quantity"] or 1}


def _scan_options(scan: dict, lang: str) -> list[dict]:
    """Every card the card view can offer for a photo: the text guesses, then
    Enhanced Search's matches, each with its likeness word."""
    out = []
    for i, g in enumerate(scan["guesses"]):
        out.append({**g, "src": "guess", "pick": i, "lang": g.get("lang") or lang,
                    "word": scans.guess_word(g, first=i == 0), "by_hand": g.get("by_hand")})
    seen = {(o["lang"], o["id"]) for o in out}
    for i, (m, word) in enumerate(zip(scan["matches"], scans.picture_words(scan["matches"]))):
        if (m["lang"], m["id"]) not in seen:
            out.append({**m, "src": "picture", "pick": i, "word": word})
    return out


def _copy_context(user, scan: dict, batch: dict, applied: bool) -> dict:
    """On a trade, a photo of your card shows which of your copies leaves the stash."""
    if not (applied and scans.is_trade(batch) and scans.side_of(scan) == "mine"):
        return {"trading": False}
    return {"trading": True, "copies": scans.owned_lines(conn, user["collection_id"], scans.match_card_id(scan, batch)),
            "leaving": scans.leaving_line(conn, scan, batch)}


def _pile_name(pile: str | None) -> str:
    return pile if pile in scans.PILES else "review"


def _review_url(scan_id: int, pile: str = "", undo: int | None = None, step: bool = False) -> str:
    """The review page for one photo, stepping through pile. step: reached by Skip, Use match, back or Undo, so
    back keeps the way you came; otherwise it was opened from the batch or a list and the way starts there."""
    return (f"/scans/item/{scan_id}/details?open=1&pile={_pile_name(pile)}" + (f"&undo={undo}" if undo else "")
            + ("&via=step" if step else ""))


TRAIL = 20


def _trail(request: Request, batch: dict) -> list[int]:
    """The photos opened one after another in this batch's review, oldest first (back walks it)."""
    kept = request.session.get("rv_trail") or {}
    return list(kept.get("ids") or []) if kept.get("batch") == batch["id"] else []


def _trail_add(request: Request, batch: dict, scan_id: int, step: bool) -> None:
    """A photo opened: it joins the way (going back to one already on it cuts the way there)."""
    ids = _trail(request, batch) if step else []
    ids = ids[:ids.index(scan_id)] if scan_id in ids else ids
    # The last 20 only: the session is a cookie, and with Undo's snapshot it must stay under the browser's 4 KB.
    request.session["rv_trail"] = {"batch": batch["id"], "ids": (ids + [scan_id])[-TRAIL:]}


def _back_from(request: Request, scan: dict, batch: dict, pile: str) -> int | None:
    """Back on the review page: the photo opened before this one, else the one before it in the pile."""
    ids = _trail(request, batch)
    if ids and ids[-1] == scan["id"]:
        for i in reversed(ids[:-1]):  # one removed or added since is passed over
            s = scans.get_scan(conn, scan["collection_id"], i)
            if s and s["status"] in scans.OPEN:
                return i
    return scans.step(conn, scan, batch, pile, -1)


def _leave_url(batch: dict, scan: dict, pile: str) -> str:
    """✕ (or back from the first photo): the Matched or Added list it was opened from, else the batch."""
    if pile in ("matched", "added"):
        return f"/scans/{batch['id']}/pile/{pile}" + (f"?side={scans.side_of(scan)}" if scans.is_trade(batch) else "")
    return _batch_url(batch, scan)


def _batch_url(batch: dict, scan: dict | None = None, undo: int | None = None) -> str:
    """The batch screen; a trade opens on the photo's side."""
    query = {"side": scans.side_of(scan)} if scan and scans.is_trade(batch) else {}
    if undo:
        query["undo"] = undo
    return f"/scans/{batch['id']}" + ("?" + "&".join(f"{k}={v}" for k, v in query.items()) if query else "")


def _review_next(scan: dict, batch: dict, pile: str, following: int | None, undo: int | None = None):
    """After an answer: the next photo in the pile, or the batch after the last one."""
    to = _review_url(following, pile, undo, step=True) if following else _batch_url(batch, scan, undo)
    return RedirectResponse(to, status_code=303)


def _card_view(request: Request, user, scan_id: int, src: str = "guess", pick: int = 0, fresh: bool = False,
               message: str | None = None, pile: str = "", step: bool = False):
    """The review page (#62; it replaced the card view): your photo next to the match, the card and its prices and
    links, then how it will be added, other matches and Search, and Remove photo. From To review the footer is
    Skip / Use match; from Matched, Save. fresh: just opened, so Skip and back have something to go back to."""
    scan = _scan_or_404(user, scan_id)
    batch = _scan_batch_or_404(user, scan["batch_id"])
    if guest_has(scan, batch):  # theirs to change while they're on the trade: View
        pile = _pile_name(pile or scans.pile_of(scan))
        ctx = trade_view_context(scan, batch, "theirs", pile, templates.env.globals["card_pics"],
                                 lambda i: f"/scans/item/{i}/details?pile={pile}")
        return templates.TemplateResponse(request, "scan_view_page.html", {
            **ctx, "user": user, "batch": batch, "owner_label": batch["trade_with"],
            "photo_src": f"/scans/photo/{scan['id']}?v={scan['photo'][:12]}" if scan["photo"] else None,
            "close_href": f"/scans/{batch['id']}?side=theirs",
            "note": f"{batch['trade_with']} is on the trade now, so their cards are theirs to change. You can look."})
    if fresh and scan["status"] in scans.OPEN:
        scans.snapshot(conn, scan)
        scan = _scan_or_404(user, scan_id)
    if fresh:
        _trail_add(request, batch, scan_id, step)
    pile = _pile_name(pile or scans.pile_of(scan))
    options = _scan_options(scan, scans.lang_of(scan, batch))
    current = next((o for o in options if o["src"] == src and o["pick"] == pick), options[0] if options else None)
    applied = bool(current) and scans.matched(scan) and current["src"] == "guess" and current["pick"] == 0
    offer = _offer(current["lang"], current["id"]) if current else None
    variant = scan["variant"] if applied and scan["variant"] in inventory.VARIANTS else (offer["default"] if offer else None)
    offered = list(offer["offered"]) if offer else []
    if variant and variant not in offered:
        offered = [variant] + offered
    info = _match_info(user, current["lang"], current["id"], current["name"], current["number"],
                       current.get("set_name", ""), offer, variant) if current else None
    if info is not None:
        from .. import cardtrader
        info["checking"] = scan_prices_running(batch)
        info["ct_checking"] = info["checking"] and bool(cardtrader.token()) and \
            not any(l["name"] == "CardTrader" for l in info["lines"])
    at, total = scans.position(conn, scan, batch, pile)
    undo = request.query_params.get("undo", "")
    ctx = {**_scan_item_context(user, scan, batch, message), "options": options, "current": current, "info": info,
           "applied": applied, "offer": offer, "offered": offered, "variant": variant,
           "condition": (scan["condition"] or "NM") if applied else "NM",
           "quantity": (scan["quantity"] or 1) if applied else 1, "paid": scan["paid"] if applied else None,
           "pile": pile, "pile_title": scans.PILE_TITLES[pile], "at": at, "total": total,
           "prev_id": _back_from(request, scan, batch, pile), "undo": _undo_offer(request, undo),
           "binder_on": bool(batch.get("binder")) and not scans.is_trade(batch), "word_class": scans.LIKENESS_CLASS,
           **_copy_context(user, scan, batch, applied), **_found_context(user, scan, batch, None, None, None)}
    if request.headers.get("HX-Request"):
        return templates.TemplateResponse(request, "_scan_details.html", ctx)
    return templates.TemplateResponse(request, "scan_details_page.html", ctx)


def trade_view_context(scan: dict, batch: dict, side: str, pile: str, pics, url) -> dict:
    """What a View page shows (#62, 4 Dec): the photo's match, its price, sources and links, and how it's set, as
    text; where it sits in its pile on that side; url(scan_id) for Back and Next. pics(card_id, image) gives the
    pictures this phone may load. Nothing about anyone's stash."""
    options = _scan_options(scan, scans.lang_of(scan, batch))
    current = options[0] if options else None
    offer = _offer(current["lang"], current["id"]) if current else None
    variant = scan["variant"] if scan["variant"] in inventory.VARIANTS else (offer["default"] if offer else None)
    info = _match_info(None, current["lang"], current["id"], current["name"], current["number"],
                       current.get("set_name", ""), offer, variant) if current else None
    ids = scans.pile_ids(conn, batch, pile, side)
    at = ids.index(scan["id"]) + 1 if scan["id"] in ids else 0
    summary = " · ".join(x for x in (inventory.VARIANTS.get(variant, ""),
                                     inventory.CONDITION_LABELS.get(scan["condition"] or "NM", scan["condition"] or "NM"),
                                     f"{scan['quantity'] or 1} cop{'y' if (scan['quantity'] or 1) == 1 else 'ies'}") if x) if current else ""
    return {"current": current, "info": info, "summary": summary, "at": at, "total": len(ids),
            "cp": pics(catalog.local_id(current.get("lang") or "en", current["id"]) if ":" not in current["id"] else current["id"],
                       current.get("image")) if current else [],
            "back_href": url(ids[at - 2]) if at > 1 else None, "next_href": url(ids[at]) if 0 < at < len(ids) else None}


def _undo_offer(request: Request, undo: str) -> dict | None:
    """The Undo bar after an answer: what was answered, while the session still holds how it was before."""
    kept = request.session.get("scan_undo") or {}
    if not undo.isdigit() or kept.get("id") != int(undo):
        return None
    return {"id": kept["id"], "text": kept.get("text", "Saved"), "pile": kept.get("pile", "review")}


@router.post("/scans/camera-problem")
async def scan_camera_problem(request: Request, user=Depends(current_user)):
    """Why the live camera didn't open, for the Activity log (the error name and the browser only)."""
    try:
        body = await request.json()
    except Exception:
        body = {}
    name = re.sub(r"[^A-Za-z]", "", str(body.get("name") or ""))[:40] or "Unknown"
    detail = " ".join(str(body.get("detail") or "").split())[:200]
    agent = " ".join(request.headers.get("user-agent", "").split())[:200]
    log.warning("live camera didn't open: %s %s | %s", name, detail, agent)
    return Response(status_code=204)


@router.post("/scans/item/{scan_id}/link")
def scan_link(request: Request, scan_id: int, site: str = Form(...), lang: str = Form(...), set_id: str = Form(...),
              card_id: str = Form(...), url: str = Form(""), pc_price: str = Form(""), user=Depends(current_user)):
    """After a TCGplayer or PriceCharting search is tapped in scan review, the link you found is
    saved on the matched card (never read; a PriceCharting link can bring the price you saw)."""
    _scan_or_404(user, scan_id)
    if site not in ("tcgplayer", "pricecharting"):
        raise HTTPException(400)
    label = web.LINK_LABELS[site]
    our = _ensure_card(lang, set_id, card_id)
    lc = {"action": f"/scans/item/{scan_id}/link", "site": site, "lang": lang, "set_id": set_id, "card_id": card_id}
    try:
        saved, _ = extras.add_link(conn, our, user["id"], url)  # The site is the pasted link's
        if saved == "pricecharting" and pc_price.strip():
            extras.save(conn, our, user["id"], pc_price=_price(pc_price))
    except (ValueError, HTTPException) as e:
        message = e.detail if isinstance(e, HTTPException) else str(e)
        return templates.TemplateResponse(request, "_scan_link_check.html",
                                          {"lc": lc, "label": label, "message": message, "paste": True, "error": True})
    picture_saver.queue([our])
    return templates.TemplateResponse(request, "_scan_link_check.html",
                                      {"lc": lc, "label": label, "message": f"Saved the {link_label(saved, url)} link.",
                                       "paste": False})


@router.get("/scans/item/{scan_id}/details")
def scan_details(request: Request, scan_id: int, src: str = "guess", pick: int = 0, pile: str = "",
                 open: str = "", via: str = "", user=Depends(current_user)):
    """The review page. ?open=1 when it's opened from the batch or the previous photo (Skip and back go back to
    how the photo was then); pile is the pile it steps through; via=step when Skip, Use match, back or Undo led
    here, so back retraces the way."""
    return _card_view(request, user, scan_id, src, pick, fresh=bool(open), pile=pile, step=via == "step")


@router.post("/scans/item/{scan_id}/match")
def scan_use_match(request: Request, scan_id: int, src: str = Form("guess"), pick: int = Form(0), pile: str = Form(""),
                   user=Depends(current_user)):
    """Tapping another guess or Enhanced Search match: it takes the match's place ("Picked by you"); only Use match
    or Save answers, and Skip or back put the old one back."""
    scan = _changeable_or_409(user, scan_id)
    try:
        if src == "picture":
            if not 0 <= pick < len(scan["matches"]) or scan["status"] not in scans.OPEN:
                raise ValueError("Pick one of the matches.")
            m = scan["matches"][pick]
            our_card_id = _ensure_card(m["lang"], m["set_id"], m["id"])
            card = conn.execute("SELECT c.*, s.name AS set_name FROM cards c JOIN sets s ON s.set_id = c.set_id "
                                "WHERE c.id = ?", (our_card_id,)).fetchone()
            scans.use_card(conn, scan, {"id": m["id"], "set_id": m["set_id"], "lang": m["lang"], "number": card["number"],
                                        "name": card["name"], "image": card["image_url"] or m.get("image"),
                                        "set_name": card["set_name"], "score": m.get("score"), "sure": False,
                                        "by_hand": True})
        else:
            scans.use_guess(conn, scan, pick)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if request.headers.get("HX-Request"):
        return _card_view(request, user, scan_id, pile=pile)
    return RedirectResponse(f"/scans/item/{scan_id}/details?pile={_pile_name(pile)}", status_code=303)


@router.post("/scans/item/{scan_id}/save")
def scan_save(request: Request, scan_id: int, variant: str = Form(""), condition: str = Form("NM"),
              quantity: int = Form(1), paid: str = Form(""), in_binder: str = Form(""), in_binder_shown: str = Form(""),
              next: str = Form(""), pile: str = Form(""), from_line: str = Form(""), user=Depends(current_user)):
    """Use match or Save & next (next=1: on to the next photo in the pile, with Undo; after a Matched list's last card,
    back to the list) or Save (back to the Matched list): how the
    card will be added, and it's answered (checked). In the binder is only on the form when the batch has a binder;
    otherwise the card keeps its setting. On a trade, from_line is which of your copies a photo of your card
    trades away."""
    scan = _changeable_or_409(user, scan_id)
    batch = _scan_batch_or_404(user, scan["batch_id"])
    keep_in = in_binder == "1" if in_binder_shown else bool(scan["in_binder"])
    before = scan.get("undo_json")
    try:
        scans.save(conn, scan, variant, condition, quantity, _price(paid) if paid.strip() else None, keep_in)
        if from_line.isdigit():
            scans.set_from_line(conn, _scan_or_404(user, scan_id), batch, int(from_line))
    except ValueError as e:
        raise HTTPException(400, str(e))
    pile = _pile_name(pile)
    g = scan["guesses"][0]
    request.session["scan_undo"] = {"id": scan_id, "before": before, "pile": pile,
                                    "text": f"{g.get('name', '')} #{g.get('number', '')} matched"}
    following = scans.step(conn, scan, batch, pile) if next else None
    if following:
        return _review_next(scan, batch, pile, following, undo=scan_id)
    if next and pile not in ("matched", "added"):
        return _review_next(scan, batch, pile, None, undo=scan_id)
    return RedirectResponse(f"/scans/{batch['id']}/pile/{pile}" + (f"?side={scans.side_of(scan)}"
                            if scans.is_trade(batch) else ""), status_code=303)


@router.post("/scans/item/{scan_id}/undo")
def scan_undo(request: Request, scan_id: int, user=Depends(current_user)):
    """Undo after Use match: the photo goes back to how it was before that answer, and opens again."""
    scan = _changeable_or_409(user, scan_id)
    kept = request.session.pop("scan_undo", None) or {}
    if kept.get("id") == scan_id and kept.get("before"):
        scans.restore(conn, {**scan, "undo_json": kept["before"], "status": scan["status"]})
    return RedirectResponse(_review_url(scan_id, kept.get("pile", "review"), step=True), status_code=303)


@router.post("/scans/item/{scan_id}/pass")
def scan_pass(scan_id: int, pile: str = Form(""), user=Depends(current_user)):
    """Skip: the photo stays as it was (a match tapped meanwhile is put back) and the next one in the pile opens."""
    scan = _changeable_or_409(user, scan_id)
    batch = _scan_batch_or_404(user, scan["batch_id"])
    scans.restore(conn, scan)
    return _review_next(scan, batch, _pile_name(pile), scans.step(conn, scan, batch, _pile_name(pile)))


@router.post("/scans/item/{scan_id}/cancel")
def scan_cancel(request: Request, scan_id: int, to: str = Form(""), pile: str = Form(""), user=Depends(current_user)):
    """✕ (to the Matched or Added list it came from, or the batch) or back (to=prev: the photo opened before this
    one, else the previous photo in the pile): changes made to this photo since it opened are thrown away."""
    scan = _scan_or_404(user, scan_id)
    batch = _scan_batch_or_404(user, scan["batch_id"])
    scans.restore(conn, scan)
    pile = _pile_name(pile)
    prev = _back_from(request, scan, batch, pile) if to == "prev" else None
    if not prev:
        request.session.pop("rv_trail", None)
    to_url = _review_url(prev, pile, step=True) if prev else _leave_url(batch, scan, pile)
    if request.headers.get("HX-Request"):
        return Response(status_code=204, headers={"HX-Redirect": to_url})
    return RedirectResponse(to_url, status_code=303)


@router.post("/scans/item/{scan_id}/line")
def scan_line(scan_id: int, variant: str = Form(""), condition: str = Form(""), quantity: int = Form(0),
              paid: str | None = Form(None), user=Depends(current_user)):
    """One card's printing, condition, quantity or price paid (kept for old pages; the card view saves with Save)."""
    scan = _changeable_or_409(user, scan_id)
    price = None if paid is None else (_price(paid) if paid.strip() else -1.0)
    try:
        scans.set_line(conn, scan, variant or None, condition or None, quantity or None, price)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return Response(status_code=204)


def _review_rows(user, batch: dict) -> list[dict]:
    """The matched photos Add would add, with the printings each card offers and what it starts as."""
    rows = []
    for s in scans.to_review(conn, batch["id"]):
        g = s["guesses"][0]
        lang = g.get("lang") or scans.lang_of(s, batch)
        try:
            our_card_id = _ensure_card(lang, g["set_id"], g["id"])
        except HTTPException as e:
            rows.append({"s": s, "g": g, "error": e.detail, "quantity": s["quantity"] or 1})
            continue
        card = conn.execute("SELECT * FROM cards WHERE id = ?", (our_card_id,)).fetchone()
        card_prices, pricing = _prices_for(our_card_id, card)
        priced = [v for v in prices.by_variant(card_prices) if v in prices.real_variants(card_prices)] or prices.listed(pricing)
        if not priced and s["variant"] not in inventory.VARIANTS:  # an Add: TCGdex says which printings TCGplayer lists
            priced = prices.listed((web._live_card(our_card_id) or {}).get("pricing"))
        offered = inventory.offered_variants(card, set(priced))
        variant = s["variant"] if s["variant"] in inventory.VARIANTS else inventory.default_variant(offered, priced)
        if variant not in offered:
            offered = [variant] + offered
        rows.append({"s": s, "g": g, "card_id": our_card_id, "offered": offered, "variant": variant,
                     "condition": s["condition"] or "NM", "quantity": s["quantity"] or 1, "paid": s["paid"],
                     "word": scans.guess_word(g)})
    return rows


@router.get("/scans/{batch_id}/review")
def scan_review(batch_id: int, pile: str = "review", side: str = "", user=Depends(current_user)):
    """Review on a pile (#62): its first photo's review page, or the batch when the pile is empty."""
    batch = _scan_batch_or_404(user, batch_id)
    ids = scans.pile_ids(conn, batch, _pile_name(pile), _side(batch, side))
    if not ids:
        return RedirectResponse(_batch_url(batch), status_code=303)
    return RedirectResponse(_review_url(ids[0], pile), status_code=303)


def _side(batch: dict, side: str | None) -> str | None:
    """The trade side shown (yours unless theirs is asked for); None on a batch."""
    return (side if side in scans.SIDES else "mine") if scans.is_trade(batch) else None


@router.post("/scans/{batch_id}/from")
def scan_batch_from(request: Request, batch_id: int, came: str = Form("none"), purchase_id: str = Form(""),
                    new_label: str = Form(""), new_cost: str = Form(""), to_binder: str = Form(""),
                    new_binder: str = Form(""), user=Depends(current_user)):
    """The From · Binder sheet's Done: kept on the batch for every Add from it."""
    batch = _scan_batch_or_404(user, batch_id)
    purchase = spending.get_purchase(conn, user["collection_id"], int(purchase_id)) if purchase_id.isdigit() else None
    if came == "add" and purchase is None:
        raise HTTPException(400, "Pick the purchase these came from.")
    if to_binder not in ("", "new") and not (to_binder.isdigit() and binders.get(conn, user["collection_id"], int(to_binder))):
        raise HTTPException(400, "Pick a binder.")
    if to_binder == "new" and not new_binder.strip():
        raise HTTPException(400, "Type a name for the new binder.")
    cost = None
    if came == "new" and new_cost.strip():
        cost = _price(new_cost)
    scans.set_from(conn, batch_id, came, purchase["id"] if purchase else None, new_label, cost, to_binder, new_binder)
    if request.headers.get("HX-Request"):
        return Response(status_code=204, headers={"HX-Refresh": "true"})
    return RedirectResponse(f"/scans/{batch['id']}", status_code=303)


@router.post("/scans/{batch_id}/add")
@router.post("/scans/{batch_id}/review")
async def scan_review_add(request: Request, batch_id: int, user=Depends(current_user)):
    """Add N to My Stash: every matched photo not yet added, with the batch's From · Binder choice.
    Photos still being read or with no match stay in the batch."""
    batch = _scan_batch_or_404(user, batch_id)
    form = await request.form()

    def work():  # Off the event loop (it reads TCGdex per card), as one transaction
        def fail(text: str):
            return RedirectResponse(f"/scans/{batch_id}?error={quote(text)}", status_code=303)

        came = form.get("came") or batch.get("came") or "none"  # add (to a purchase) | new (purchase) | none
        purchase_id = None
        if came == "add":
            chosen = str(form.get("purchase_id") or batch.get("purchase_id") or "")
            purchase = spending.get_purchase(conn, user["collection_id"], int(chosen)) if chosen.isdigit() else None
            if purchase is None:
                return fail("Pick the purchase these came from.")
            purchase_id = purchase["id"]
        elif came == "new":
            label = (form.get("new_label") or batch.get("new_label") or "").strip()
            cost = form.get("new_cost") or ("" if batch.get("new_cost") is None else str(batch["new_cost"]))
            if not label or not cost.strip():
                return fail("Type what it was and the total.")
        origin = "pack" if came in ("add", "new") else batch["origin"]  # old batches keep the origin they were started with
        lines = []
        for row in _review_rows(user, batch):  # every row checked before any card is added
            s = row["s"]
            if "error" in row:
                return fail(row["error"])
            paid_text = form.get(f"paid-{s['id']}")
            try:
                quantity = int(form.get(f"quantity-{s['id']}") or row["quantity"])
                paid = _price(paid_text) if paid_text is not None else row["paid"]
            except (ValueError, HTTPException):
                return fail(f"Check the quantity and price paid for {row['g']['name']}.")
            lines.append((row, form.get(f"variant-{s['id']}") or row["variant"],
                          form.get(f"condition-{s['id']}") or row["condition"], quantity, paid,
                          scans._paid_currency(s, paid)))
        if not lines:
            return fail("No cards have a match yet.")
        to_binder = form.get("to_binder") if "to_binder" in form else (batch.get("binder") or "")
        binder_id = None
        if to_binder:  # Put in a binder: checked before anything is added
            try:
                binder_id, _ = _binder_choice(user, to_binder, form.get("new_binder") or batch.get("new_binder") or "")
            except ValueError as e:
                return fail(str(e))
        if came == "new":
            try:
                purchase_id = spending.create_purchase(conn, user["collection_id"], label, _price(cost) or 0,
                                                       by=user["id"], purchased_on=display.today().isoformat(), kind="packs")
            except (ValueError, HTTPException):
                return fail("Check the total.")
        if came == "new" or to_binder == "new":  # the next Add from this batch goes to the same purchase and binder
            scans.set_from(conn, batch_id, "add" if purchase_id else came, purchase_id, "", None,
                           str(binder_id) if binder_id else "", "")
        add = [{"scan": row["s"], "card_id": row["card_id"], "variant": variant, "condition": condition,
                "quantity": quantity, "paid": paid, "paid_currency": paid_currency,
                "in_binder": form.get(f"binder-{row['s']['id']}") if f"binder-{row['s']['id']}" in form else row["s"]["in_binder"]}
               for row, variant, condition, quantity, paid, paid_currency in lines]
        try:
            scans.add_lines(conn, user["collection_id"], user["id"], add, origin, purchase_id,
                            lambda scan: binder_id, _store_price)
        except ValueError as e:
            conn.rollback()  # none of this Add is kept
            return fail(str(e))
        if not scans.needs_match(conn, batch_id):
            scans.drop_deleted(conn, batch_id)  # nothing left waiting, so deleted scans' photos go
        return RedirectResponse(f"/scans/{batch_id}?added=1", status_code=303)
    return await _in_thread(work)


def _trade_totals(batch: dict) -> dict:
    """Each side of a trade: its cards, their total (the prices the tiles show, times quantity), how many have no
    price, and whether some prices are still on their way; and how much more the other side is worth."""
    sides = {side: {"cards": 0, "total": 0.0, "no_price": 0, "pricing": False} for side in scans.SIDES}
    added = [scans._with_details(conn, dict(r)) for r in conn.execute(  # a finished trade keeps its totals
        "SELECT * FROM scans WHERE batch_id = ? AND status = 'added' AND card_id IS NOT NULL", (batch["id"],))]
    for s, tile in [(s, _tile(s, batch)) for s in scans.to_review(conn, batch["id"])] + [(s, _added_tile(s, batch)) for s in added]:
        side = sides[scans.side_of(s)]
        side["cards"] += 1
        if tile is None or not tile["known"]:
            side["pricing"] = True
        elif tile["price"] is None:
            side["no_price"] += 1
        else:
            side["total"] += tile["price"] * tile["quantity"]
    return {**sides, "difference": round(sides["theirs"]["total"] - sides["mine"]["total"], 2)}


@router.post("/scans/{batch_id}/finish")
async def scan_finish_trade(request: Request, batch_id: int, user=Depends(current_user)):
    """Finish trade: your cards leave the stash, theirs join it in the binders picked (None by default).
    Photos still being read or with no match stay in the batch."""
    batch = _scan_batch_or_404(user, batch_id)
    if not scans.is_trade(batch):
        raise HTTPException(404)
    form = await request.form()

    def work():
        with trade_link.lock:  # a guest's change waits until Finish is done, so the rev checked can't move
            return finish()

    def finish():
        def fail(text: str):
            return RedirectResponse(f"/scans/{batch_id}/agree?error={quote(text)}", status_code=303)

        rev = scans.batch_rev(conn, batch_id)
        guest = trade_link.open_for(conn, batch_id)
        # With the live link the other person agrees on their own phone; otherwise both tick it here.
        theirs_agreed = trade_link.agreed(conn, batch_id, "theirs", rev) if trade_link.joined(guest) \
            else bool(form.get("agree_theirs"))
        if not (form.get("agree_mine") and theirs_agreed):
            return fail("Both people agree before the trade is finished.")
        if str(form.get("rev") or "") != str(rev):
            return fail("A card changed since you both agreed. Check the trade and agree again.")
        theirs, picked = [], {}
        for row in _review_rows(user, batch):  # every row checked before anything changes
            s = row["s"]
            if scans.side_of(s) != "theirs":
                continue
            if "error" in row:
                return fail(row["error"])
            choice = str(form.get(f"binder-{s['id']}") or form.get("binder_all") or "")
            if choice and choice != "none":
                found = binders.get(conn, user["collection_id"], int(choice)) if choice.isdigit() else None
                if found is None:
                    return fail("Pick a binder.")
                picked[s["id"]] = found["id"]
            theirs.append({"scan": s, "card_id": row["card_id"], "variant": row["variant"], "condition": row["condition"],
                           "quantity": row["quantity"], "paid": row["paid"], "paid_currency": scans._paid_currency(s, row["paid"]),
                           "in_binder": True})
        if not theirs and not scans.trade_scans(conn, batch, "mine"):
            return fail("No cards have a match yet.")
        # A card received at a trade price keeps it as a stand-in until a source has a price (designer, 4 Dec)
        stand_in = [(line["card_id"], line["variant"], tile["price"]) for line in theirs
                    if (tile := _tile(line["scan"], batch)) and tile.get("trade_price")]
        try:
            scans.finish_trade(conn, user["collection_id"], user["id"], batch, theirs,
                               lambda scan: picked.get(scan["id"]), _store_price, price_note=trade_price_note(batch))
        except ValueError as e:
            conn.rollback()
            return fail(str(e))
        for card_id, variant, usd in stand_in:
            with db.transaction(conn):
                extras.set_trade_price(conn, card_id, variant, usd, user["id"])
            extras.apply_price(conn, card_id)
        trade_link.end(conn, batch_id, "finished")
        log.info("trade %s finished", batch_id)
        return RedirectResponse(f"/scans/{batch_id}?side=theirs&finished=1", status_code=303)
    return await _in_thread(work)


_asked_prices: set[tuple[int, str]] = set()


def _price_matches_later(batch: dict) -> None:
    """Round 27: once a batch's photos have their matches, its matched cards are kept and priced in the background
    (TCGCSV and CardTrader for their sets, as after an Add), so scan review shows their prices before you add them.
    The page never waits; the job runs behind your own actions."""
    matches = [m for m in scans.unpriced_matches(conn, batch) if (m["scan_id"], m["our"]) not in _asked_prices]
    if not matches:
        return
    _asked_prices.update((m["scan_id"], m["our"]) for m in matches)  # once per match while the app runs
    sets = {(m["lang"], m["set_id"]) for m in matches if m.get("set_id")}
    name = batch.get("name") or f"batch {batch['id']}"

    def run(job_conn, job):
        set_ids = set()
        for lang, tcgdex_set in sorted(sets):
            our_set = catalog.local_id(lang, tcgdex_set)
            if lang in LANGUAGES and not job_conn.execute("SELECT 1 FROM sets WHERE set_id = ?", (our_set,)).fetchone():
                try:  # the set's cards stored, so they can be priced (as when you add one); #125: from the catalog
                    catalog.load_set(job_conn, web.api_for(lang), tcgdex_set)
                except Exception as e:
                    web.log.info("set %s not stored for scan prices: %s", our_set, e)
                    continue
            set_ids.add(our_set)
        scans.keep_matches(job_conn, [m for m in matches
                                      if job_conn.execute("SELECT 1 FROM cards WHERE id = ?", (m["our"],)).fetchone()])
        if set_ids:
            sync.refresh_sets(job_conn, web.api_for, set_ids)
        for m in matches:  # the batch grid's tiles show the new prices
            tile_prices.forget(m["our"])
        # #62: the page only redraws tiles whose rev changed, so the tiles, the Batch value and a trade's totals
        # take up the new prices now rather than on the next reload (Add reloads, so prices seemed to come after it).
        ids = [m["scan_id"] for m in matches]
        job_conn.execute(f"UPDATE scans SET rev = rev WHERE id IN ({','.join('?' * len(ids))})", ids)
        job_conn.commit()
    cards = len({m["our"] for m in matches})
    web.background.start(f"scan-prices:{batch['id']}",
                         f"Prices for scan batch '{name}': {cards} card{'s' if cards != 1 else ''}, "
                         f"{len(sets)} set{'s' if len(sets) != 1 else ''}", run, priority=jobs.SCHEDULED)


def scan_prices_running(batch: dict) -> bool:
    return web.background.running(f"scan-prices:{batch['id']}")


def _added_tile(scan: dict, batch: dict) -> dict | None:
    """An added photo's price for the Batch value: its match list is cleared once added, so it's priced from the
    card, printing and condition it was added as."""
    if not scan.get("card_id"):
        return None
    lang, _, tcgdex_id = scan["card_id"].partition(":") if ":" in scan["card_id"] else ("en", "", scan["card_id"])
    return _tile({**scan, "status": "ready", "guesses": [{"id": tcgdex_id, "lang": lang}]}, batch)


def _batch_value(batch: dict) -> dict:
    """#62 Batch value: every matched card in the batch, added ones too, at the price its tile shows times quantity;
    how many cards that is, and how many have no price."""
    value = {"total": 0.0, "cards": 0, "no_price": 0}
    added = [scans._with_details(conn, dict(r)) for r in conn.execute(
        "SELECT * FROM scans WHERE batch_id = ? AND status = 'added' AND card_id IS NOT NULL", (batch["id"],))]
    for tile in [_tile(s, batch) for s in scans.to_review(conn, batch["id"])] + [_added_tile(s, batch) for s in added]:
        if tile is None:
            continue
        value["cards"] += 1
        if tile["known"] and tile["price"] is None:
            value["no_price"] += 1
        elif tile["price"] is not None:
            value["total"] += tile["price"] * tile["quantity"]
    value["total"] = round(value["total"], 2)
    return value


def _card_pics(card_id: str | None, image_url: str | None):
    return templates.env.globals["card_pics"](card_id, image_url) if card_id else None


def _thumb(scan: dict, batch: dict) -> dict:
    """A small picture for a pile's stack or a list row: the match's card, else the added card, else the photo."""
    if scans.matched(scan):
        g = scan["guesses"][0]
        return {"pics": _card_pics(scans.match_card_id(scan, batch), g.get("image")), "name": g.get("name", ""),
                "number": g.get("number", "")}
    if scan.get("card"):
        return {"pics": _card_pics(scan["card"]["id"], scan["card"]["image_url"]), "name": scan["card"]["name"],
                "number": scan["card"]["number"]}
    return {"photo": _small_photo(scan)}


def _small_photo(scan: dict) -> str | None:
    """The address of a scan's small photo (#184), or None with no photo."""
    return f"/scans/photo/{scan['id']}?size=small&v={scan['photo'][:12]}" if scan.get("photo") else None


def _piles(batch: dict, side: str | None) -> dict:
    """The batch screen's piles (#62), this side's on a trade: each pile's photos, value and a few pictures for its
    stack; the duplicate sets (only once every photo is read); how far reading has got; and on a trade the matched
    cards with no price."""
    rows = scans.pile_rows(conn, batch, side)
    tiles = {s["id"]: _tile(s, batch) for key in ("review", "matched") for s in rows[key]}
    tiles.update({s["id"]: _added_tile(s, batch) for s in rows["added"]})

    def value(key: str) -> float:
        return round(sum(t["price"] * t["quantity"] for s in rows[key] if (t := tiles.get(s["id"])) and t["price"] is not None), 2)
    no_price = [s for key in ("review", "matched") for s in rows[key]
                if (t := tiles.get(s["id"])) and t["known"] and t["price"] is None]
    trade_priced = [s for key in ("review", "matched") for s in rows[key] if (t := tiles.get(s["id"])) and t.get("trade_price")]
    shown = sum(len(rows[k]) for k in ("reading", "review", "matched", "added"))
    return {"piles": {key: {"rows": rows[key], "count": len(rows[key]), "value": value(key) if key != "review" else None,
                            "thumbs": [_thumb(s, batch) for s in rows[key][:4]]} for key in ("review", "matched", "added")},
            "reading": {"count": len(rows["reading"]), "done": shown - len(rows["reading"]), "total": shown,
                        "thumbs": [_thumb(s, batch) for s in rows["reading"][:4]]},
            "removed": rows["removed"], "dup_sets": scans.duplicate_sets(conn, batch, side),
            "no_price_rows": no_price if scans.is_trade(batch) else [],
            "trade_priced_rows": trade_priced if scans.is_trade(batch) else [], "tiles": tiles}


def _batch_context(user, batch: dict, side: str = "mine") -> dict:
    side = _side(batch, side)
    trade = None
    if scans.is_trade(batch):
        totals = _trade_totals(batch)
        waiting = {"reading": sum(1 for s in scans.batch_scans(conn, batch["id"]) if s["status"] in scans.READING),
                   "review": scans.review_count(conn, batch["id"])}
        trade = {"side": side, "with": batch["trade_with"], "me": batch.get("created_by_name") or "You",
                 "totals": totals, "waiting": waiting, "problems": scans.trade_problems(conn, batch),
                 "counts": {k: sum(1 for s in scans.batch_scans(conn, batch["id"])
                                   if scans.side_of(s) == k and s["status"] in scans.PENDING) for k in scans.SIDES}}
    return {"counts": scans.counts(conn, batch["id"]), "trade": trade, "value": _batch_value(batch),
            "side": side, **_piles(batch, side),
            "purchases": [p for p in spending.purchase_choices(conn, user["collection_id"]) if p["kind"] != spending.BEFORE],
            "binders": binders.all_for(conn, user["collection_id"])}


@router.get("/scans/{batch_id}")
def scan_batch_view(request: Request, batch_id: int, user=Depends(current_user)):
    batch = _scan_batch_or_404(user, batch_id)
    items = scans.batch_scans(conn, batch_id)
    _price_matches_later(batch)
    if any(s["status"] == "waiting" for s in items) and not web.scan_worker.running():
        web.scan_worker.start()  # e.g. the app restarted, or the reader was just installed
    if any(s["status"] == "picture_waiting" for s in items) and not web.picture_worker.running():
        web.picture_worker.start()
    return templates.TemplateResponse(request, "scan_batch.html", {
        **_scan_item_context(user, None, batch), **_batch_context(user, batch, request.query_params.get("side", "mine")),
        "problem": web.scan_worker.problem or _scan_problem(), "error": request.query_params.get("error"),
        "rev": scans.batch_rev(conn, batch_id), "camera": request.query_params.get("camera"),
        "undo": _undo_offer(request, request.query_params.get("undo", "")),
        **_guest_context(request, batch),
    })


def _guest_context(request: Request, batch: dict) -> dict:
    """A trade's live link on its screen: the Invite sheet, and whether the other person is adding to their side
    right now (then the camera hides on their side)."""
    if not scans.is_trade(batch):
        return {}
    from .trade_link import invite_context
    ctx = invite_context(request, batch)
    return {**ctx, "open_invite": request.query_params.get("invite") == "1",
            "guest_adding": bool(ctx.get("guest_connected") and ctx["invite"]["can_add"])}


@router.get("/scans/{batch_id}/piles")
def scan_batch_piles(request: Request, batch_id: int, since: int = 0, side: str = "", user=Depends(current_user)):
    """The batch screen asks every few seconds: nothing (204) when no photo changed since rev, else its figures,
    piles and reading drawn again, with the new rev and the Add button's count."""
    batch = _scan_batch_or_404(user, batch_id)
    rev = scans.batch_rev(conn, batch_id)
    _price_matches_later(batch)
    # On a trade: whether the other person is adding to their side on their own phone right now (#62)
    invite = trade_link.open_for(conn, batch_id) if scans.is_trade(batch) else None
    guest = {"X-Guest": "adding" if trade_link.connected(invite) and invite["can_add"] else "off"}
    if rev <= since:
        return Response(status_code=204, headers=guest)
    items = scans.batch_scans(conn, batch_id)
    if any(s["status"] == "waiting" for s in items) and not web.scan_worker.running():
        web.scan_worker.start()
    if any(s["status"] == "picture_waiting" for s in items) and not web.picture_worker.running():
        web.picture_worker.start()
    ctx = {**_scan_item_context(user, None, batch), **_batch_context(user, batch, side), "batch": batch}
    html = templates.get_template("_batch_live.html").render({**ctx, "request": request})
    return JSONResponse({"rev": rev, "html": html, "to_add": ctx["counts"]["to_add"], "photos": ctx["counts"]["photos"],
                         "unchecked": ctx["counts"]["unchecked"], "no_price": ctx["value"]["no_price"],
                         "foot": templates.get_template("_batch_foot.html").render({**ctx, "request": request})},
                        headers=guest)


@router.get("/scans/{batch_id}/pile/{pile}")
def scan_pile_list(request: Request, batch_id: int, pile: str, side: str = "", user=Depends(current_user)):
    """Matched, Added, Removed or (on a trade) No price opened: its cards, each with printing, condition and price.
    A Matched card opens its review page; an added one its card page; a removed one has Put back; No price has a
    price box for each."""
    batch = _scan_batch_or_404(user, batch_id)
    if pile not in ("matched", "added", "removed", "no_price"):
        raise HTTPException(404)
    ctx = _batch_context(user, batch, side)
    if pile == "removed":
        rows = ctx["removed"]
    elif pile == "no_price":  # with the cards priced in this trade, so a typed price can be changed or taken away
        rows = ctx["no_price_rows"] + ctx["trade_priced_rows"]
    else:
        rows = ctx["piles"][pile]["rows"]
    total = sum(t["price"] * t["quantity"] for s in rows if (t := ctx["tiles"].get(s["id"])) and t["price"] is not None)
    return templates.TemplateResponse(request, "scan_pile.html", {
        **_scan_item_context(user, None, batch), **ctx, "pile": pile, "title": scans.PILE_TITLES[pile], "rows": rows,
        "total": round(total, 2), "thumb": lambda s: _thumb(s, batch), "small_photo": _small_photo,
        "error": request.query_params.get("error")})


def trade_price_from(text: str) -> float:
    """A price typed on a trade's No price list, in the app's currency, as US dollars per copy."""
    value = _price(text)
    if value is None:
        raise ValueError("Type a price.")
    return fx.to_usd(value, fx.setting())


def trade_price_note(batch: dict):
    """The price each card was traded at, for its history line at Finish: " at $4.20" (" (trade price)" when it was
    typed in the trade), or nothing for a card with no price."""
    def note(scan: dict) -> str:
        tile = _tile(scan, batch)
        if not tile or tile["price"] is None:
            return ""
        return f" at {display.money(tile['price'])}" + (" (trade price)" if tile.get("trade_price") else "")
    return note


@router.post("/scans/item/{scan_id}/price")
def scan_typed_price(scan_id: int, price: str = Form(""), remove: str = Form(""), user=Depends(current_user)):
    """Add price on a trade's No price list: a price for this card in this trade only (#62). It counts in the trade
    total while no source has a price, then the source's price takes over; it isn't the price paid. remove takes
    it away."""
    scan = _changeable_or_409(user, scan_id)
    batch = _scan_batch_or_404(user, scan["batch_id"])
    back = f"/scans/{batch['id']}/pile/no_price?side={scans.side_of(scan)}"
    if not scans.matched(scan):
        raise HTTPException(400, "Pick the card first.")
    try:
        with trade_link.lock:
            scans.set_trade_price(conn, scan, None if remove else trade_price_from(price))
    except (ValueError, HTTPException) as e:
        return RedirectResponse(f"{back}&error={quote(e.detail if isinstance(e, HTTPException) else str(e))}", status_code=303)
    return RedirectResponse(back, status_code=303)


def duplicates_context(batch: dict, side: str | None, n: int) -> dict | None:
    """Compare's page (#62) for one side: the set at n with its match, photos, dropped photos and Keep N. None when
    no sets are left. Shared by your phone and the other person's."""
    sets = scans.duplicate_sets(conn, batch, side)
    if not sets:
        return None
    n = max(0, min(n, len(sets) - 1))
    members = sets[n]
    first = next(s for s in members if s["status"] in scans.OPEN)
    removed = [s for s in scans.pile_rows(conn, batch, side)["removed"]
               if scans.match_card_id(s, batch) == scans.match_card_id(first, batch)]
    return {"members": members, "removed": removed, "n": n, "sets": len(sets), "first": first,
            "tile": _tile(first, batch), "side": side, "thumb": _thumb(first, batch),
            "numbers": {s["id"]: i + 1 for i, s in enumerate(scans.batch_scans(conn, batch["id"]))},
            "keep": sum((s["quantity"] or 1) for s in members if s["status"] == "added")
                    + sum(1 for s in members if s["status"] in scans.OPEN)}


def _guest_on(batch: dict, side: str | None) -> bool:
    """The other person's side while they're on the trade: theirs to settle (4 Dec)."""
    return side == "theirs" and scans.is_trade(batch) and trade_link.connected(trade_link.open_for(conn, batch["id"]))


def _dups_or_409(user, batch_id: int, side: str) -> dict:
    batch = _scan_batch_or_404(user, batch_id)
    if _guest_on(batch, _side(batch, side)):
        raise HTTPException(409, f"{batch['trade_with']} is on the trade now, so their cards are theirs to change.")
    return batch


@router.get("/scans/{batch_id}/duplicates")
def scan_duplicates(request: Request, batch_id: int, side: str = "", n: int = 0, user=Depends(current_user)):
    """Compare (#62): one duplicate set at a time, the match and every photo of it. The batch when none are left.
    The other person's side is look only while they're on the trade."""
    batch = _scan_batch_or_404(user, batch_id)
    side = _side(batch, side)
    ctx = duplicates_context(batch, side, n)
    if ctx is None:
        return RedirectResponse(_batch_url(batch) + (f"?side={side}" if scans.is_trade(batch) else ""),
                                status_code=303)
    locked = _guest_on(batch, side)
    dp = {"base": f"/scans/{batch_id}/duplicates", "photo": "/scans/photo/", "change": not locked,
          "note": f"{batch['trade_with']} is on the trade now, so their cards are theirs to change. You can look."
                  if locked else None,
          "keep": f"/scans/{batch_id}/duplicates/keep", "doubt": f"/scans/{batch_id}/duplicates/doubt",
          "drop": lambda i: f"/scans/item/{i}/skip", "put_back": lambda i: f"/scans/item/{i}/put-back"}
    return templates.TemplateResponse(request, "scan_duplicates.html", {
        **_scan_item_context(user, None, batch), **ctx, "dp": dp})


@router.post("/scans/{batch_id}/duplicates/keep")
def scan_duplicates_keep(batch_id: int, ids: str = Form(...), keep: int = Form(...), side: str = Form(""), n: int = Form(0),
                         user=Depends(current_user)):
    """Keep N: the set becomes that many copies, counting any already added; the other photos move to Removed."""
    batch = _dups_or_409(user, batch_id, side)
    wanted = {int(i) for i in ids.split(",") if i.isdigit()}
    members = [s for s in scans.batch_scans(conn, batch_id) if s["id"] in wanted
               and (not scans.is_trade(batch) or scans.side_of(s) == _side(batch, side))]
    if not members or keep < 1:
        raise HTTPException(400, "Keep at least one.")
    scans.keep_copies(conn, members, keep)
    return RedirectResponse(f"/scans/{batch_id}/duplicates?n={n}" + (f"&side={side}" if side else ""), status_code=303)


@router.post("/scans/{batch_id}/duplicates/doubt")
def scan_duplicates_doubt(batch_id: int, scan: int = Form(...), side: str = Form(""), n: int = Form(0),
                          user=Depends(current_user)):
    """Not this card: the photo picked in the set goes to To review; back to the duplicates."""
    _scan_batch_or_404(user, batch_id)
    found = _changeable_or_409(user, scan)
    if found["batch_id"] != batch_id:
        raise HTTPException(404)
    scans.doubt(conn, found)
    return RedirectResponse(f"/scans/{batch_id}/duplicates?n={n}" + (f"&side={side}" if side else ""), status_code=303)


@router.get("/scans/{batch_id}/agree")
def scan_agree(request: Request, batch_id: int, user=Depends(current_user)):
    """Agree and finish (#62): both sides with their totals and who's ahead, each person's Agreed, then where the
    other person's cards go, which of yours leave and how many have no price. Without the live link both people
    agree on this phone; Finish trade unlocks once both have."""
    batch = _scan_batch_or_404(user, batch_id)
    if not scans.is_trade(batch):
        raise HTTPException(404)
    ctx = _batch_context(user, batch)
    t = ctx["trade"]
    if t["waiting"]["reading"] or t["waiting"]["review"]:
        return RedirectResponse(_batch_url(batch), status_code=303)
    guest = trade_link.open_for(conn, batch_id)  # with the live link, the other person agrees on their phone
    theirs = [dict(s, tile=_tile(s, batch)) for s in scans.trade_scans(conn, batch, "theirs")]
    mine = [dict(s, tile=_tile(s, batch), leaving=scans.leaving_line(conn, s, batch)) for s in scans.trade_scans(conn, batch, "mine")]
    return templates.TemplateResponse(request, "scan_agree.html", {
        **_scan_item_context(user, None, batch), **ctx, "theirs": theirs, "mine": mine,
        "leaving": sum(min(s["quantity"] or 1, s["leaving"]["quantity"]) for s in mine if s["leaving"]),
        "rev": scans.batch_rev(conn, batch_id), "error": request.query_params.get("error"),
        "guest_joined": trade_link.joined(guest),
        "theirs_agreed": trade_link.agreed(conn, batch_id, "theirs", scans.batch_rev(conn, batch_id))})


@router.post("/scans/{batch_id}/photos")
async def scan_upload(request: Request, batch_id: int, photos: list[UploadFile] = File(...),
                      client_id: str = Form(""), side: str = Form(""), user=Depends(current_user)):
    batch = _scan_batch_or_404(user, batch_id)
    if len(photos) > scans.MAX_PHOTOS:
        message = f"Send at most {scans.MAX_PHOTOS} photos at a time."
        if request.headers.get("X-Scan-Upload"):
            return HTMLResponse(f'<p class="error">{message}</p>', status_code=413)
        raise HTTPException(413, message)
    added, error = [], None
    client_id = client_id.strip()[:64] if len(photos) == 1 else ""  # One photo at a time carries the phone's id
    if client_id and scans.sent_before(conn, batch_id, client_id):
        return HTMLResponse("", headers={"X-Scan-Repeat": "1"})  # sent before: nothing more to add
    for photo in photos:
        data = await photo.read(scans.MAX_BYTES + 1)
        try:
            # Shrinking the photo (Pillow) runs off the event loop, so other pages stay quick meanwhile.
            # As one transaction of its own.
            added.append(await _in_thread(scans.add_photo, conn, batch, user["id"], data, None, client_id or None, side))
        except scans.Repeat:  # the same photo arrived twice at once: its row is already on the page
            return HTMLResponse("", headers={"X-Scan-Repeat": "1"})
        except ValueError as e:
            error = f"{photo.filename or 'A file'}: {e}"
        except sqlite3.OperationalError as e:  # Busy for too long; the phone keeps the photo and tries again
            log.warning("photo for batch %s not saved: %s", batch_id, e)
            return HTMLResponse('<p class="error">The app is busy. The photo is kept on your phone; try again in a moment.</p>',
                                status_code=503)
    if added:
        web.scan_worker.start()
    if request.headers.get("X-Scan-Upload"):
        if error and not added:
            return HTMLResponse(f'<p class="error">{escape(error)}</p>', status_code=400)  # The file name is the phone's text
        return HTMLResponse("")  # the batch screen asks for its piles again
    target = f"/scans/{batch_id}" + (f"?error={quote(error)}" if error else "")
    return RedirectResponse(target, status_code=303)


@router.post("/scans/{batch_id}/photos/remove")
def scan_upload_remove(batch_id: int, client_id: str = Form(""), user=Depends(current_user)):
    """✕ on a camera shot that was already sent: the phone knows it by its own id. It moves to Deleted scans.
    404 while it hasn't arrived yet, so the phone asks again once it has."""
    _scan_batch_or_404(user, batch_id)
    scan_id = scans.sent_before(conn, batch_id, client_id.strip()[:64])
    if not scan_id:
        raise HTTPException(404, "Not in this batch yet.")
    scans.skip(conn, scans.get_scan(conn, user["collection_id"], scan_id))
    return Response(status_code=204)


@router.post("/scans/{batch_id}/delete")
def scan_batch_delete(batch_id: int, user=Depends(current_user)):
    _scan_batch_or_404(user, batch_id)
    scans.delete_batch(conn, user["collection_id"], batch_id)  # a trade's invite and agreements go with it
    return RedirectResponse("/scans", status_code=303)


@router.post("/scans-finished/clear")
def scans_clear_finished(user=Depends(current_user)):
    scans.clear_finished(conn, user["collection_id"])
    return RedirectResponse("/scans", status_code=303)
