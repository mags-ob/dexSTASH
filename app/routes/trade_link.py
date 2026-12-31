"""The live trade link (#62), owner side and guest side.

Owner side (signed in): make an invite, turn adding on or off, the QR code, and whether the other person agreed.
Guest side (/t/<token>, no login): never reads or writes the app's session and never calls current_user. Every
guest page goes through _guest, which checks the invite, the phone's pass and the trade; every photo a guest
touches must be on the other person's side ("theirs") of that one trade. Their only cookies are the pass and
their Undo, both for /t/<token> alone.
"""
import io
import re
from html import escape
import threading
import time
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from .. import auth, card_pictures, catalog, inventory, scans, settings, trade_link
from ..web import _Route, _ensure_card, _in_thread, _picture_reply, conn, current_user, log, SECRET_KEY, templates
from . import pictures as picture_pages
from . import scans as scan_pages

router = APIRouter(route_class=_Route)

GUEST_SIDE = "theirs"
code_limit = auth.Lockout(limit=10, window=600)  # wrong codes and unknown links, per address (the invite also counts)
_CODE_KEY = "trade link"
SEARCHES_PER_MINUTE = 30
SAVED_PICTURES = "/card-pictures/"  # card pictures saved on this server: catalog pictures, safe to show the guest
_searches: dict[int, list[float]] = {}
_search_lock = threading.Lock()


# --- owner side -------------------------------------------------------------------------

def _trade_or_404(user, batch_id: int) -> dict:
    batch = scans.get_batch(conn, user["collection_id"], batch_id)
    if batch is None or not scans.is_trade(batch):
        raise HTTPException(404)
    return batch


def link_for(request: Request, invite: dict) -> str:
    """The invite's full address, as the other person's phone opens it."""
    return str(request.base_url).rstrip("/") + f"/t/{invite['token']}"


def invite_context(request: Request, batch: dict) -> dict:
    """The Invite sheet on a trade's screen: the open invite, its code while this session made it, whether the
    other person is connected, and when it ends."""
    invite = trade_link.open_for(conn, batch["id"])
    if invite is None:
        return {"invite": None}
    kept = request.session.get("trade_code") or {}
    return {"invite": invite, "invite_code": kept.get("code") if kept.get("invite") == invite["id"] else None,
            "invite_link": link_for(request, invite), "guest_connected": trade_link.connected(invite),
            "guest_joined": trade_link.joined(invite)}


@router.post("/scans/{batch_id}/invite")
def trade_invite_make(request: Request, batch_id: int, user=Depends(current_user)):
    """Invite (or New invite): a link and code for the other person; an open invite stops."""
    batch = _trade_or_404(user, batch_id)
    invite, code = trade_link.make(conn, batch)
    request.session["trade_code"] = {"invite": invite["id"], "code": code}  # shown on the sheet until it ends
    log.info("trade %s: a new invite was made", batch_id)
    return RedirectResponse(f"/scans/{batch_id}?side=theirs&invite=1", status_code=303)


@router.post("/scans/{batch_id}/invite/add")
def trade_invite_add(request: Request, batch_id: int, on: str = Form(""), user=Depends(current_user)):
    """"<name> can add to their side": checked by the server on every upload and change the guest makes."""
    _trade_or_404(user, batch_id)
    trade_link.set_can_add(conn, batch_id, bool(on))
    log.info("trade %s: the other person %s add to their side", batch_id, "can" if on else "can't")
    if request.headers.get("HX-Request"):
        return Response(status_code=204)
    return RedirectResponse(f"/scans/{batch_id}?side=theirs&invite=1", status_code=303)


@router.get("/scans/{batch_id}/invite/qr.svg")
def trade_invite_qr(request: Request, batch_id: int, user=Depends(current_user)):
    """The open invite's link as a QR code."""
    import segno
    _trade_or_404(user, batch_id)
    invite = trade_link.open_for(conn, batch_id)
    if invite is None:
        raise HTTPException(404)
    out = io.BytesIO()
    segno.make(link_for(request, invite), error="m").save(out, kind="svg", scale=6, border=2, dark="#000", light="#fff")
    return Response(out.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "private, no-store"})


@router.get("/scans/{batch_id}/agree/status")
def trade_agree_status(batch_id: int, user=Depends(current_user)):
    """The Agree page asks every few seconds whether the other person agreed on their phone."""
    _trade_or_404(user, batch_id)
    rev = scans.batch_rev(conn, batch_id)
    invite = trade_link.open_for(conn, batch_id)
    return {"rev": rev, "joined": trade_link.joined(invite), "connected": trade_link.connected(invite),
            "theirs": trade_link.agreed(conn, batch_id, "theirs", rev)}


# --- guest side: getting in -------------------------------------------------------------

def _guest_url(url: str | None, token: str | None) -> str | None:
    """A card picture the guest may load: one on the web, or a saved card picture through their own link. Never
    your photos or anything else behind the login."""
    if (url or "").startswith("https://"):
        return url
    if token and (url or "").startswith(SAVED_PICTURES):
        return f"/t/{token}/card-picture/{url[len(SAVED_PICTURES):]}"
    if token and re.fullmatch(r"/chs-img/\d+/\d+", url or ""):  # a mainland Chinese card's picture (4 Dec)
        return f"/t/{token}{url}"
    return None


