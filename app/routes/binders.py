"""Binders pages."""
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from .. import collection, extras
from .. import binder_pages, binder_pockets, binders, shared, web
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
        "extras_map": extras.all_extras(conn), "error": request.query_params.get("error"),
        "done": request.query_params.get("done"),
    })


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


def pages_for(rows: list[dict], settings: dict, find: str, page: int, pictures, spots: dict | None = None) -> dict:
    """The pages, the page to open and the pocket a search found (Pages view, owner's and shared).
    spots: the binder's stored pockets when it's in My order (binder_pockets.rows); its copies without a pocket
    come back as waiting (Not placed yet), one row a line with how many."""
    waiting = []
    if spots is not None:
        lines = {r["inventory_id"]: r for r in rows}
        pockets = binder_pockets.pocket_list(spots, lines, settings["layout"])
        placed: dict = {}
        for r in pockets:
            if r is not None:
                placed[r["inventory_id"]] = placed.get(r["inventory_id"], 0) + 1
        for r in binder_pages.ordered(rows, "set"):
            left = int(r["quantity"] or 0) - placed.get(r["inventory_id"], 0)
            if left > 0:
                waiting.append(dict(r, waiting=left))
    else:
        pockets = binder_pages.pockets(rows, settings["sort"], dex_of)
    pics = {}
    for r in [*pockets, *waiting]:
        if r is not None and r["card_id"] not in pics:
            pics[r["card_id"]] = pictures(r)
    hit = None
    if find.strip():
        also = web.other_names(find)
        hit = binder_pages.page_of(pockets, settings["layout"],
                                   lambda r: collection.name_matches(find, r["name"], r.get("twin_name"), r["number"], also))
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
            "binder_count": data["count"], "binder_value": data["value"], "binder_sorts": binder_pages.SORTS,
            "binder_layouts": binder_pages.LAYOUTS, "binder_sorted_by": binder_pages.SORTED_BY, "find": find,
            "binder_rows": data["rows"],
            "binder_has_pockets": in_binder["id"] is not None and binder_pockets.has_any(conn, in_binder["id"]),
            "binder_sections": _sections_shown(in_binder["id"], binder_pages.settings(conn, cid, in_binder["id"])),
            "sections_open": request.query_params.get("sections") == "1"}


