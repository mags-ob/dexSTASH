"""Binders pages."""
import logging
import sqlite3
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse

from .. import catalog, collection, display, extras, inventory
from .. import binder_pages, binder_pictures, binder_pockets, binder_scan, binders, scans, shared, wants, web
from ..web import (_Route, _cards_page, _new_code, conn, current_user, templates)

router = APIRouter(route_class=_Route)


@router.get("/collection/binders")
def binders_view(request: Request, user=Depends(current_user)):
    """My Stash > Binders: each binder with its cover card, count and value, then Not in a binder."""
    data = collection.cards(conn, user["collection_id"])
    return templates.TemplateResponse(request, "collection_binders.html", {
        "user": user, "binders": binders.summaries(conn, user["collection_id"], data["rows"]),
        "reorder": request.query_params.get("reorder") == "1",
        "shared_ids": shared.shared_ids(conn, user["collection_id"]),
        "chase_counts": {b["id"]: binder_pockets.chase_count(conn, b["id"]) for b in binders.all_for(conn, user["collection_id"])},
        "looks": _looks(user),
        "extras_map": extras.all_extras(conn), "error": request.query_params.get("error"),
        "done": request.query_params.get("done"),
    })


def _card_src(card_id: str) -> list:
    return web.card_pictures.for_id(conn, card_id)


def _owner_pics(pic: dict) -> list:
    return binder_pictures.pictures_of(pic, lambda p: f"/binder-pictures/{p['file']}", _card_src)


def _looks(user) -> dict:
    """binder id -> {'cover': its cover picture's row (binder_pictures.rows_for) or None, 'colour': its colour}."""
    out = {}
    for r in conn.execute("SELECT id, cover_picture, colour FROM binders WHERE collection_id = ?", (user["collection_id"],)):
        rows = binder_pictures.rows_for(conn, user["collection_id"], [r["cover_picture"]], _owner_pics) if r["cover_picture"] else {}
        out[r["id"]] = {"cover": rows.get(r["cover_picture"]), "colour": binder_pictures.COLOURS.get(r["colour"] or "")}
    return out


def _picture_rows(user, spots: dict) -> dict:
    ids = [r["picture_id"] for r in spots.values() if r.get("picture_id") is not None]
    return binder_pictures.rows_for(conn, user["collection_id"], ids, _owner_pics)


@router.post("/collection/binders")
def binder_create(name: str = Form(""), back: str = Form(""), user=Depends(current_user)):
    try:
        binder_id = binders.create(conn, user["collection_id"], name, user["id"])
    except ValueError as e:
        return RedirectResponse(f"/collection/binders?error={quote(str(e))}", status_code=303)
    return RedirectResponse(f"/collection/binders/{binder_id}", status_code=303)


def _binder_or_404(user, binder_id: str) -> dict:
    if binder_id == "none":
        return {"id": None, "name": "Not in a binder"}
    found = binders.get(conn, user["collection_id"], int(binder_id)) if binder_id.isdigit() else None
    if found is None:
        raise HTTPException(404)
    return found


def dex_of(row: dict) -> int | None:
    return web.names.species_id(row.get("twin_name") or row["name"])


def pages_for(rows: list[dict], settings: dict, find: str, page: int, pictures, spots: dict | None = None,
              picture_rows: dict | None = None) -> dict:
    """The pages, the page to open and the pocket a search found (Pages view, owner's and shared).
    spots: the binder's stored pockets when it's in My order (binder_pockets.rows); its copies without a pocket
    come back as waiting (Not placed yet), one row a line with how many. picture_rows: binder_pictures.rows_for,
    for picture pockets."""
    waiting = []
    if spots is not None:
        lines = {r["inventory_id"]: r for r in rows}
        pockets = binder_pockets.pocket_list(spots, lines, settings["layout"], binder_pockets.chase_rows(conn, spots),
                                             picture_rows)
        placed: dict = {}
        for r in pockets:
            if r is not None and r["inventory_id"] is not None:
                placed[r["inventory_id"]] = placed.get(r["inventory_id"], 0) + 1
        for r in binder_pages.ordered(rows, "set"):
            left = int(r["quantity"] or 0) - placed.get(r["inventory_id"], 0)
            if left > 0:
                waiting.append(dict(r, waiting=left))
    else:
        pockets = binder_pages.pockets(rows, settings["sort"], dex_of)
    pics = {}
    for r in [*pockets, *waiting]:
        if r is not None and not r.get("picture") and r["card_id"] not in pics:
            pics[r["card_id"]] = pictures(r)
    hit = None
    if find.strip():
        also = web.other_names(find)
        hit = binder_pages.page_of(pockets, settings["layout"],
                                   lambda r: r["inventory_id"] is not None and collection.name_matches(find, r["name"], r.get("twin_name"), r["number"], also))
    pages = binder_pages.pages(pockets, settings["layout"])
    page = hit[0] if hit else max(1, min(page or 1, len(pages)))
    first_side = settings.get("first_side", "right")
    sides = [binder_pockets.side(n, len(pages), first_side) for n in range(1, len(pages) + 1)]
    return {"pages": pages, "page": page, "hit": hit[1] if hit else None, "find": find.strip(), "find_page": hit[0] if hit else None,
            "pics": pics, "layout": settings["layout"], "waiting": waiting, "sides": sides}


def _head(user, in_binder: dict, view: str, request: Request, find: str = "") -> dict:
    cid = user["collection_id"]
    data = collection.cards(conn, cid, binder="none" if in_binder["id"] is None else str(in_binder["id"]))
    return {"binder_view": view, "binder_set": binder_pages.settings(conn, cid, in_binder["id"]),
            "binder_count": data["count"], "binder_value": data["value"],
            "binder_layouts": binder_pages.LAYOUTS, "binder_sorted_by": binder_pages.SORTED_BY, "find": find,
            "binder_rows": data["rows"],
            "binder_has_pockets": in_binder["id"] is not None and binder_pockets.has_any(conn, in_binder["id"]),
            "binder_sections": _sections_shown(in_binder["id"], binder_pages.settings(conn, cid, in_binder["id"])),
            "binder_spans": in_binder["id"] is not None and binder_pictures.has_spans(conn, in_binder["id"]),
            "binder_colours": binder_pictures.COLOURS, **_cover_of(user, in_binder["id"]),
            "spread_view": binder_pages.spread(conn, user["id"], in_binder["id"]) if in_binder["id"] is not None else False}


def _cover_of(user, binder_id: int | None) -> dict:
    if binder_id is None:
        return {"binder_cover": None, "binder_colour": None}
    look = _looks(user).get(binder_id, {})
    return {"binder_cover": look.get("cover"), "binder_colour": look.get("colour")}