def _guest_pics(pics, token: str | None) -> list[tuple[str, str]]:
    """The pictures the guest may load, in the same order."""
    return [(u, "") for u, label in ((_guest_url(url, token), label) for url, label in pics) if u and label != "Your photo"]


def _pics(card_id: str | None, image: str | None, token: str | None = None) -> list[tuple[str, str]]:
    """A card's pictures for the guest (see _guest_url)."""
    found = card_pictures.for_id(conn, card_id, image) if card_id else ([(image, "")] if image else [])
    return _guest_pics(found, token)


def _public(request: Request, template: str, ctx: dict, status: int = 200):
    ctx = {"pics": lambda card_id, image=None: _pics(card_id, image, ctx.get("token")), **ctx}
    response = templates.TemplateResponse(request, template, ctx, status_code=status)
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "private, no-store"
    return response


def _owner_name(batch: dict | None) -> str:
    name = (batch or {}).get("created_by_name") or "the person who invited you"
    return name[:1].upper() + name[1:]


def _ended(request: Request, why: str, batch: dict | None = None, status: int = 410):
    title, text = trade_link.ENDED.get(why, trade_link.ENDED["deleted"])
    owner = _owner_name(batch)
    return _public(request, "trade_guest_message.html", {"title": title, "text": text.format(owner=owner)}, status)


def _batch_of(invite: dict) -> dict | None:
    row = conn.execute("SELECT collection_id FROM scan_batches WHERE id = ?", (invite["batch_id"],)).fetchone()
    return scans.get_batch(conn, row["collection_id"], invite["batch_id"]) if row else None


def _address(request: Request) -> str:
    return request.client.host if request.client else ""


def _guest(request: Request, token: str, adding: bool = False):
    """(invite, batch, refusal): the invite and its trade for a phone with a good pass, or the page to show
    instead. adding: the action changes the guest's side, so "can add" must be on."""
    invite = trade_link.by_token(conn, token)
    if invite is None:
        if code_limit.locked_for(_CODE_KEY, _address(request)):
            return None, None, _public(request, "trade_guest_message.html", {
                "title": "Too many tries", "text": "Wait a few minutes and try again."}, 429)
        code_limit.failed(_CODE_KEY, _address(request))
        return None, None, _ended(request, "deleted", status=404)
    batch = _batch_of(invite)
    why = trade_link.ended_why(invite) or (None if batch else "deleted")
    if why:
        return None, None, _ended(request, why, batch)
    if not trade_link.check_pass(SECRET_KEY, invite, request.cookies.get(trade_link.PASS_COOKIE)):
        if invite["device"]:  # another phone has it; this one has no pass
            return None, None, _ended(request, "other_phone", batch, 403)
        return invite, batch, "code"
    if adding and not invite["can_add"]:
        raise HTTPException(403, f"{_owner_name(batch)} turned off adding to your side.")
    return invite, batch, None


def _code_page(request: Request, token: str, batch: dict, error: str | None = None, status: int = 200):
    return _public(request, "trade_guest_code.html", {"token": token, "owner": _owner_name(batch), "error": error},
                   status)


@router.post("/t/{token}/code")
def trade_guest_code(request: Request, token: str, code: str = Form("")):
    """The code from the owner's Invite sheet. The right one binds the invite to this phone; ten wrong ones in
    all stop it."""
    address = _address(request)
    if code_limit.locked_for(_CODE_KEY, address):
        return _public(request, "trade_guest_message.html", {"title": "Too many tries",
                                                             "text": "Wait a few minutes and try again."}, 429)
    invite, batch, refusal = _guest(request, token)
    if refusal is None:
        return RedirectResponse(f"/t/{token}", status_code=303)  # this phone is already in
    if refusal != "code":
        return refusal
    if not trade_link.check_code(conn, invite, code):
        code_limit.failed(_CODE_KEY, address)
        log.info("trade %s: a wrong code was entered on the invite", invite["batch_id"])
        left = trade_link.tries_left(conn, invite["id"])
        if not left:
            return _ended(request, "tries", batch)
        return _code_page(request, token, batch, f"That code doesn't work. {left} tr{'y' if left == 1 else 'ies'} left.", 401)
    code_limit.succeeded(_CODE_KEY, address)
    device = trade_link.bind(conn, invite)
    if device is None:
        return _ended(request, "other_phone", batch, 403)
    log.info("trade %s: the other person joined on their phone", invite["batch_id"])
    response = RedirectResponse(f"/t/{token}", status_code=303)
    response.set_cookie(trade_link.PASS_COOKIE, trade_link.make_pass(SECRET_KEY, invite, device),
                        max_age=trade_link.HOURS * 3600, path=f"/t/{token}", httponly=True, samesite="lax",
                        secure=settings.on("HTTPS_ONLY"))
    return response


# --- guest side: the trade --------------------------------------------------------------