def _sections_shown(binder_id: int | None, kept: dict) -> list[dict]:
    """The gear's sections, each with the pages it covers."""
    if binder_id is None:
        return []
    out = []
    for sec in binder_pockets.sections(conn, binder_id):
        lo, hi = sec["first_pocket"], sec["first_pocket"] + sec["pockets"] - 1
        out.append(dict(sec, first_page=lo // kept["layout"] + 1, last_page=hi // kept["layout"] + 1))
    return out


@router.get("/collection/binders/{binder_id}")
def binder_view(request: Request, binder_id: str, q: str = "", rarity: str = "", set: str = "", sort: str = "price_desc",
                method: str = "", by: str = "", origin: str = "", price: str = "", language: str = "", tag: str = "",
                added: str = "", view: str = "", page: int = 0, find: str = "", arrange: int = 0, hold: str = "",
                ask: int = -1, pick: int = -1, undo: int = 0, user=Depends(current_user)):
    """One binder: its pages (the default), or the usual grid with Filter, sort and bulk edit.
    'none' is Not in a binder. Each login's last view is remembered.
    Arrange (#59, real binders): arrange=1 switches it on; hold ('p<pocket>' or 'l<line>') is the card picked
    up; ask is a full pocket it was put on (Swap them or Push the rest along); pick is an empty pocket being
    filled (Choose a card, with q searching the stash)."""
    in_binder = _binder_or_404(user, binder_id)
    if arrange and in_binder["id"] is not None:
        view = "pages"
    shown = binder_pages.view(conn, user["id"], view)
    head = _head(user, in_binder, shown, request, find)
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
                      spots if mine else None)
    if arranging and mine:  # one more page of empty pockets to carry a card onto
        built["pages"].append([None] * kept["layout"])
        built["sides"] = [binder_pockets.side(n, len(built["pages"]), kept["first_side"]) for n in range(1, len(built["pages"]) + 1)]
    lines = {r["inventory_id"]: r for r in rows}
    holding = _holding(hold, spots, lines) if arranging and mine else None
    picking = _picking(user, bid, rows, built["waiting"], pick, q) if arranging and mine and pick >= 0 and not holding else None
    return templates.TemplateResponse(request, "binder_pages.html", {
        "user": user, "in_binder": in_binder, **head, **built,
        "arranging": arranging, "first_arrange": first, "had_pockets": bool(spots), "holding": holding,
        "asking": ask if holding and ask >= 0 else None, "asking_name": _name_at(spots, lines, ask),
        "picking": picking, "undo_text": binder_pockets.undo_text(conn, bid) if undo and bid is not None else None,
        "share": shared.info(conn, user["collection_id"], in_binder["id"]) if in_binder["id"] else None,
        "share_open": request.query_params.get("share") == "1", "new_code": _new_code(request, in_binder),
        "done": request.query_params.get("done"),
    })


@router.post("/collection/binders/{binder_id}/settings")
def binder_settings(binder_id: str, name: str = Form(""), layout: int = Form(9), sort: str = Form("set"),
                    first_side: str = Form("right"), user=Depends(current_user)):
    """The gear: name, pockets a page, order and page 1's side (Not in a binder: pockets a page and order)."""
    in_binder = _binder_or_404(user, binder_id)
    try:
        if in_binder["id"] is not None and name.strip() and name.strip() != in_binder["name"]:
            binders.rename(conn, user["collection_id"], in_binder["id"], name)
        if sort == "mine" and in_binder["id"] is not None and not binder_pockets.has_any(conn, in_binder["id"]):
            # My order with nothing arranged yet starts from Arrange, which asks how
            return RedirectResponse(f"/collection/binders/{binder_id}?arrange=1", status_code=303)
        binder_pages.save(conn, user["collection_id"], in_binder["id"], layout, sort, first_side)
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
    return RedirectResponse(f"/collection/binders?done={quote('Binder deleted. Its cards are now Not in a binder.')}",
                            status_code=303)


# --- Arrange (#59): tap a card to pick it up, tap a pocket to put it down ---------------------------------------

def _name_at(spots: dict, lines: dict, pocket: int) -> str:
    r = spots.get(pocket)
    line = lines.get(r["inventory_id"]) if r and r["inventory_id"] is not None else None
    return line["name"] if line else ""


def _holding(hold: str, spots: dict, lines: dict) -> dict | None:
    """The card picked up: {'pocket' or 'line', 'name', 'field', 'value'}, or None when hold names nothing there."""
    if hold[:1] == "p" and hold[1:].isdigit() and int(hold[1:]) in spots:
        pocket = int(hold[1:])
        return {"pocket": pocket, "name": _name_at(spots, lines, pocket) or "this pocket", "field": "from_pocket",
                "value": pocket, "row": lines.get(spots[pocket]["inventory_id"])}
    if hold[:1] == "l" and hold[1:].isdigit() and int(hold[1:]) in lines:
        line = lines[int(hold[1:])]
        return {"line": line["inventory_id"], "name": line["name"], "field": "from_line", "value": line["inventory_id"],
                "row": line}
    return None


def _picking(user, binder_id: int, rows: list[dict], waiting: list[dict], pocket: int, q: str) -> dict:
    """Choose a card for an empty pocket: Not placed yet first, then (with a search) the rest of the stash, each
    saying where it is now."""
    found = []
    if q.strip():
        cid = user["collection_id"]
        everything = collection.cards(conn, cid)["rows"]
        spots = binders.placement(conn, cid)
        names = {b["id"]: b["name"] for b in binders.all_for(conn, cid)}
        also = web.other_names(q)
        for r in everything:
            if not collection.name_matches(q, r["name"], r.get("twin_name"), r["number"], also):
                continue
            for where, qty in spots.get(r["inventory_id"], {}).items():
                if where != binder_id and qty:
                    found.append(dict(r, from_binder="none" if where is None else str(where),
                                      where="Not in a binder" if where is None else names.get(where, "another binder")))
            if len(found) >= 30:
                break
    return {"pocket": pocket, "q": q.strip(), "waiting": waiting, "found": found}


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
def binder_undo(binder_id: int, page: int = Form(1), user=Depends(current_user)):
    """Undo the last move, remove or Place all, while nothing has changed since."""
    _binder_or_404(user, str(binder_id))
    done = "" if binder_pockets.undo(conn, user["collection_id"], binder_id) else \
        "&done=" + quote("That can't be undone now: the binder changed since.")
    return RedirectResponse(_back(binder_id, page) + done, status_code=303)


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
        "chases": sum(1 for r in spots.values() if r["inventory_id"] is None), "mine": kept["sort"] == "mine",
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


def _section_done(binder_id: int, error: str = "") -> RedirectResponse:
    return RedirectResponse(f"/collection/binders/{binder_id}?sections=1" + (f"&done={quote(error)}" if error else ""),
                            status_code=303)


@router.post("/collection/binders/{binder_id}/sections")
def binder_section_add(binder_id: int, name: str = Form(""), first_page: int = Form(1), pages: int = Form(1),
                       user=Depends(current_user)):
    _binder_or_404(user, str(binder_id))
    try:
        binder_pockets.add_section(conn, user["collection_id"], binder_id, name, first_page, pages,
                                   binder_pages.settings(conn, user["collection_id"], binder_id)["layout"])
    except ValueError as e:
        return _section_done(binder_id, str(e))
    return _section_done(binder_id)


@router.post("/collection/binders/{binder_id}/sections/{section_id}/{action}")
def binder_section_change(binder_id: int, section_id: int, action: str, name: str = Form(""), user=Depends(current_user)):
    """Rename, delete, or move a section up or down with its pages."""
    _binder_or_404(user, str(binder_id))
    cid = user["collection_id"]
    try:
        if action == "rename":
            binder_pockets.rename_section(conn, cid, binder_id, section_id, name)
        elif action == "delete":
            binder_pockets.delete_section(conn, cid, binder_id, section_id)
        elif action in ("up", "down"):
            binder_pockets.move_section(conn, cid, binder_id, section_id, action == "up")
            return RedirectResponse(f"/collection/binders/{binder_id}?sections=1&undo=1", status_code=303)
        else:
            raise HTTPException(404)
    except ValueError as e:
        return _section_done(binder_id, str(e))
    return _section_done(binder_id)


def _map_page(request: Request, user, in_binder: dict, head: dict):
    """Map: every spread as small blocks (a card, a chase, empty), sections named, the middle marked. A spread
    opens the pages there."""
    bid = in_binder["id"]
    kept = head["binder_set"]
    rows = head.pop("binder_rows")
    mine = kept["sort"] == "mine"
    built = pages_for(rows, kept, "", 1, lambda r: None, binder_pockets.rows(conn, bid) if mine else None)
    spots = binder_pockets.rows(conn, bid) if mine else {}
    layout, pages = kept["layout"], built["pages"]
    cells = []
    for n, pg in enumerate(pages):
        page_cells = []
        for k, r in enumerate(pg):
            at = n * layout + k
            kind = "card" if r is not None else "chase" if at in spots and spots[at]["inventory_id"] is None else "empty"
            page_cells.append(kind)
        cells.append(page_cells)
    secs = binder_pockets.sections(conn, bid) if mine else []
    names = {}
    for sec in secs:
        names.setdefault(sec["first_pocket"] // layout + 1, []).append(sec["name"])
    spreads = _spreads(len(pages), kept["first_side"])
    return templates.TemplateResponse(request, "binder_map.html", {
        "user": user, "in_binder": in_binder, **head, "cells": cells, "spreads": spreads, "section_names": names,
        "middle": (len(spreads) - 1) // 2, "layout": layout,
        "waiting": built["waiting"],
    })


def _spreads(count: int, first_side: str) -> list[list]:
    """Pages grouped as they face each other: [[None, 1], [2, 3], ...] with page 1 on the right, None for the
    inside cover or the back."""
    pages = ([None] if first_side != "left" else []) + list(range(1, count + 1))
    if len(pages) % 2:
        pages.append(None)
    return [pages[i:i + 2] for i in range(0, len(pages), 2)]