def _name_sections(sides: list[dict], binder_id: int, layout: int) -> None:
    """Each page's side gets the name of the section it's in, shown beside "Page 3 · right side"."""
    for sec in binder_pockets.sections(conn, binder_id):
        for n in range(sec["first_pocket"] // layout, (sec["first_pocket"] + sec["pockets"] - 1) // layout + 1):
            if n < len(sides):
                sides[n].setdefault("section", sec["name"])


def _sections_shown(binder_id: int | None, kept: dict) -> list[dict]:
    """The gear's sections, each with the pages it covers."""
    if binder_id is None:
        return []
    out = []
    spots = binder_pockets.rows(conn, binder_id)
    for sec in binder_pockets.sections(conn, binder_id):
        lo, hi = sec["first_pocket"], sec["first_pocket"] + sec["pockets"] - 1
        cards = sum(1 for p, r in spots.items() if lo <= p <= hi and r.get("inventory_id") is not None)
        first, last = lo // kept["layout"] + 1, hi // kept["layout"] + 1
        out.append(dict(sec, first_page=first, last_page=last, cards=cards, pages_words=_pages_words(first, last)))
    return out


@router.get("/collection/binders/{binder_id}")
def binder_view(request: Request, binder_id: str, q: str = "", rarity: str = "", set: str = "", sort: str = "price_desc",
                method: str = "", by: str = "", origin: str = "", price: str = "", language: str = "", tag: str = "",
                added: str = "", view: str = "", page: int = 0, find: str = "", arrange: int = 0, hold: str = "",
                ask: int = -1, pick: int = -1, chase: int = -1, undo: int = 0, spread: str = "", confirm: int = -1,
                open: int = -1, back: int = -1,
                user=Depends(current_user)):
    """One binder: its pages (the default), or the usual grid with Filter, sort and bulk edit.
    'none' is Not in a binder. Each login's last view is remembered.
    Arrange (#59, real binders): arrange=1 switches it on; hold ('p<pocket>' or 'l<line>') is the card picked
    up; ask is a full pocket it was put on (Swap them or Push the rest along); pick is an empty pocket being
    filled (Choose a card, with q searching the stash); chase is an empty pocket being saved for a chase (q
    searching the cards the app knows)."""
    in_binder = _binder_or_404(user, binder_id)
    if arrange and in_binder["id"] is not None:
        view = "pages"
    shown = binder_pages.view(conn, user["id"], view)
    head = _head(user, in_binder, shown, request, find)
    if in_binder["id"] is not None and head["binder_set"]["sort"] not in ("mine", "set"):
        # There is no Order setting any more: a binder still on an old one moves to My order, whichever view opens first
        binder_pockets.retire_order(conn, user["collection_id"], in_binder["id"], _today_order(user, in_binder["id"]))
        head["binder_set"] = binder_pages.settings(conn, user["collection_id"], in_binder["id"])
    if shown == "map" and in_binder["id"] is None:
        shown = "pages"
    if shown == "map":
        return _map_page(request, user, in_binder, head)
    if shown == "grid":
        head.pop("binder_rows")
        return _cards_page(request, user, f"/collection/binders/{binder_id}", in_binder, q=q, rarity=rarity, set=set, sort=sort,
                           method=method, by=by, origin=origin, price=price, language=language, tag=tag, added=added,
                           extra=head)
    rows = head.pop("binder_rows")
    kept = head["binder_set"]
    bid = in_binder["id"]
    spots = binder_pockets.rows(conn, bid) if bid is not None else {}
    mine = bid is not None and kept["sort"] == "mine"
    arranging = bool(arrange) and bid is not None
    first = arranging and not mine  # the first Arrange (or coming back to My order) asks how to start
    built = pages_for(rows, kept, find, page, lambda r: web.card_pictures.for_id(conn, r["card_id"], r.get("image_url")),
                      spots if mine else None, _picture_rows(user, spots) if mine else None)
    if bid is not None:  # the owner always gets one empty spread after the last card or section
        shown_pages = _pages_shown(bid, kept, len(built["pages"]))
        built["pages"] += [[None] * kept["layout"] for _ in range(shown_pages - len(built["pages"]))]
        built["sides"] = [binder_pockets.side(n, len(built["pages"]), kept["first_side"]) for n in range(1, len(built["pages"]) + 1)]
        if built["find_page"] is None:  # pages_for capped the page before the empty spread was added
            built["page"] = max(1, min(page or 1, len(built["pages"])))
    if mine and built.get("sides"):
        _name_sections(built["sides"], bid, kept["layout"])
    lines = {r["inventory_id"]: r for r in rows}
    holding = _holding(hold, spots, lines) if arranging and mine else None
    picking = _picking(user, bid, rows, built["waiting"], spots, kept["layout"], pick, q, built["page"], confirm) \
        if arranging and mine and (pick >= 0 or pick == -2) and not holding else None
    chasing = {"pocket": chase, "q": q.strip(), "found": [dict(c, pic=web.card_pictures.for_id(conn, c["card_id"]))
                                                          for c in _chase_cards(q)]} \
        if arranging and mine and chase >= 0 and not holding and not picking else None
    return templates.TemplateResponse(request, "binder_pages.html", {
        "user": user, "in_binder": in_binder, **head, **built,
        "arranging": arranging, "first_arrange": first, "had_pockets": bool(spots), "holding": holding,
        "asking": ask if holding and ask >= 0 else None, "asking_name": _name_at(spots, lines, ask),
        "asking_chase": binder_pockets.is_chase(spots.get(ask)),
        "picking": picking, "chasing": chasing, "picture_sizes": binder_pictures.SIZE_LABELS, "undo_text": binder_pockets.undo_text(conn, bid) if undo and bid is not None else None,
        "share": shared.info(conn, user["collection_id"], in_binder["id"]) if in_binder["id"] else None,
        "share_open": request.query_params.get("share") == "1", "new_code": _new_code(request, in_binder),
        "done": request.query_params.get("done"),
        "spread_view": binder_pages.spread(conn, user["id"], bid, spread) if bid is not None else False,
        "opened": open if arranging and mine and open >= 0 and not holding else None,
        "back_to": back if arranging and mine and open >= 0 and back >= 0 and not holding else None,
        "jump": _jumps(bid, kept["layout"]) if bid is not None else [],
        "guide_start": _guide_start(bid, kept["layout"]) if arranging and mine else None,
    })


def _guide_start(binder_id: int, layout: int) -> dict:
    """Where Pocket by pocket can start: where it stopped (if it was used), and the first empty pocket."""
    stopped = binder_pockets.guide_stopped(conn, binder_id)
    empty = binder_pockets.first_empty(conn, binder_id)
    return {"stopped": stopped, "stopped_where": binder_pockets.where_label(stopped, layout) if stopped is not None else None,
            "empty": empty, "empty_where": binder_pockets.where_label(empty, layout)}


def _pages_shown(binder_id: int, kept: dict, last_page: int) -> int:
    """Pages the owner sees: through the last card's or last section's spread, then one empty spread."""
    secs = binder_pockets.sections(conn, binder_id)
    last_section = max(((s["first_pocket"] + s["pockets"] - 1) // kept["layout"] + 1 for s in secs), default=1)
    return binder_pockets.pages_shown(max(last_page, last_section), kept["first_side"])


def _section_reach(binder_id: int, kept: dict, leave_out: int | None = None) -> int:
    """The last page a section may start on: the end of the empty spread after the last card and the other
    sections (leave_out: the section being edited, so it can't creep a spread further each time)."""
    used = binder_pockets.rows(conn, binder_id)
    last = max(used) // kept["layout"] + 1 if used else 1
    for s in binder_pockets.sections(conn, binder_id):
        if s["id"] != leave_out:
            last = max(last, (s["first_pocket"] + s["pockets"] - 1) // kept["layout"] + 1)
    return binder_pockets.pages_shown(last, kept["first_side"])


def _jumps(binder_id: int, layout: int) -> list[dict]:
    """Jump to section: each section's name and first page."""
    return [{"name": s["name"], "page": s["first_pocket"] // layout + 1} for s in binder_pockets.sections(conn, binder_id)]


@router.post("/collection/binders/{binder_id}/settings")
def binder_settings(binder_id: str, name: str = Form(""), layout: int = Form(9), first_side: str = Form("right"),
                    user=Depends(current_user)):
    """The gear: name, pockets a page and page 1's side (Not in a binder: pockets a page). The order isn't a
    setting: a binder is in set and number order until its first Arrange."""
    in_binder = _binder_or_404(user, binder_id)
    try:
        if in_binder["id"] is not None and name.strip() and name.strip() != in_binder["name"]:
            binders.rename(conn, user["collection_id"], in_binder["id"], name)
        before = binder_pages.settings(conn, user["collection_id"], in_binder["id"])
        binder_pages.save(conn, user["collection_id"], in_binder["id"], layout, before["sort"], first_side)
        if in_binder["id"] is not None and layout != before["layout"]:  # a picture's block can't survive the reflow
            binder_pictures.reset_spans(conn, in_binder["id"])
    except ValueError as e:
        return RedirectResponse(f"/collection/binders/{binder_id}?done={quote(str(e))}", status_code=303)
    return RedirectResponse(f"/collection/binders/{binder_id}", status_code=303)


@router.post("/collection/binders/{binder_id}/rename")
def binder_rename(binder_id: int, name: str = Form(""), user=Depends(current_user)):
    try:
        binders.rename(conn, user["collection_id"], binder_id, name)
    except ValueError as e:
        return RedirectResponse(f"/collection/binders/{binder_id}?done={quote(str(e))}", status_code=303)
    return RedirectResponse(f"/collection/binders/{binder_id}", status_code=303)


@router.post("/collection/binders/{binder_id}/delete")
def binder_delete(binder_id: int, user=Depends(current_user)):
    """Deleting a binder moves its cards to Not in a binder."""
    binders.delete(conn, user["collection_id"], binder_id)
    binder_pictures.clean_up(conn, user["collection_id"])  # its cover and picture pockets' files go with it
    return RedirectResponse(f"/collection/binders?done={quote('Binder deleted. Its cards are now Not in a binder.')}",
                            status_code=303)


# --- Arrange (#59): tap a card to pick it up, tap a pocket to put it down ---------------------------------------

def _within_reach(collection_id: int, binder_id: int, pocket: int) -> None:
    """Arrange only ever shows one empty spread after the last card or section: a pocket past it is refused, so
    a mistyped number can't make a binder of a thousand empty pages."""
    kept = binder_pages.settings(conn, collection_id, binder_id)
    used = binder_pockets.rows(conn, binder_id)
    if pocket >= _pages_shown(binder_id, kept, max(used) // kept["layout"] + 1 if used else 1) * kept["layout"]:
        raise ValueError("That pocket isn't in this binder.")


def _shown_name(line: dict) -> str:
    """A copy's name as the app shows it: in English when it can be (a Japanese or Chinese card's translation)."""
    return web._en_name(line["name"], line.get("card_id"), line.get("twin_name"))["en"] if line.get("card_id") else line["name"]


def _name_at(spots: dict, lines: dict, pocket: int) -> str:
    r = spots.get(pocket)
    line = lines.get(r["inventory_id"]) if r and r["inventory_id"] is not None else None
    return _shown_name(line) if line else ""


def _holding(hold: str, spots: dict, lines: dict) -> dict | None:
    """The card picked up: {'pocket' or 'line', 'name', 'field', 'value'}, or None when hold names nothing there."""
    if hold[:1] == "p" and hold[1:].isdigit() and int(hold[1:]) in spots:
        pocket = int(hold[1:])
        return {"pocket": pocket, "name": _name_at(spots, lines, pocket) or "this pocket", "field": "from_pocket",
                "value": pocket, "row": lines.get(spots[pocket]["inventory_id"])}
    if hold[:1] == "l" and hold[1:].isdigit() and int(hold[1:]) in lines:
        line = lines[int(hold[1:])]
        return {"line": line["inventory_id"], "name": _shown_name(line), "field": "from_line", "value": line["inventory_id"],
                "row": line}
    return None


def _elsewhere(user, binder_id: int, q: str, loose_too: bool = False) -> list[dict]:
    """Copies matching q that are outside this binder, each saying where they are now (from_binder, where, qty,
    and gap when taking it leaves a hole in another arranged binder). Not in a binder first. With no q: nothing,
    or with loose_too every copy Not in a binder (the picker shows those before you type)."""
    found = []
    if not q.strip() and not loose_too:
        return found
    cid = user["collection_id"]
    spots = binders.placement(conn, cid)
    every = binders.all_for(conn, cid)
    names = {b["id"]: b["name"] for b in every}
    arranged = {b["id"] for b in every if binder_pockets.has_any(conn, b["id"])}
    also = web.other_names(q)
    for r in collection.cards(conn, cid)["rows"]:
        if q.strip() and not collection.name_matches(q, r["name"], r.get("twin_name"), r["number"], also):
            continue
        for where, qty in spots.get(r["inventory_id"], {}).items():
            if where != binder_id and qty and (q.strip() or where is None):
                found.append(dict(r, from_binder="none" if where is None else str(where), qty=qty,
                                  where="Not in a binder" if where is None else names.get(where, "another binder"),
                                  gap=where in arranged,
                                  pic=web.card_pictures.for_id(conn, r["card_id"], r.get("image_url"))))
        if len(found) >= 30:
            break
    return sorted(found, key=lambda r: r["from_binder"] != "none")


def _picking(user, binder_id: int, rows: list[dict], waiting: list[dict], spots: dict, layout: int, pocket: int,
             q: str, page: int, confirm: int = -1) -> dict:
    """The card picker for an empty pocket, or (pocket -2) to find a Not placed yet card to pick up.
    Groups: Not placed yet, Already in a pocket here, Not in a binder, In other binders; before you type only the
    first and Not in a binder show. confirm: a pocket here whose card was tapped, asking what to do with it."""
    q = q.strip()
    here = f"/collection/binders/{binder_id}?arrange=1&page={page}"
    lines = {r["inventory_id"]: r for r in rows}
    also = web.other_names(q) if q else ()
    match = (lambda r: collection.name_matches(q, r["name"], r.get("twin_name"), r["number"], also)) if q else (lambda r: True)
    pic = lambda r: r.get("pic") or web.card_pictures.for_id(conn, r["card_id"], r.get("image_url"))  # noqa: E731
    groups = []
    hits = [r for r in waiting if match(r)]
    if hits:
        groups.append({"name": "Not placed yet", "tiles": [
            {"r": r, "pic": pic(r), "line2": f"×{r['waiting']}", "tone": "here",
             "href": f"{here}&hold=l{r['inventory_id']}" if pocket < 0 else ""} for r in hits]})
    if pocket >= 0:
        if q:
            placed = [(p, lines[s["inventory_id"]]) for p, s in sorted(spots.items())
                      if p != pocket and s.get("inventory_id") in lines and match(lines[s["inventory_id"]])][:30]
            if placed:
                groups.append({"name": "Already in a pocket here", "tiles": [
                    {"r": r, "pic": pic(r), "line2": f"Page {p // layout + 1}, pocket {p % layout + 1}", "tone": "here",
                     "href": f"{here}&pick={pocket}&q={quote(q)}&confirm={p}"} for p, r in placed]})
        out = _elsewhere(user, binder_id, q, loose_too=True)
        loose = [r for r in out if r["from_binder"] == "none"]
        other = [r for r in out if r["from_binder"] != "none"]
        if loose:
            groups.append({"name": "Not in a binder", "tiles": [
                {"r": r, "pic": r["pic"], "line2": f"×{r['qty']}", "tone": "free", "from_binder": "none"} for r in loose]})
        if other:
            groups.append({"name": "In other binders", "tiles": [
                {"r": r, "pic": r["pic"], "line2": f"In {r['where']}" + (", leaves a gap" if r["gap"] else ""), "tone": "other",
                 "from_binder": r["from_binder"]} for r in other]})
    for g in groups:
        g["n"] = len(g["tiles"])
    asked = spots.get(confirm) if pocket >= 0 else None
    line = lines.get(asked["inventory_id"]) if asked and asked.get("inventory_id") is not None else None
    return {"pocket": pocket, "q": q, "groups": groups,
            "confirm": {"pocket": confirm, "name": web._en_name(line["name"], line["card_id"], line.get("twin_name"))["en"]} if line else None}


def _chase_cards(q: str) -> list[dict]:
    """Cards matching q by name or number, one row a printing that exists, for Save it for a chase: cards the app
    keeps first, then the whole catalog (Find's card catalog, on this server: nothing is downloaded to search)."""
    from ..inventory import VARIANTS
    text = q.strip()
    if not text:
        return []
    like = f"%{text}%"
    flags = [("normal", "has_normal"), ("holo", "has_holo"), ("reverse", "has_reverse"), ("first_ed", "has_first_ed"),
             ("star", "has_star"), ("star2", "has_star2")]
    out, seen = [], set()
    for c in conn.execute("SELECT c.*, s.name AS set_name FROM cards c LEFT JOIN sets s ON s.set_id = c.set_id "
                          "WHERE c.name LIKE ? OR c.twin_name LIKE ? OR c.number = ? ORDER BY c.name, s.release_date DESC, "
                          "c.sort_number LIMIT 30", (like, like, text)):
        seen.add(c["id"])
        printings = [v for v, flag in flags if c[flag]] or ["normal"]
        for v in printings:
            out.append({"card_id": c["id"], "name": c["name"], "number": c["number"], "set_name": c["set_name"] or "",
                        "variant": v, "variant_label": VARIANTS[v]})
    for c in _catalog_cards(text):
        if c["card_id"] not in seen:
            out.extend(dict(c, variant=v, variant_label=VARIANTS[v]) for v in c.pop("printings"))
    return out[:60]


def _catalog_cards(text: str) -> list[dict]:
    """Matches from the whole catalog (index_cards), newest sets first; empty when it isn't built yet."""
    import json
    folded = f"%{display.fold(text)}%"
    try:
        found = conn.execute(
            "SELECT c.lang, c.id, c.set_id, c.local_id, c.name, c.detail, s.name AS set_name FROM index_cards c "
            "LEFT JOIN index_sets s ON s.lang = c.lang AND s.set_id = c.set_id WHERE c.folded LIKE ? OR c.local_id = ? "
            "ORDER BY s.release_date DESC LIMIT 40", (folded, text)).fetchall()
    except sqlite3.OperationalError:  # no catalog yet
        return []
    kinds = {"normal": "normal", "holo": "holo", "reverse": "reverse", "firstEdition": "first_ed"}
    out = []
    for c in found:
        try:
            variants = (json.loads(c["detail"]) if c["detail"] else {}).get("variants") or {}
        except ValueError:
            variants = {}
        printings = [ours for theirs, ours in kinds.items() if variants.get(theirs)] or ["normal"]
        out.append({"card_id": catalog.local_id(c["lang"], c["id"]), "name": c["name"], "number": c["local_id"],
                    "set_name": c["set_name"] or "", "printings": printings})
    return out


def _back(binder_id: int, page: int, **more) -> str:
    extra = "".join(f"&{k}={v}" for k, v in more.items() if v not in (None, ""))
    return f"/collection/binders/{binder_id}?arrange=1&page={max(page, 1)}{extra}"


def _line_name(user, binder_id: int, inventory_id: int | None) -> str:
    if inventory_id is None:
        return ""
    row = conn.execute("SELECT c.name FROM inventory i JOIN cards c ON c.id = i.card_id WHERE i.id = ? AND i.user_id = ?",
                       (inventory_id, user["collection_id"])).fetchone()
    return row[0] if row else ""


def _today_order(user, binder_id: int) -> list[int]:
    """One inventory id a copy, in the order the binder shows today."""
    kept = binder_pages.settings(conn, user["collection_id"], binder_id)
    rows = collection.cards(conn, user["collection_id"], binder=str(binder_id))["rows"]
    sort = kept["sort"] if kept["sort"] != "mine" else "set"
    return [r["inventory_id"] for r in binder_pages.pockets(rows, sort, dex_of)]


@router.post("/collection/binders/{binder_id}/arrange/start")
def binder_arrange_start(binder_id: int, start: str = Form("keep"), user=Depends(current_user)):
    """The first Arrange: Keep today's order or Start with empty pages; or, after leaving My order, bring the
    arrangement back as it was."""
    _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    if start == "resume" and binder_pockets.has_any(conn, binder_id):
        kept = binder_pages.settings(conn, cid, binder_id)
        binder_pages.save(conn, cid, binder_id, kept["layout"], "mine", kept["first_side"])
    else:
        binder_pockets.start(conn, cid, binder_id, start != "empty", _today_order(user, binder_id))
    return RedirectResponse(_back(binder_id, 1), status_code=303)


@router.post("/collection/binders/{binder_id}/pockets/move")
def binder_pocket_move(binder_id: int, to: int = Form(...), from_pocket: str = Form(""), from_line: str = Form(""),
                       from_binder: str = Form(""), how: str = Form(""), page: int = Form(1), user=Depends(current_user)):
    """Put the card held into pocket `to`. A card picked from another binder or Not in a binder (from_binder)
    comes into this binder first. A full pocket comes back asking Swap them or Push the rest along."""
    _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    pocket = int(from_pocket) if from_pocket.isdigit() else None
    line = int(from_line) if from_line.isdigit() else None
    hold = f"p{pocket}" if pocket is not None else f"l{line}"
    try:
        _within_reach(cid, binder_id, to)
        if line is not None and from_binder:
            source = None if from_binder == "none" else int(from_binder) if from_binder.isdigit() else -1
            if source == binder_id or source == -1 or not binders.move(conn, cid, line, 1, binder_id, source):
                raise ValueError("That card isn't there any more.")
        name = _line_name(user, binder_id, line if line is not None else
                          binder_pockets.rows(conn, binder_id).get(pocket, {}).get("inventory_id"))
        binder_pockets.place(conn, cid, binder_id, to, pocket=pocket, line=line, how=how, name=name)
    except binder_pockets.NeedChoice:
        return RedirectResponse(_back(binder_id, page, hold=hold, ask=to), status_code=303)
    except ValueError as e:
        return RedirectResponse(_back(binder_id, page) + f"&done={quote(str(e))}", status_code=303)
    return RedirectResponse(_back(binder_id, page, undo=1), status_code=303)


@router.post("/collection/binders/{binder_id}/pockets/remove")
def binder_pocket_remove(binder_id: int, pocket: int = Form(...), page: int = Form(1), user=Depends(current_user)):
    """Remove from pocket: the card waits under Not placed yet, still in the binder."""
    _binder_or_404(user, str(binder_id))
    name = _line_name(user, binder_id, binder_pockets.rows(conn, binder_id).get(pocket, {}).get("inventory_id"))
    binder_pockets.remove(conn, user["collection_id"], binder_id, pocket, name)
    return RedirectResponse(_back(binder_id, page, undo=1), status_code=303)


@router.post("/collection/binders/{binder_id}/pockets/fill")
def binder_pocket_fill(binder_id: int, where: str = Form("gaps"), page: int = Form(1), user=Depends(current_user)):
    """Place all: Not placed yet into the empty pockets from page 1, or after the last card."""
    _binder_or_404(user, str(binder_id))
    binder_pockets.fill(conn, user["collection_id"], binder_id, "end" if where == "end" else "gaps",
                        _today_order(user, binder_id))
    return RedirectResponse(_back(binder_id, page, undo=1), status_code=303)


@router.post("/collection/binders/{binder_id}/undo")
def binder_undo(binder_id: int, page: int = Form(1), to: str = Form(""), user=Depends(current_user)):
    """Undo the last move, remove or Place all, while nothing has changed since. to=sections goes back to the
    Sections screen, where a section move is undone."""
    _binder_or_404(user, str(binder_id))
    undone = binder_pockets.undo(conn, user["collection_id"], binder_id)
    if to == "sections":
        return _section_done(binder_id, "" if undone else "That can't be undone now: the binder changed since.")
    done = "" if undone else "&done=" + quote("That can't be undone now: the binder changed since.")
    return RedirectResponse(_back(binder_id, page) + done, status_code=303)


@router.post("/collection/binders/{binder_id}/pockets/chase")
def binder_pocket_chase(binder_id: int, pocket: int = Form(...), pick: str = Form(""), page: int = Form(1),
                        user=Depends(current_user)):
    """Save an empty pocket for a chase: pick is 'card id|printing'."""
    _binder_or_404(user, str(binder_id))
    card_id, _, variant = pick.partition("|")
    if conn.execute("SELECT 1 FROM cards WHERE id = ?", (card_id,)).fetchone() is None:
        web.from_catalog(card_id)  # a card from the whole catalog: its set is copied in, with no download
    try:
        _within_reach(user["collection_id"], binder_id, pocket)
        binder_pockets.save_chase(conn, user["collection_id"], binder_id, pocket, card_id, variant)
        wants.add(conn, user["collection_id"], card_id, by=user["id"])  # it shows on Chases too (once, however many pockets)
    except ValueError as e:
        return RedirectResponse(_back(binder_id, page) + f"&done={quote(str(e))}", status_code=303)
    return RedirectResponse(_back(binder_id, page, undo=1), status_code=303)


# --- Arrange pocket by pocket (#59 PR 4) ---------------------------------------------------------------------------

def _guide_here(binder_id: int, q: str = "", done: str = "") -> str:
    out = f"/collection/binders/{binder_id}/guide"
    extra = [f"q={quote(q)}" if q else "", f"done={quote(done)}" if done else ""]
    extra = [e for e in extra if e]
    return out + ("?" + "&".join(extra) if extra else "")


@router.get("/collection/binders/{binder_id}/guide")
def binder_guide(request: Request, binder_id: int, at: int = -1, q: str = "", page: int = 0, user=Depends(current_user)):
    """Arrange pocket by pocket: one pocket at a time, ringed on a small page, with a search for the card that
    goes there. Not placed yet first, then this binder's other pockets, Not in a binder and other binders."""
    in_binder = _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    kept = binder_pages.settings(conn, cid, binder_id)
    if kept["sort"] != "mine":  # the first Arrange asks how to start
        return RedirectResponse(f"/collection/binders/{binder_id}?arrange=1", status_code=303)
    layout = kept["layout"]
    if at < 0 and page > 0:  # "Start on this page": its first pocket
        at = (page - 1) * layout
    at = binder_pockets.set_guide_at(conn, cid, binder_id, at) if at >= 0 else binder_pockets.guide_at(conn, binder_id)
    rows = collection.cards(conn, cid, binder=str(binder_id))["rows"]
    lines = {r["inventory_id"]: r for r in rows}
    spots = binder_pockets.rows(conn, binder_id)
    chases = binder_pockets.chase_rows(conn, spots)
    picture_rows = _picture_rows(user, spots)
    built = pages_for(rows, kept, "", 1, lambda r: None, spots, picture_rows)
    first = (at // layout) * layout
    page_rows = []
    for p in range(first, first + layout):
        r = spots.get(p)
        row = None
        if r is not None:
            row = lines.get(r["inventory_id"]) if r["inventory_id"] is not None else \
                chases.get((r["card_id"], r["variant"])) if binder_pockets.is_chase(r) else \
                dict(picture_rows.get(r["picture_id"]) or {"picture": True, "name": "Picture"})
        page_rows.append({"pocket": p, "row": row, "here": p == at})
    now = page_rows[at - first]["row"]
    also = web.other_names(q) if q.strip() else ()
    match = (lambda r: collection.name_matches(q, r["name"], r.get("twin_name"), r["number"], also)) if q.strip() else (lambda r: True)
    waiting = [r for r in built["waiting"] if match(r)]
    pockets = [{"pocket": p, "line": lines[r["inventory_id"]], **binder_pockets.where_label(p, layout)}
               for p, r in sorted(spots.items()) if q.strip() and p != at and r["inventory_id"] in lines
               and match(lines[r["inventory_id"]])][:30]
    return templates.TemplateResponse(request, "binder_guide.html", {
        "user": user, "in_binder": in_binder, "at": at, "where": binder_pockets.where_label(at, layout),
        "layout": layout, "page_rows": page_rows, "now": now, "q": q.strip(), "waiting": waiting, "pockets": pockets,
        "left": sum(r["waiting"] for r in built["waiting"]),
        "side": binder_pockets.side(at // layout + 1, max(len(built["pages"]), at // layout + 1), kept["first_side"])["side"],
        "elsewhere": _elsewhere(user, binder_id, q, loose_too=True), "done": request.query_params.get("done"),
        "pics": {r["card_id"]: web.card_pictures.for_id(conn, r["card_id"], r.get("image_url"))
                 for r in [*(x["row"] for x in page_rows if x["row"]), *waiting, *(c["line"] for c in pockets)]},
    })


@router.post("/collection/binders/{binder_id}/guide")
def binder_guide_place(binder_id: int, at: int = Form(...), from_pocket: str = Form(""), from_line: str = Form(""),
                       from_binder: str = Form(""), step: str = Form(""), user=Depends(current_user)):
    """Pocket by pocket: put the card picked into pocket `at` (a card already there swaps with it, or waits
    under Not placed yet) and go on to the next pocket. step 'next' (Leave empty) or 'back' only moves."""
    _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    if step in ("next", "back"):
        binder_pockets.set_guide_at(conn, cid, binder_id, at + (1 if step == "next" else -1))
        return RedirectResponse(_guide_here(binder_id), status_code=303)
    pocket = int(from_pocket) if from_pocket.isdigit() else None
    line = int(from_line) if from_line.isdigit() else None
    try:
        if line is not None and from_binder:
            source = None if from_binder == "none" else int(from_binder) if from_binder.isdigit() else -1
            if source == binder_id or source == -1 or not binders.move(conn, cid, line, 1, binder_id, source):
                raise ValueError("That card isn't there any more.")
        name = _line_name(user, binder_id, line if line is not None else
                          binder_pockets.rows(conn, binder_id).get(pocket, {}).get("inventory_id"))
        binder_pockets.place(conn, cid, binder_id, at, pocket=pocket, line=line, how="swap", name=name)
    except ValueError as e:
        return RedirectResponse(_guide_here(binder_id, done=str(e)), status_code=303)
    binder_pockets.set_guide_at(conn, cid, binder_id, at + 1)
    return RedirectResponse(_guide_here(binder_id, done=f"Placed {name}." if name else "Placed."), status_code=303)


# --- Scan into a binder (#59) --------------------------------------------------------------------------------------

def _scan_here(binder_id: int, done: str = "") -> str:
    return f"/collection/binders/{binder_id}/scan" + (f"?done={quote(done)}" if done else "")


@router.get("/collection/binders/{binder_id}/scan")
def binder_scan_page(request: Request, binder_id: int, user=Depends(current_user)):
    """Scan into a binder: the pocket being filled on a small page, the tally, the photo being read and, once
    it's read, what happens to the card (placed, moved in, or added)."""
    in_binder = _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    st = binder_scan.state(conn, binder_id)
    kept = binder_pages.settings(conn, cid, binder_id)
    if st is None or kept["sort"] != "mine":
        return RedirectResponse(f"/collection/binders/{binder_id}?arrange=1", status_code=303)
    layout, at = kept["layout"], st["at"]
    spots = binder_pockets.rows(conn, binder_id)
    first = (at // layout) * layout
    cells = ["here" if p == at else "empty" if p not in spots else "picture" if spots[p].get("picture_id") is not None
             else "chase" if binder_pockets.is_chase(spots[p]) else "card" for p in range(first, first + layout)]
    scan = scans.get_scan(conn, cid, st["scan"]) if st.get("scan") else None
    status, found = None, None
    if scan is not None:
        if scan["status"] in scans.READING:
            status = "reading"
        elif scans.matched(scan):
            status = "matched"
            guess = scan["guesses"][0]
            card_id = scans.match_card_id(scan, scans.get_batch(conn, cid, st["batch"]))
            found = dict(binder_scan.outcome(conn, cid, binder_id, scan, card_id), name=guess.get("name") or "This card",
                         number=guess.get("number") or "", set_name=guess.get("set_name") or "")
            if found["kind"] in ("new", "other"):  # Change: the printing and condition of a new copy
                local = conn.execute("SELECT * FROM cards WHERE id = ?",
                                     (catalog.local_id(guess.get("lang", "en"), guess["id"]),)).fetchone()
                found.update(printings=[(v, inventory.VARIANTS[v]) for v in inventory.offered_variants(local, set())],
                             conditions=[(c, inventory.CONDITION_LABELS.get(c, c)) for c in inventory.CONDITIONS],
                             variant=scan.get("variant") or "", condition=scan.get("condition") or "NM")
        elif scan["status"] in scans.OPEN:
            status = "nomatch"
    where = binder_pockets.where_label(at, layout)
    built_pages = max(1, (max(spots) // layout + 1) if spots else 1)
    return templates.TemplateResponse(request, "binder_scan.html", {
        "user": user, "in_binder": in_binder, "st": st, "layout": layout, "cells": cells, "pocket_no": at % layout + 1,
        "where": where, "side": binder_pockets.side(where["page"], max(built_pages, where["page"]), kept["first_side"])["side"],
        "scan": scan, "status": status, "found": found, "done": request.query_params.get("done"),
    })


@router.post("/collection/binders/{binder_id}/scan")
def binder_scan_do(binder_id: int, action: str = Form(""), pocket: int = Form(-1), how: str = Form(""),
                   page: int = Form(1), line: int = Form(0), variant: str = Form(""), condition: str = Form(""),
                   user=Depends(current_user)):
    """start (from pocket), skip (this pocket), discard (not this card), done, or place (how: 'copy' takes the
    copy from another binder, 'new' adds a new copy)."""
    _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    st = binder_scan.state(conn, binder_id)
    try:
        if action == "start":
            binder_scan.start(conn, cid, user["id"], binder_id, max(pocket, 0))
        elif st is None:
            return RedirectResponse(_back(binder_id, page), status_code=303)
        elif action == "skip":
            binder_scan.skip(conn, cid, binder_id)
        elif action == "discard":
            binder_scan.discard(conn, cid, binder_id)
        elif action == "done":
            binder_scan.discard(conn, cid, binder_id)
            binder_scan.stop(conn, cid, binder_id)
            layout = binder_pages.settings(conn, cid, binder_id)["layout"]
            return RedirectResponse(_back(binder_id, st["at"] // layout + 1), status_code=303)
        elif action == "place":
            _scan_place(user, binder_id, st, how, line, variant, condition)
    except ValueError as e:
        return RedirectResponse(_scan_here(binder_id, str(e)), status_code=303)
    return RedirectResponse(_scan_here(binder_id), status_code=303)


def _scan_place(user, binder_id: int, st: dict, how: str, line: int = 0, variant: str = "", condition: str = "") -> None:
    """Put the card the photo was read as in the pocket: the copy found (this binder, Not in a binder, or another
    binder when how is 'copy'; line picks one of several), or a new copy added to the stash the way scan review
    adds one (variant and condition from Change, else what the scan says, else its first printing, Near Mint)."""
    from .scans import _first_printing
    cid = user["collection_id"]
    scan = scans.get_scan(conn, cid, st["scan"]) if st.get("scan") else None
    if scan is None or not scans.matched(scan):
        raise ValueError("Take a photo of the card first.")
    batch = scans.get_batch(conn, cid, st["batch"])
    guess = scan["guesses"][0]
    found = binder_scan.outcome(conn, cid, binder_id, scan, scans.match_card_id(scan, batch))
    name = guess.get("name") or "The card"
    if found["kind"] == "new" or (found["kind"] == "other" and how == "new"):
        from .scans import scan_batch_origin_of
        our_id = web._ensure_card(guess.get("lang", "en"), guess["set_id"], guess["id"])
        variant = variant if variant in inventory.VARIANTS else scan.get("variant") or _first_printing(our_id)
        condition = condition if condition in inventory.CONDITIONS else scan.get("condition") or "NM"
        scans.add_card(conn, scan, user["id"], our_id, variant, condition, 1, scan_batch_origin_of(scan))
        web._store_price(our_id)
        new_line = conn.execute("SELECT id FROM inventory WHERE user_id = ? AND card_id = ? AND variant = ? AND condition = ?",
                                (cid, our_id, variant, condition)).fetchone()[0]
        binder_scan.place(conn, cid, binder_id, new_line, None, "new", name)
    elif found["kind"] == "other" and how != "copy":
        raise ValueError("Choose that copy or a new one.")
    else:
        picked = next((c["id"] for c in found.get("choices", []) if c["id"] == line), found["line"])
        binder_scan.place(conn, cid, binder_id, picked, found["from"], found["kind"], name)


@router.post("/collection/binders/{binder_id}/scan/photo")
async def binder_scan_photo(binder_id: int, photo: UploadFile | None = File(None), user=Depends(current_user)):
    """The photo of the card for this pocket: read like any scan, in this binder's scan batch."""
    _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    st = binder_scan.state(conn, binder_id)
    batch = scans.get_batch(conn, cid, st["batch"]) if st else None
    if batch is None:
        return RedirectResponse(f"/collection/binders/{binder_id}?arrange=1", status_code=303)
    data = await photo.read(scans.MAX_BYTES + 1) if photo is not None else b""
    if not data:  # the phone sent the form without the photo: say so on the page, never a bare error
        logging.getLogger("dexstash").info("binder scan photo arrived empty (%s)", photo.content_type if photo else None)
        return RedirectResponse(_scan_here(binder_id, "The photo didn't come through. Take it again."), status_code=303)
    try:
        binder_scan.discard(conn, cid, binder_id)  # a photo still being read for this pocket is replaced
        scan_id = scans.add_photo(conn, batch, user["id"], data)
    except ValueError as e:
        return RedirectResponse(_scan_here(binder_id, str(e)), status_code=303)
    binder_scan.photo_taken(conn, binder_id, scan_id)
    web.scan_worker.start()
    return RedirectResponse(_scan_here(binder_id), status_code=303)


# --- Lay out, sections, the Map and the list's order (#59 PR 3) ----------------------------------------------------

def _copies(user, binder_id: int, order: str) -> list[int]:
    """One inventory id a copy in this binder, in a Lay out order."""
    rows = collection.cards(conn, user["collection_id"], binder=str(binder_id))["rows"]
    return [r["inventory_id"] for r in binder_pages.pockets(rows, order if order in binder_pages.LAYOUT_ORDERS else "set", dex_of)]


@router.post("/collection/binders/{binder_id}/up")
def binder_list_up(binder_id: int, user=Depends(current_user)):
    binders.move_in_list(conn, user["collection_id"], binder_id, True)
    return RedirectResponse("/collection/binders?reorder=1", status_code=303)


@router.post("/collection/binders/{binder_id}/down")
def binder_list_down(binder_id: int, user=Depends(current_user)):
    binders.move_in_list(conn, user["collection_id"], binder_id, False)
    return RedirectResponse("/collection/binders?reorder=1", status_code=303)


@router.get("/collection/binders/{binder_id}/layout")
def binder_layout_page(request: Request, binder_id: int, user=Depends(current_user)):
    """Lay out pockets: an order, which cards (the whole binder, only Not placed yet, or one section) and whether
    chase pockets stay where they are."""
    in_binder = _binder_or_404(user, str(binder_id))
    kept = binder_pages.settings(conn, user["collection_id"], binder_id)
    secs = binder_pockets.sections(conn, binder_id)
    spots = binder_pockets.rows(conn, binder_id)
    total = sum(binder_pockets.held(conn, binder_id).values())
    for sec in secs:
        lo, hi = sec["first_pocket"], sec["first_pocket"] + sec["pockets"]
        sec["cards"] = sum(1 for p, r in spots.items() if lo <= p < hi and r["inventory_id"] is not None)
        sec["pages"] = (lo // kept["layout"] + 1, (hi - 1) // kept["layout"] + 1)
    return templates.TemplateResponse(request, "binder_layout.html", {
        "user": user, "in_binder": in_binder, "orders": binder_pages.LAYOUT_ORDERS, "sections": secs, "total": total,
        "waiting": sum(binder_pockets.not_placed(conn, binder_id).values()) if kept["sort"] == "mine" else 0,
        "chases": sum(1 for r in spots.values() if binder_pockets.is_chase(r)), "mine": kept["sort"] == "mine",
    })


@router.post("/collection/binders/{binder_id}/layout")
def binder_layout(binder_id: int, order: str = Form("set"), scope: str = Form("all"), keep_chases: str = Form(""),
                  section: int = Form(0), user=Depends(current_user)):
    """Fill the pockets once in that order; after it, it's My order."""
    _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    sec = next((x for x in binder_pockets.sections(conn, binder_id) if x["id"] == section), None)
    if scope == "section" and sec is None:
        scope = "all"
    if scope == "waiting" and binder_pages.settings(conn, cid, binder_id)["sort"] != "mine":
        scope = "all"  # nothing is placed yet, so it's every card
    label = f"Laid out by {binder_pages.LAYOUT_ORDERS.get(order, 'set and number').lower()}"
    binder_pockets.lay_out(conn, cid, binder_id, _copies(user, binder_id, order), scope,
                           keep_chases == "1", sec, label)
    return RedirectResponse(_back(binder_id, (sec["first_pocket"] // binder_pages.settings(conn, cid, binder_id)["layout"] + 1)
                                  if sec and scope == "section" else 1, undo=1), status_code=303)


def _section_done(binder_id: int, error: str = "", clash: dict | None = None, undo: bool = False) -> RedirectResponse:
    """Back to the Sections screen, where an error or a clash shows."""
    q = {"undo": 1 if undo else 0, "section_error": error}
    q.update({f"clash_{k}": v for k, v in (clash or {}).items()})
    return RedirectResponse(_sections_url(binder_id, **q), status_code=303)


def _section_pages(first_page: int, last_page: int, pages: int) -> int:
    """How many pages a section covers: from its first to its last page (the form), or a count (older forms)."""
    return last_page - first_page + 1 if last_page else pages


def _clash(e, name: str, first_page: int, last_page: int, pages: int, section) -> dict:
    """What the sheet needs to ask Take them or Move them along, and send the same section again."""
    return {"id": section, "name": name, "first": first_page, "last": last_page or first_page + pages - 1,
            "bump": int(e.can_bump), "with": " and ".join(e.names), "pages": e.pages}


@router.post("/collection/binders/{binder_id}/sections")
def binder_section_add(binder_id: int, name: str = Form(""), first_page: int = Form(1), last_page: int = Form(0),
                       pages: int = Form(1), overlap: str = Form(""), user=Depends(current_user)):
    _binder_or_404(user, str(binder_id))
    try:
        kept = binder_pages.settings(conn, user["collection_id"], binder_id)
        binder_pockets.add_section(conn, user["collection_id"], binder_id, name, first_page,
                                   _section_pages(first_page, last_page, pages), kept["layout"], kept["first_side"],
                                   _section_reach(binder_id, kept), overlap)
    except binder_pockets.SectionClash as e:
        return _section_done(binder_id, clash=_clash(e, name, first_page, last_page, pages, "new"))
    except ValueError as e:
        return _section_done(binder_id, str(e))
    return _section_done(binder_id, undo=overlap == "bump")


@router.post("/collection/binders/{binder_id}/sections/{section_id}/{action}")
def binder_section_change(binder_id: int, section_id: int, action: str, name: str = Form(""), first_page: int = Form(1),
                          last_page: int = Form(0), pages: int = Form(1), overlap: str = Form(""),
                          user=Depends(current_user)):
    """Edit (name and pages), delete, or move a section up or down with its pages."""
    _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    try:
        if action == "edit":
            kept = binder_pages.settings(conn, cid, binder_id)
            binder_pockets.edit_section(conn, cid, binder_id, section_id, name, first_page,
                                        _section_pages(first_page, last_page, pages), kept["layout"], kept["first_side"],
                                        _section_reach(binder_id, kept, section_id), overlap)
        elif action == "delete":
            binder_pockets.delete_section(conn, cid, binder_id, section_id)
        elif action in ("up", "down"):
            binder_pockets.move_section(conn, cid, binder_id, section_id, action == "up")
            return _section_done(binder_id, undo=True)
        else:
            raise HTTPException(404)
    except binder_pockets.SectionClash as e:
        return _section_done(binder_id, clash=_clash(e, name, first_page, last_page, pages, section_id))
    except ValueError as e:
        return _section_done(binder_id, str(e))
    return _section_done(binder_id, undo=overlap == "bump")


def _map_data(user, in_binder: dict, head: dict, pictures: bool = False) -> dict:
    """What the Map and the Sections screen draw: every page's pockets as small blocks (a card, a chase, a
    picture or empty), the spreads, and the pages in use (the empty spread after them is drawn, not counted).
    pictures: each card's block also gets its picture's address (src), for the Sections screen."""
    bid = in_binder["id"]
    kept = head["binder_set"]
    rows = head.pop("binder_rows")
    mine = kept["sort"] == "mine"
    find_pic = (lambda r: web.card_pictures.for_id(conn, r["card_id"], r.get("image_url"))) if pictures else (lambda r: None)
    built = pages_for(rows, kept, "", 1, find_pic, binder_pockets.rows(conn, bid) if mine else None)
    spots = binder_pockets.rows(conn, bid) if mine else {}
    layout, pages = kept["layout"], built["pages"]
    used = len(pages)
    pages = pages + [[None] * layout for _ in range(_pages_shown(bid, kept, used) - used)]
    ids = {r["card_id"] for pg in pages for r in pg if r is not None and r.get("card_id")}
    types = dict(conn.execute(f"SELECT id, types FROM cards WHERE id IN ({','.join('?' * len(ids))})", list(ids)).fetchall()) if ids else {}
    cells = []
    for n, pg in enumerate(pages):
        page_cells = []
        for k, r in enumerate(pg):
            at = n * layout + k
            here = spots.get(at)
            kind = "empty" if here is None else "picture" if here.get("picture_id") is not None else \
                "chase" if binder_pockets.is_chase(here) else "card"
            if not mine:
                kind = "card" if r is not None else "empty"
            first_type = (display.card_types(types.get(r["card_id"])) or [None])[0] if kind == "card" and r else None
            pics = built["pics"].get(r["card_id"]) if kind == "card" and r else None
            page_cells.append({"kind": kind, "color": display.TYPES.get(first_type) if first_type else None,
                               "src": pics[0][0] if pics else None})
        cells.append(page_cells)
    return {"cells": cells, "spreads": _spreads(len(pages), kept["first_side"]), "layout": layout, "used": used,
            "built": built, "mine": mine}


def _map_page(request: Request, user, in_binder: dict, head: dict):
    """Map: every spread as small blocks (a card, a chase, empty), sections named, the middle marked. A spread
    opens the pages there."""
    bid = in_binder["id"]
    kept = head["binder_set"]
    m = _map_data(user, in_binder, head)
    cells, spreads, layout, used, built = m["cells"], m["spreads"], m["layout"], m["used"], m["built"]
    secs = binder_pockets.sections(conn, bid) if m["mine"] else []
    names = {}
    for sec in secs:
        names.setdefault(sec["first_pocket"] // layout + 1, []).append(sec["name"])
    covering = {}  # page -> the section it's in
    for sec in secs:
        for n in range(sec["first_pocket"] // layout + 1, (sec["first_pocket"] + sec["pockets"] - 1) // layout + 2):
            covering.setdefault(n, sec["name"])
    labels = []
    for k, spread in enumerate(spreads):
        here = [n for n in spread if n is not None]
        theme = next((covering[n] for n in here if n in covering), "")
        words = [str(n) if n is not None else ("Cover" if k == 0 else "Back") for n in spread]
        labels.append({"theme": theme, "pages": " · ".join(words)})
    filled = sum(1 for page_cells in cells for c in page_cells if c["kind"] != "empty")
    waiting = sum(r["waiting"] for r in built["waiting"]) if built["waiting"] else 0
    sheets = binder_pockets.side(used, used, kept["first_side"])["sheet"] if used else 0
    return templates.TemplateResponse(request, "binder_map.html", {
        "user": user, "in_binder": in_binder, **head, "cells": cells, "spreads": spreads, "section_names": names,
        "middle": _middle(len(_spreads(used, kept["first_side"]))), "layout": layout, "labels": labels,
        "waiting": built["waiting"], "summary": {"sheets": sheets, "pages": used, "filled": filled,
                                                 "pockets": used * layout, "waiting": waiting},
    })


# --- The Sections screen (#177): the binder as a map, pages picked by tapping --------------------------------------

SECTION_COLOURS = ("#e8a33d", "#8db5ff", "#d98ad6", "#7fd18b", "#f07b6b", "#c9b56a")


def _sections_url(binder_id: int, **q) -> str:
    """The Sections screen, with whatever is being picked or changed."""
    extra = "&".join(f"{k}={quote(str(v))}" for k, v in q.items() if v not in (None, "", 0))
    return f"/collection/binders/{binder_id}/sections" + (f"?{extra}" if extra else "")


def _tap(first: int, last: int, n: int) -> tuple[int, int]:
    """The pages picked after tapping page n: the first tap picks one page; a page before or after the pick
    grows it to there; a page inside shrinks the end back to it."""
    if not first:
        return n, n
    if n < first:
        return n, last
    return first, n


@router.get("/collection/binders/{binder_id}/sections")
def binder_sections_page(request: Request, binder_id: int, edit: int = 0, first: int = 0, last: int = 0,
                         undo: int = 0, user=Depends(current_user)):
    """Sections: the binder as spreads with each section's name over its pages. Tap a first and a last page to
    make a section; tap a section to rename it, change its pages or remove it; the arrows change the order."""
    in_binder = _binder_or_404(user, str(binder_id))
    head = _head(user, in_binder, "map", request)
    kept = head["binder_set"]
    m = _map_data(user, in_binder, head, pictures=True)
    layout, count = m["layout"], len(m["cells"])
    secs = _sections_shown(binder_id, kept)
    cards_on = [sum(1 for c in page if c["kind"] == "card") for page in m["cells"]]  # before Arrange too
    for k, sec in enumerate(secs):
        sec["colour"] = SECTION_COLOURS[k % len(SECTION_COLOURS)]
        sec["cards"] = sum(cards_on[sec["first_page"] - 1:sec["last_page"]])
    editing = next((s for s in secs if s["id"] == edit), None)
    if editing and not first:
        first, last = editing["first_page"], editing["last_page"]
    first = binder_pockets.spread_start(min(max(first, 0), count), kept["first_side"]) if first else 0
    error = request.query_params.get("section_error")
    if first > count:  # the last page shown is a right page: a section there would have no spread to open on
        first, error = 0, "A section starts on a left page, so it opens as one spread. Pick an earlier page."
    last = min(max(last, first), count) if first else 0
    in_page = {}  # page -> the section over it
    for sec in secs:
        for n in range(sec["first_page"], sec["last_page"] + 1):
            in_page.setdefault(n, sec)
    taps = {}
    for n in range(1, count + 1):
        a, b = _tap(first, last, n)
        taps[n] = _sections_url(binder_id, edit=editing["id"] if editing else 0, first=a, last=b)
    picked = {"first": first, "last": last, "pages": _pages_words(first, last),
              "cards": sum(cards_on[first - 1:last])} if first else None
    return templates.TemplateResponse(request, "binder_sections.html", {
        "user": user, "in_binder": in_binder, "cells": m["cells"], "spreads": m["spreads"], "layout": layout,
        "sections": secs, "in_page": in_page, "taps": taps, "picked": picked, "editing": editing,
        "edit_urls": {s["id"]: _sections_url(binder_id, edit=s["id"]) for s in secs},
        "section_error": error,
        "section_clash": {k[6:]: v for k, v in request.query_params.items() if k.startswith("clash_")} or None,
        "undo_text": binder_pockets.undo_text(conn, binder_id) if undo else None,
    })


def _pages_words(first: int, last: int) -> str:
    """'Page 4', 'Pages 4 and 5' or 'Pages 4 to 7'."""
    return f"Page {first}" if first == last else f"Pages {first} and {last}" if last == first + 1 else f"Pages {first} to {last}"


def _middle(spreads: int) -> int:
    """The spread marked Middle of the binder, counting only spreads with cards or sections (-1: too few to say)."""
    return (spreads - 1) // 2 if spreads > 2 else -1


def _spreads(count: int, first_side: str) -> list[list]:
    """Pages grouped as they face each other: [[None, 1], [2, 3], ...] with page 1 on the right, None for the
    inside cover or the back."""
    pages = ([None] if first_side != "left" else []) + list(range(1, count + 1))
    if len(pages) % 2:
        pages.append(None)
    return [pages[i:i + 2] for i in range(0, len(pages), 2)]


# --- Covers and picture pockets (#59 PR 5) -------------------------------------------------------------------------

PICTURE_TABS = {"cards": "Cards", "pokemon": "Pokémon art", "yours": "Your picture"}


def _picture_tab(user, tab: str) -> str:
    """The tab asked for, remembered per login; else the last one used (Cards the first time)."""
    if tab in PICTURE_TABS:
        conn.execute("INSERT INTO user_prefs (user_id, key, value) VALUES (?, 'picture_tab', ?) "
                     "ON CONFLICT (user_id, key) DO UPDATE SET value = excluded.value", (user["id"], tab))
        conn.commit()
        return tab
    row = conn.execute("SELECT value FROM user_prefs WHERE user_id = ? AND key = 'picture_tab'", (user["id"],)).fetchone()
    return row[0] if row and row[0] in PICTURE_TABS else "cards"


def _picture_cards(user, q: str) -> list[dict]:
    """Cards for a picture: your stash's matching cards first, then others the app knows; one row a card."""
    if not q.strip():
        return []
    also = web.other_names(q)
    seen, out = set(), []
    for r in collection.cards(conn, user["collection_id"])["rows"]:
        if r["card_id"] not in seen and collection.name_matches(q, r["name"], r.get("twin_name"), r["number"], also):
            seen.add(r["card_id"])
            out.append({"card_id": r["card_id"], "name": r["name"], "number": r["number"], "set_name": r["set_name"], "yours": True})
    for r in _chase_cards(q):
        if r["card_id"] not in seen:
            seen.add(r["card_id"])
            out.append(dict(r, yours=False))
    for r in out[:24]:
        r["src"] = (_card_src(r["card_id"]) or [("", "")])[0][0]
    return out[:24]


@router.get("/collection/binders/{binder_id}/pictures")
def binder_picture_sheet(request: Request, binder_id: int, pocket: int = -1, cover: int = 0, tab: str = "", q: str = "",
                         user=Depends(current_user)):
    """Choose a picture, for the binder's cover or for an empty pocket (a block of pockets, on one page): a card,
    Pokémon art, or your own picture (pasted or uploaded), with links to look for art on other sites."""
    in_binder = _binder_or_404(user, str(binder_id))
    if pocket < 0 and not cover:  # the pocket got lost on the way: back to Arrange, never a bare Not Found
        return RedirectResponse(_back(binder_id, 1, done=quote(request.query_params.get("error") or "Tap an empty pocket again.")),
                                status_code=303)
    kept = binder_pages.settings(conn, user["collection_id"], binder_id)
    shown = _picture_tab(user, tab)
    species = web.names.species_id(q) if shown == "pokemon" and q.strip() and web.names.available() else None
    art = [{"kind": k, "label": label, "src": url.format(id=species)} for k, (label, url) in binder_pictures.POKEMON_ART.items()] \
        if species else []
    return templates.TemplateResponse(request, "binder_picture.html", {
        "user": user, "in_binder": in_binder, "pocket": pocket, "cover": bool(cover), "tab": shown, "tabs": PICTURE_TABS,
        "q": q.strip(), "cards": _picture_cards(user, q) if shown == "cards" else [], "species": species, "art": art,
        "links": binder_pictures.links(q if shown != "cards" else ""), "sizes": binder_pictures.SIZE_LABELS,
        "where": binder_pockets.where_label(pocket, kept["layout"]) if pocket >= 0 else None,
        "corner": binder_pictures.corner_grid(binder_pockets.rows(conn, binder_id), pocket, kept["layout"]) if pocket >= 0 else None,
        "error": request.query_params.get("error"),
    })


def _picture_back(binder_id: int, pocket: int, cover: bool, error: str = "", tab: str = "") -> RedirectResponse:
    where = "cover=1" if cover else f"pocket={pocket}"
    return RedirectResponse(f"/collection/binders/{binder_id}/pictures?{where}&tab={tab}&error={quote(error)}", status_code=303)


@router.post("/collection/binders/{binder_id}/pictures")
async def binder_picture_save(binder_id: int, pocket: int = Form(-1), cover: str = Form(""), card_id: str = Form(""),
                              species: int = Form(0), art: str = Form(""), photo: UploadFile | None = File(None),
                              art_by: str = Form(""), found_on: str = Form(""), size: str = Form("1x1"),
                              crop: str = Form(""), user=Depends(current_user)):
    """Save the picture chosen and put it in: the binder's cover, or a block of pockets from `pocket`."""
    _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    is_cover = cover == "1"
    tab = "cards" if card_id else "pokemon" if art else "yours"
    try:
        if card_id:
            picture_id = binder_pictures.create(conn, cid, card_id=card_id, art_by=art_by, found_on=found_on)
        else:
            if art:
                name = binder_pictures.fetch_pokemon(species, art)
            else:
                data = await photo.read() if photo is not None else b""
                if not data:
                    raise ValueError("Paste or upload a picture first.")
                name = binder_pictures.save_file(data, binder_pictures.crop_box(crop))
            picture_id = binder_pictures.create(conn, cid, file=name, art_by=art_by, found_on=found_on)
        if is_cover:
            binder_pictures.set_cover(conn, cid, binder_id, picture_id)
            return RedirectResponse(f"/collection/binders/{binder_id}?done={quote('Cover saved.')}", status_code=303)
        kept = binder_pages.settings(conn, cid, binder_id)
        binder_pictures.place(conn, cid, binder_id, pocket, picture_id, size, kept["layout"])
    except ValueError as e:
        binder_pictures.clean_up(conn, cid)
        logging.getLogger("dexstash").info("binder picture not saved (pocket %s, cover %s, file %s, %s): %s", pocket, is_cover,
                                           photo.content_type if photo else None, photo.size if photo else None, e)
        return _picture_back(binder_id, pocket, is_cover, str(e), tab)
    except Exception:  # the site the art comes from didn't answer
        binder_pictures.clean_up(conn, cid)
        return _picture_back(binder_id, pocket, is_cover, "That picture couldn't be fetched. Try another, or try later.", tab)
    kept = binder_pages.settings(conn, cid, binder_id)
    return RedirectResponse(_back(binder_id, pocket // kept["layout"] + 1, undo=1), status_code=303)


@router.get("/collection/binders/{binder_id}/pictures/size")
def binder_picture_size_page(request: Request, binder_id: int, pocket: int = -1, user=Depends(current_user)):
    """Change size: the picture's page, its top-left pocket marked; tap the block's far corner."""
    in_binder = _binder_or_404(user, str(binder_id))
    found = binder_pictures.picture_at(conn, binder_id, pocket) if pocket >= 0 else None
    if found is None:  # removed meanwhile (another login, or Back): to Arrange, never a bare Not Found
        page = pocket // binder_pages.settings(conn, user["collection_id"], binder_id)["layout"] + 1 if pocket >= 0 else 1
        return RedirectResponse(_back(binder_id, page, done=quote("That picture isn't there any more.")), status_code=303)
    kept = binder_pages.settings(conn, user["collection_id"], binder_id)
    spots = binder_pockets.rows(conn, binder_id)
    top = spots[found[1]]
    return templates.TemplateResponse(request, "binder_picture_size.html", {
        "user": user, "in_binder": in_binder, "pocket": found[1], "layout": kept["layout"],
        "where": binder_pockets.where_label(found[1], kept["layout"]),
        "corner": binder_pictures.corner_grid(spots, found[1], kept["layout"]),
        "current": f"{top['cols'] or 1}x{top['rows'] or 1}",
    })


@router.post("/collection/binders/{binder_id}/pictures/size")
def binder_picture_size(binder_id: int, pocket: int = Form(...), size: str = Form("1x1"), page: int = Form(1),
                        user=Depends(current_user)):
    """Change size: the picture keeps its top-left pocket (a whole row or page starts at its edge)."""
    _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    found = binder_pictures.picture_at(conn, binder_id, pocket)
    try:
        if found is None:
            raise ValueError("That picture isn't there any more.")
        kept = binder_pages.settings(conn, cid, binder_id)
        binder_pictures.place(conn, cid, binder_id, found[1], found[0], size, kept["layout"])
    except ValueError as e:
        return RedirectResponse(_back(binder_id, page) + f"&done={quote(str(e))}", status_code=303)
    return RedirectResponse(_back(binder_id, page, undo=1), status_code=303)


@router.post("/collection/binders/{binder_id}/cover")
def binder_cover_remove(binder_id: int, user=Depends(current_user)):
    """Remove the cover: the Binders list shows the most valuable card again."""
    _binder_or_404(user, str(binder_id))
    binder_pictures.set_cover(conn, user["collection_id"], binder_id, None)
    return RedirectResponse(f"/collection/binders/{binder_id}?done={quote('Cover removed.')}", status_code=303)


@router.post("/collection/binders/{binder_id}/colour")
def binder_colour(binder_id: int, colour: str = Form(""), user=Depends(current_user)):
    _binder_or_404(user, str(binder_id))
    binder_pictures.set_colour(conn, user["collection_id"], binder_id, colour)
    return RedirectResponse(f"/collection/binders/{binder_id}", status_code=303)


@router.get("/binder-pictures/{name}")
def binder_picture_file(name: str, user=Depends(current_user)):
    """A saved picture, for anyone signed in to this collection."""
    row = conn.execute("SELECT 1 FROM binder_pictures WHERE file = ? AND collection_id = ?", (name, user["collection_id"])).fetchone()
    path = binder_pictures.path_of(name) if row else None
    if path is None:
        raise HTTPException(404)
    return web._picture_reply(path, {"Cache-Control": "private, max-age=31536000, immutable"}, binder_pictures.media_type(path))