def _rows(batch: dict, side: str) -> list[dict]:
    """One side's photos still in the trade, in the order taken, each with its pile and price."""
    out = []
    for s in scans.batch_scans(conn, batch["id"]):
        pile = scans.pile_of(s)
        if scans.side_of(s) != side or pile in (None, "removed"):
            continue
        out.append({"s": s, "pile": pile, "tile": scan_pages._tile(s, batch) if pile != "added" else None,
                    "g": (s["guesses"] or [None])[0] if pile != "added" else s.get("card")})
    return out


def _guest_thumb(thumb: dict, token: str) -> dict:
    """A pile's small picture for the guest: a card picture on the web, or the photo through their own link."""
    if thumb.get("pics") is not None:
        return {**thumb, "pics": _guest_pics(thumb["pics"], token)}
    if thumb.get("photo"):
        return {**thumb, "photo": thumb["photo"].replace("/scans/photo/", f"/t/{token}/photo/", 1)}
    return thumb


def _trade_context(invite: dict, batch: dict, side: str, token: str) -> dict:
    """What the guest's trade screen shows (wireframe 11): the trade screen's totals, sides and piles for the side
    picked, with links to their own pages, the footer's Agree, and whether they may add."""
    side = side if side in scans.SIDES else GUEST_SIDE
    rev = scans.batch_rev(conn, batch["id"])
    items = scans.batch_scans(conn, batch["id"])
    piles = scan_pages._piles(batch, side)
    for pile in (*piles["piles"].values(), piles["reading"]):
        pile["thumbs"] = [_guest_thumb(t, token) for t in pile["thumbs"]]
    trade = {"side": side, "with": batch["trade_with"], "me": _owner_name(batch),
             "totals": scan_pages._trade_totals(batch),
             "waiting": {"reading": sum(1 for s in items if s["status"] in scans.READING),
                         "review": scans.review_count(conn, batch["id"])},
             "counts": {k: sum(1 for s in items if scans.side_of(s) == k and s["status"] in scans.PENDING)
                        for k in scans.SIDES}}
    guest = {"token": token, "can_add": bool(invite["can_add"]),
             "agreed": trade_link.agreed(conn, batch["id"], GUEST_SIDE, rev)}
    return {**piles, "batch": batch, "trade": trade, "side": side, "rev": rev, "guest": guest, "invite": invite,
            "photos": trade["counts"][GUEST_SIDE]}


@router.get("/t/{token}")
def trade_guest(request: Request, token: str, side: str = "", error: str = ""):
    invite, batch, refusal = _guest(request, token)
    if refusal == "code":
        return _code_page(request, token, batch)
    if refusal:
        return refusal
    trade_link.seen(conn, invite)
    return _public(request, "trade_guest.html", {**_trade_context(invite, batch, side, token), "error": error[:200]})


@router.get("/t/{token}/live")
def trade_guest_live(request: Request, token: str, since: int = 0, side: str = ""):
    """The guest's screen asks every 3 seconds: nothing (204) when the trade didn't change, else its totals, piles
    and footer drawn again. X-Camera says whether they may add (the owner's switch). Asking is what makes them
    count as connected. An ended invite answers 410, and the page reloads to say why."""
    invite, batch, refusal = _guest(request, token)
    if refusal:
        return Response(status_code=410)
    trade_link.seen(conn, invite)
    headers = {"Cache-Control": "no-store", "X-Camera": "on" if invite["can_add"] else "off"}
    rev = scans.batch_rev(conn, batch["id"])
    if rev <= since:
        return Response(status_code=204, headers=headers)
    ctx = {**_trade_context(invite, batch, side, token), "request": request}
    return JSONResponse({"rev": rev, "photos": ctx["photos"],
                         "html": templates.get_template("_batch_live.html").render(ctx),
                         "foot": templates.get_template("_batch_foot.html").render(ctx)}, headers=headers)


@router.get("/t/{token}/pile/{pile}")
def trade_guest_pile(request: Request, token: str, pile: str, side: str = ""):
    """A pile opened on the guest's phone: its cards with printing, condition, price and photo. Their own photos
    to review open their review page."""
    invite, batch, refusal = _guest(request, token)
    if refusal == "code":
        return _code_page(request, token, batch)
    if refusal:
        return refusal
    side = side if side in scans.SIDES else GUEST_SIDE
    names = {"review": "To review", "matched": "Matched", "added": "Added", "no_price": "No price"}
    if pile not in names:
        raise HTTPException(404)
    rows = _rows(batch, side)
    if pile == "no_price":
        rows = [r for r in rows if r["pile"] in ("review", "matched") and r["tile"] and r["tile"]["known"]
                and (r["tile"]["price"] is None or r["tile"].get("trade_price"))]  # priced here: change or remove
    else:
        rows = [r for r in rows if r["pile"] == pile]
    return _public(request, "trade_guest_pile.html", {
        "token": token, "batch": batch, "side": side, "rows": rows, "title": names[pile], "invite": invite,
        "owner": _owner_name(batch), "guest": batch["trade_with"], "error": request.query_params.get("error", "")[:200],
        "add_price": pile == "no_price" and side == GUEST_SIDE and bool(invite["can_add"])})


@router.post("/t/{token}/item/{scan_id}/price")
def trade_guest_price(request: Request, token: str, scan_id: int, price: str = Form(""), remove: str = Form("")):
    """Add price for one of their own cards with no price: a trade price, in this trade only, until a price
    source has one (as on the owner's phone)."""
    invite, batch, refusal = _guest(request, token, adding=True)
    if refusal:
        return refusal if refusal != "code" else RedirectResponse(f"/t/{token}", status_code=303)
    scan = _trade_scan(batch, scan_id)
    back = f"/t/{token}/pile/no_price?side={GUEST_SIDE}"
    if not scans.matched(scan):
        raise HTTPException(400, "Pick the card first.")
    try:
        with trade_link.lock:
            scans.set_trade_price(conn, scan, None if remove else scan_pages.trade_price_from(price))
    except (ValueError, HTTPException) as e:
        return RedirectResponse(f"{back}&error={quote(e.detail if isinstance(e, HTTPException) else str(e))}", status_code=303)
    log.info("trade %s: the other person added a price", batch["id"])
    return RedirectResponse(back, status_code=303)


@router.post("/t/{token}/photos")
async def trade_guest_photos(request: Request, token: str, photos: list[UploadFile] = File(None),
                             client_id: str = Form("")):
    """Photos the other person takes go on their side and are read like yours, one at a time from their camera
    (each with the phone's own id, so a repeat is ignored). At most 300 a trade and 30 a minute from them; a photo
    the app can't re-save (which would keep its location) is refused."""
    invite, batch, refusal = _guest(request, token, adding=True)
    from_camera = bool(request.headers.get("X-Scan-Upload"))
    if refusal:
        if from_camera:
            return Response(status_code=410)
        return refusal if refusal != "code" else RedirectResponse(f"/t/{token}", status_code=303)
    photos = [p for p in (photos or []) if p is not None]
    if not photos:
        error = "No photo came through. Try again."
        if from_camera:
            return HTMLResponse(f'<p class="error">{error}</p>', status_code=400)
        return RedirectResponse(f"/t/{token}?error={quote(error)}", status_code=303)
    client_id = client_id.strip()[:64] if len(photos) == 1 else ""
    if client_id and scans.sent_before(conn, batch["id"], client_id):
        return HTMLResponse("", headers={"X-Scan-Repeat": "1"})
    error, status, added = None, 400, 0
    for photo in photos[:scans.MAX_PHOTOS]:
        data = await photo.read(scans.MAX_BYTES + 1)

        def save(data=data):
            with trade_link.lock:
                trade_link.check_photo_limits(conn, batch["id"])
                return scans.add_photo(conn, batch, batch["created_by"], data, None, client_id or None,
                                       side=GUEST_SIDE, by_guest=True)
        try:
            await _in_thread(save)
            added += 1
        except scans.Repeat:
            return HTMLResponse("", headers={"X-Scan-Repeat": "1"})
        except trade_link.TooMany as e:  # a limit: the phone keeps the photo and tries again later
            error, status = str(e), 429
            break
        except ValueError as e:
            error = str(e)
            break
    if added:
        from .. import web
        web.scan_worker.start()
        log.info("trade %s: the other person added %d photo%s", batch["id"], added, "" if added == 1 else "s")
    if from_camera:
        if error and not added:
            return HTMLResponse(f'<p class="error">{escape(error)}</p>', status_code=status)
        return HTMLResponse("")
    return RedirectResponse(f"/t/{token}" + (f"?error={quote(error)}" if error else ""), status_code=303)


@router.post("/t/{token}/photos/remove")
def trade_guest_photo_remove(request: Request, token: str, client_id: str = Form("")):
    """✕ on one of their camera shots that was already sent: it leaves the trade. 404 while it hasn't arrived."""
    invite, batch, refusal = _guest(request, token, adding=True)
    if refusal:
        raise HTTPException(410)
    scan_id = scans.sent_before(conn, batch["id"], client_id.strip()[:64])
    if not scan_id:
        raise HTTPException(404, "Not in this trade yet.")
    with trade_link.lock:
        scans.skip(conn, _trade_scan(batch, scan_id))
    log.info("trade %s: the other person removed a photo", batch["id"])
    return Response(status_code=204)


def _trade_scan(batch: dict, scan_id: int, side: str | None = GUEST_SIDE) -> dict:
    """A photo of this trade (on the guest's side unless side is None), or 404."""
    scan = scans.get_scan(conn, batch["collection_id"], scan_id)
    if scan is None or scan["batch_id"] != batch["id"] or (side and scans.side_of(scan) != side):
        raise HTTPException(404)
    return scan


@router.get("/t/{token}/photo/{scan_id}")
def trade_guest_photo(request: Request, token: str, scan_id: int, size: str = ""):
    """A photo taken for this trade, either side (both people see every photo, for transparency); size=small gives
    its small copy (#184)."""
    invite, batch, refusal = _guest(request, token)
    if refusal:
        raise HTTPException(404)
    scan = _trade_scan(batch, scan_id, side=None)
    path = scans.preview_path(scan) if size == "small" else scans.photo_path(scan)
    if path is None:
        raise HTTPException(404)
    return _picture_reply(path, {"Cache-Control": "private, max-age=3600"})


@router.get("/t/{token}/card-picture/{name}")
def trade_guest_card_picture(request: Request, token: str, name: str):
    """A card picture saved on this server, for the guest's piles and review page."""
    invite, batch, refusal = _guest(request, token)
    if refusal or not re.fullmatch(r"[0-9a-f]{32}\.jpg", name):
        raise HTTPException(404)
    path = card_pictures.FOLDER / name
    if not path.exists():
        raise HTTPException(404)
    return _picture_reply(path, {"Cache-Control": "private, max-age=86400"})


@router.get("/t/{token}/chs-img/{collection_id}/{number}")
async def trade_guest_chs_picture(request: Request, token: str, collection_id: str, number: str):
    """A mainland Chinese card's picture, only for a card matched to a photo in this trade."""
    invite, batch, refusal = _guest(request, token)
    url = f"/chs-img/{collection_id}/{number}"
    if refusal or not re.fullmatch(r"\d+", collection_id) or not re.fullmatch(r"\d+", number):
        raise HTTPException(404)
    ids = {g["id"] if ":" in g["id"] else catalog.local_id(g.get("lang") or scans.lang_of(s, batch), g["id"])
           for s in scans.batch_scans(conn, batch["id"]) for g in s["guesses"] if g.get("id")}
    if not ids or conn.execute(f"SELECT 1 FROM cards WHERE image_url = ? AND id IN ({','.join('?' * len(ids))})",
                               (url, *ids)).fetchone() is None:
        raise HTTPException(404)
    return await picture_pages.chs_picture(collection_id, number, user=None)


@router.post("/t/{token}/agree")
def trade_guest_agree(request: Request, token: str, rev: int = Form(0)):
    """The other person agrees to the trade as they saw it. A change since (rev) asks them to look again."""
    invite, batch, refusal = _guest(request, token)
    if refusal:
        return refusal if refusal != "code" else RedirectResponse(f"/t/{token}", status_code=303)
    with trade_link.lock:
        if rev != scans.batch_rev(conn, batch["id"]):
            return RedirectResponse(f"/t/{token}?error={quote('Something changed. Check the trade and agree again.')}",
                                    status_code=303)
        trade_link.agree(conn, batch["id"], GUEST_SIDE, rev)
    log.info("trade %s: the other person agreed", batch["id"])
    return RedirectResponse(f"/t/{token}", status_code=303)


# --- guest side: duplicates -------------------------------------------------------------

def _dups_url(token: str, side: str, n: int) -> str:
    return f"/t/{token}/duplicates?n={n}&side={side}"


@router.get("/t/{token}/duplicates")
def trade_guest_duplicates(request: Request, token: str, side: str = "", n: int = 0):
    """Compare on the other person's phone (#62, 4 Dec): they settle their own side's duplicates; yours are look
    only. The trade when none are left."""
    invite, batch, refusal = _guest(request, token)
    if refusal == "code":
        return _code_page(request, token, batch)
    if refusal:
        return refusal
    side = side if side in scans.SIDES else GUEST_SIDE
    ctx = scan_pages.duplicates_context(batch, side, n)
    if ctx is None:
        return RedirectResponse(f"/t/{token}?side={side}", status_code=303)
    ctx["thumb"] = _guest_thumb(ctx["thumb"], token)
    base = f"/t/{token}/duplicates"
    change = side == GUEST_SIDE and bool(invite["can_add"])
    dp = {"base": base, "photo": f"/t/{token}/photo/", "change": change, "note": None,
          "keep": f"{base}/keep", "doubt": f"{base}/doubt",
          "drop": lambda i: f"{base}/drop", "put_back": lambda i: f"{base}/put-back"}
    return _public(request, "trade_guest_duplicates.html", {
        **ctx, "dp": dp, "batch": batch, "token": token, "owner": _owner_name(batch),
        "who": batch["trade_with"] if side == GUEST_SIDE else _owner_name(batch),
        "slang": scans.lang_of({}, batch)})


def _guest_dup(request: Request, token: str, scan_id: int):
    """(batch, scan) for a change on the guest's Compare page: their own side only, with "can add" on."""
    invite, batch, refusal = _guest(request, token, adding=True)
    if refusal:
        return None, None, (refusal if refusal != "code" else RedirectResponse(f"/t/{token}", status_code=303))
    return batch, _trade_scan(batch, scan_id), None


@router.post("/t/{token}/duplicates/keep")
def trade_guest_dups_keep(request: Request, token: str, ids: str = Form(...), keep: int = Form(...), n: int = Form(0)):
    """Keep N on one of their own sets."""
    invite, batch, refusal = _guest(request, token, adding=True)
    if refusal:
        return refusal if refusal != "code" else RedirectResponse(f"/t/{token}", status_code=303)
    wanted = {int(i) for i in ids.split(",") if i.isdigit()}
    members = [s for s in scans.batch_scans(conn, batch["id"]) if s["id"] in wanted and scans.side_of(s) == GUEST_SIDE]
    if not members or keep < 1:
        raise HTTPException(400, "Keep at least one.")
    with trade_link.lock:
        scans.keep_copies(conn, members, keep)
    log.info("trade %s: the other person settled a duplicate", batch["id"])
    return RedirectResponse(_dups_url(token, GUEST_SIDE, n), status_code=303)


@router.post("/t/{token}/duplicates/doubt")
def trade_guest_dups_doubt(request: Request, token: str, scan: int = Form(...), n: int = Form(0)):
    """Not this card: their photo goes back to To review."""
    batch, found, refusal = _guest_dup(request, token, scan)
    if refusal:
        return refusal
    with trade_link.lock:
        scans.doubt(conn, found)
    return RedirectResponse(_dups_url(token, GUEST_SIDE, n), status_code=303)


@router.post("/t/{token}/duplicates/drop")
def trade_guest_dups_drop(request: Request, token: str, scan: int = Form(...)):
    """✕: their photo is a repeat snap and leaves the trade (the arrow puts it back)."""
    batch, found, refusal = _guest_dup(request, token, scan)
    if refusal:
        return refusal
    with trade_link.lock:
        scans.skip(conn, found)
    log.info("trade %s: the other person removed a photo", batch["id"])
    return RedirectResponse(_dups_url(token, GUEST_SIDE, 0), status_code=303)


@router.post("/t/{token}/duplicates/put-back")
def trade_guest_dups_put_back(request: Request, token: str, scan: int = Form(...)):
    """The arrow on a dropped photo: it's back in the set."""
    batch, found, refusal = _guest_dup(request, token, scan)
    if refusal:
        return refusal
    with trade_link.lock:
        scans.put_back(conn, found)
    return RedirectResponse(_dups_url(token, GUEST_SIDE, 0), status_code=303)


# --- guest side: reviewing their own photos ---------------------------------------------

def _undo_kept(request: Request) -> dict:
    return trade_link.unpack(SECRET_KEY, request.cookies.get(trade_link.UNDO_COOKIE)) or {}


def _keep(response: Response, token: str, kept: dict) -> Response:
    response.set_cookie(trade_link.UNDO_COOKIE, trade_link.pack(SECRET_KEY, kept), max_age=trade_link.HOURS * 3600,
                        path=f"/t/{token}", httponly=True, samesite="lax", secure=settings.on("HTTPS_ONLY"))
    return response


def _pile(pile: str) -> str:
    return pile if pile in ("review", "matched") else "review"


def _item_url(token: str, scan_id: int, pile: str, step: bool = False) -> str:
    return f"/t/{token}/item/{scan_id}?open=1&pile={_pile(pile)}" + ("&via=step" if step else "")


def _next(token: str, scan: dict, batch: dict, pile: str, kept: dict, undo: int | None = None) -> Response:
    """After an answer: the next photo of theirs in the pile, or the trade."""
    following = scans.step(conn, scan, batch, _pile(pile))
    to = _item_url(token, following, pile, step=True) if following else f"/t/{token}"
    return _keep(RedirectResponse(to + (("&" if "?" in to else "?") + f"undo={undo}" if undo else ""), status_code=303),
                 token, kept)


@router.get("/t/{token}/view/{scan_id}")
def trade_guest_view(request: Request, token: str, scan_id: int, pile: str = "matched"):
    """View (#62, 4 Dec): one of the owner's cards on the guest's phone, to look at only, with Back and Next
    through that pile on the owner's side."""
    invite, batch, refusal = _guest(request, token)
    if refusal == "code":
        return _code_page(request, token, batch)
    if refusal:
        return refusal
    scan = _trade_scan(batch, scan_id, side="mine")
    pile = pile if pile in scans.PILES else "matched"
    ctx = scan_pages.trade_view_context(scan, batch, "mine", pile, lambda card_id, image: _pics(card_id, image, token),
                                        lambda i: f"/t/{token}/view/{i}?pile={pile}")
    owner = _owner_name(batch)
    return _public(request, "trade_guest_view.html", {
        **ctx, "token": token, "batch": batch, "owner": owner, "owner_label": owner, "note": None,
        "photo_src": f"/t/{token}/photo/{scan['id']}" if scan["photo"] else None,
        "close_href": f"/t/{token}?side=mine"})


@router.get("/t/{token}/item/{scan_id}")
def trade_guest_item(request: Request, token: str, scan_id: int, pile: str = "review", open: str = "", via: str = "",
                     src: str = "guess", pick: int = 0, undo: str = ""):
    """The guest's review page for one of their photos: their photo beside the match, its price, printing,
    condition and quantity, other matches and Search; Skip / Use match (or Save from Matched)."""
    invite, batch, refusal = _guest(request, token, adding=True)
    if refusal:
        return refusal if refusal != "code" else RedirectResponse(f"/t/{token}", status_code=303)
    scan = _trade_scan(batch, scan_id)
    pile = _pile(pile)
    kept = _undo_kept(request)
    if open and scan["status"] in scans.OPEN:
        with trade_link.lock:
            scans.snapshot(conn, scan)
        scan = _trade_scan(batch, scan_id)
        trail = list(kept.get("t") or []) if via == "step" else []
        trail = trail[:trail.index(scan_id)] if scan_id in trail else trail
        kept["t"] = (trail + [scan_id])[-20:]
    lang = scans.lang_of(scan, batch)
    options = scan_pages._scan_options(scan, lang)
    current = next((o for o in options if o["src"] == src and o["pick"] == pick), options[0] if options else None)
    offer = scan_pages._offer(current["lang"], current["id"]) if current else None
    applied = bool(current) and scans.matched(scan)
    variant = scan["variant"] if applied and scan["variant"] in inventory.VARIANTS else (offer["default"] if offer else None)
    offered = list(offer["offered"]) if offer else []
    if variant and variant not in offered:
        offered = [variant] + offered
    info = scan_pages._match_info(None, current["lang"], current["id"], current["name"], current["number"],
                                  current.get("set_name", ""), offer, variant) if current else None
    at, total = scans.position(conn, scan, batch, pile)
    trail = kept.get("t") or []
    back_to = trail[-2] if len(trail) > 1 and trail[-1] == scan_id else scans.step(conn, scan, batch, pile, -1)
    undo_offer = kept.get("u") if undo.isdigit() and (kept.get("u") or {}).get("id") == int(undo) else None
    response = _public(request, "trade_guest_review.html", {
        "token": token, "batch": batch, "s": scan, "pile": pile, "pile_title": scans.PILE_TITLES[pile], "at": at,
        "total": total, "options": options, "current": current, "info": info, "offered": offered, "variant": variant,
        "condition": (scan["condition"] or "NM") if applied else "NM", "quantity": (scan["quantity"] or 1) if applied else 1,
        "variants": inventory.VARIANTS, "conditions": inventory.CONDITIONS, "back_to": back_to, "undo": undo_offer,
        "owner": _owner_name(batch), "word_class": scans.LIKENESS_CLASS})
    return _keep(response, token, kept)


def _changing(request: Request, token: str, scan_id: int):
    """(invite, batch, scan) for a change to one of the guest's photos, or the refusal to give back."""
    invite, batch, refusal = _guest(request, token, adding=True)
    if refusal:
        return None, None, None, (refusal if refusal != "code" else RedirectResponse(f"/t/{token}", status_code=303))
    return invite, batch, _trade_scan(batch, scan_id), None


@router.post("/t/{token}/item/{scan_id}/match")
def trade_guest_match(request: Request, token: str, scan_id: int, pick: int = Form(0), pile: str = Form("review")):
    """Another of the photo's guesses takes the match's place (only Use match answers)."""
    invite, batch, scan, refusal = _changing(request, token, scan_id)
    if refusal:
        return refusal
    with trade_link.lock:
        try:
            scans.use_guess(conn, scan, pick)
        except ValueError as e:
            raise HTTPException(400, str(e))
    log.info("trade %s: the other person changed a match", batch["id"])
    return RedirectResponse(f"/t/{token}/item/{scan_id}?pile={_pile(pile)}", status_code=303)


@router.post("/t/{token}/item/{scan_id}/save")
def trade_guest_save(request: Request, token: str, scan_id: int, variant: str = Form(""), condition: str = Form("NM"),
                     quantity: int = Form(1), pile: str = Form("review"), next: str = Form("")):
    """Use match (next=1: on to their next photo, with Undo) or Save: the printing, condition and quantity."""
    invite, batch, scan, refusal = _changing(request, token, scan_id)
    if refusal:
        return refusal
    before = scan.get("undo_json")
    with trade_link.lock:
        try:
            scans.save(conn, scan, variant, condition, quantity, None, bool(scan["in_binder"]))
        except ValueError as e:
            raise HTTPException(400, str(e))
    log.info("trade %s: the other person answered a photo", batch["id"])
    kept = _undo_kept(request)
    g = scan["guesses"][0]
    kept["u"] = {"id": scan_id, "before": before, "pile": _pile(pile), "text": f"{g.get('name', '')} #{g.get('number', '')} matched"}
    if next:
        return _next(token, scan, batch, pile, kept, undo=scan_id)
    return _keep(RedirectResponse(f"/t/{token}", status_code=303), token, kept)


@router.post("/t/{token}/item/{scan_id}/undo")
def trade_guest_undo(request: Request, token: str, scan_id: int):
    """Undo after Use match: the photo goes back to how it was, and opens again."""
    invite, batch, scan, refusal = _changing(request, token, scan_id)
    if refusal:
        return refusal
    kept = _undo_kept(request)
    u = kept.pop("u", None) or {}
    if u.get("id") == scan_id and u.get("before"):
        with trade_link.lock:
            scans.restore(conn, {**scan, "undo_json": u["before"], "status": scan["status"]})
    return _keep(RedirectResponse(_item_url(token, scan_id, u.get("pile", "review"), step=True), status_code=303),
                 token, kept)


@router.post("/t/{token}/item/{scan_id}/pass")
def trade_guest_pass(request: Request, token: str, scan_id: int, pile: str = Form("review")):
    """Skip: the photo stays as it was and their next one opens."""
    invite, batch, scan, refusal = _changing(request, token, scan_id)
    if refusal:
        return refusal
    with trade_link.lock:
        scans.restore(conn, scan)
    return _next(token, scan, batch, pile, _undo_kept(request))


@router.post("/t/{token}/item/{scan_id}/remove")
def trade_guest_remove(request: Request, token: str, scan_id: int, pile: str = Form("review")):
    """Remove photo: it leaves the trade (the owner can still put it back)."""
    invite, batch, scan, refusal = _changing(request, token, scan_id)
    if refusal:
        return refusal
    following = scans.step(conn, scan, batch, _pile(pile))
    with trade_link.lock:
        scans.skip(conn, scan)
    log.info("trade %s: the other person removed a photo", batch["id"])
    to = _item_url(token, following, pile, step=True) if following else f"/t/{token}"
    return RedirectResponse(to, status_code=303)


@router.post("/t/{token}/item/{scan_id}/cancel")
def trade_guest_cancel(request: Request, token: str, scan_id: int, to: str = Form(""), pile: str = Form("review")):
    """✕ (to the trade) or back (to=prev: the photo before): changes since it opened are put back."""
    invite, batch, scan, refusal = _changing(request, token, scan_id)
    if refusal:
        return refusal
    with trade_link.lock:
        scans.restore(conn, scan)
    kept = _undo_kept(request)
    trail = kept.get("t") or []
    prev = None
    if to == "prev":
        prev = trail[-2] if len(trail) > 1 and trail[-1] == scan_id else scans.step(conn, scan, batch, _pile(pile), -1)
    if not prev:
        kept.pop("t", None)
    return _keep(RedirectResponse(_item_url(token, prev, pile, step=True) if prev else f"/t/{token}", status_code=303),
                 token, kept)


def _searched(invite_id: int) -> bool:
    """At most SEARCHES_PER_MINUTE Find searches and picks from one invite (they may ask TCGdex, which takes turns)."""
    now = time.monotonic()
    with _search_lock:
        for key in [k for k, ts in _searches.items() if now - ts[-1] >= 60]:  # forget invites gone quiet
            del _searches[key]
        times = [t for t in _searches.get(invite_id, []) if now - t < 60]
        if len(times) >= SEARCHES_PER_MINUTE:
            _searches[invite_id] = times
            return False
        _searches[invite_id] = times + [now]
        return True


@router.get("/t/{token}/item/{scan_id}/find")
def trade_guest_find(request: Request, token: str, scan_id: int, name: str | None = None, number: str | None = None,
                     code: str | None = None, pile: str = "review"):
    """Find this card for one of their photos: Name, Number and Set, then tap a result to use it."""
    invite, batch, scan, refusal = _changing(request, token, scan_id)
    if refusal:
        return refusal
    asked = name is not None or number is not None or code is not None
    if asked and not _searched(invite["id"]):
        raise HTTPException(429, "That's a lot of searches. Wait a minute and try again.")
    found = scan_pages._found_context(None, scan, batch, name, number, code) if asked else \
        {"q": {"name": scan["reading"].name or "", "number": scan["reading"].number or "", "code": scan["reading"].code or ""},
         "results": [], "lang": scans.lang_of(scan, batch)}
    return _public(request, "trade_guest_find.html", {"token": token, "s": scan, "pile": _pile(pile), "asked": asked,
                                                       "q": found["q"], "results": found["results"],
                                                       "lang": found["lang"]})


@router.post("/t/{token}/item/{scan_id}/found")
def trade_guest_found(request: Request, token: str, scan_id: int, card_id: str = Form(...), set_id: str = Form(...),
                      lang: str = Form("en"), pile: str = Form("review")):
    """A Find result becomes the photo's match (Skip or back still put the old one back)."""
    invite, batch, scan, refusal = _changing(request, token, scan_id)
    if refusal:
        return refusal
    if scan["status"] not in scans.OPEN:
        raise HTTPException(400, "This photo was already dealt with.")
    if not _searched(invite["id"]):  # a pick can load a whole set from TCGdex, so it counts as a search
        raise HTTPException(429, "That's a lot of searches. Wait a minute and try again.")
    our_card_id = _ensure_card(lang, set_id, card_id)
    card = conn.execute("SELECT c.*, s.name AS set_name FROM cards c JOIN sets s ON s.set_id = c.set_id WHERE c.id = ?",
                        (our_card_id,)).fetchone()
    with trade_link.lock:
        scans.use_card(conn, scan, {"id": card_id, "set_id": set_id, "lang": lang, "number": card["number"],
                                    "name": card["name"], "image": card["image_url"], "set_name": card["set_name"],
                                    "score": None, "sure": False, "by_hand": True})
    log.info("trade %s: the other person picked a card with Find", batch["id"])
    return RedirectResponse(f"/t/{token}/item/{scan_id}?pile={_pile(pile)}", status_code=303)


@router.get("/t/{token}/review")
def trade_guest_review_start(request: Request, token: str):
    """Review on the guest's screen: their first photo to review."""
    invite, batch, refusal = _guest(request, token, adding=True)
    if refusal:
        return refusal if refusal != "code" else RedirectResponse(f"/t/{token}", status_code=303)
    ids = scans.pile_ids(conn, batch, "review", GUEST_SIDE)
    return RedirectResponse(_item_url(token, ids[0], "review") if ids else f"/t/{token}", status_code=303)

