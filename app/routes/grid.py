"""dexGRID pages (#150): today's grid, the pick sheet's search, answers, and the switch on Account."""
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from .. import display, grid, themes
from .. import web
from ..display import fold
from ..web import _Route, _account_page, admin_user, background, conn, current_user, log, templates

router = APIRouter(route_class=_Route)

RESULTS = 8  # Pokémon shown in the pick sheet at once


def _on() -> None:
    if not grid.enabled(conn):
        raise HTTPException(404)


def _name(dex: int) -> str:
    try:
        return web.names.english_name(dex) or f"#{dex:03d}"
    except Exception:  # the names list isn't here yet: numbers still work
        return f"#{dex:03d}"


def _sprite(dex: int) -> str | None:
    return f"/sprites/{dex}.png" if themes.sprite_path(dex, False).exists() else None


def _get_ready() -> None:
    """Start the download Describe a Pokémon uses, in the background, when PokéAPI's files aren't here."""
    if not grid.ready():
        background.start("describe", "Getting the Pokédex for Describe a Pokémon", web._build_describe)


def home_tile(user) -> dict | None:
    """Home's dexGRID tile: today's progress and streak, or None when dexGRID is off or not ready.
    Never breaks Home."""
    try:
        if not grid.enabled(conn) or not grid.ready():
            return None
        today = display.today()
        g = grid.board(conn, user["id"], today, grid.dex())
        done = [f["username"] for f in grid.finished(conn, user, today) if f["points"] is not None]
        return {"board": g, "stats": grid.stats(conn, user["id"], today), "done": done}
    except Exception:
        log.exception("dexGRID tile")
        return None


@router.get("/grid")
def grid_page(request: Request, user=Depends(current_user)):
    _on()
    if not grid.ready():
        _get_ready()
        return templates.TemplateResponse(request, "grid.html", {"user": user, "waiting": True})
    today = display.today()
    d = grid.dex()
    g = grid.board(conn, user["id"], today, d)
    squares = []
    for i in range(9):
        filled = g["squares"].get(i)
        squares.append({"i": i, "row": g["labels"][i // 3], "column": g["labels"][3 + i % 3],
                        "dex": filled["dex_id"] if filled else None, "points": filled["points"] if filled else None,
                        "new": bool(filled and filled["new"]),
                        "name": _name(filled["dex_id"]) if filled else None,
                        "sprite": _sprite(filled["dex_id"]) if filled else None})
    return templates.TemplateResponse(request, "grid.html", {
        "user": user, "waiting": False, "g": g, "squares": squares, "today": today,
        "stats": grid.stats(conn, user["id"], today), "others": grid.finished(conn, user, today),
        "message": request.query_params.get("m", "")[:200], "no_counts": grid.NO_COUNTS, "bonus": grid.NEW_BONUS,
    })


def search(text: str, limit: int = RESULTS) -> list[int]:
    """Pokémon numbers for what was typed: a number, a whole name in any language, or the start of
    (then any part of) an English name."""
    text = (text or "").strip()
    if not text:
        return []
    number = text.lstrip("#")
    if number.isdigit():
        n = int(number)
        return [n] if n in grid.dex().info else []
    found: list[int] = []
    try:
        exact = web.names.species_id(text)
        if exact and exact in grid.dex().info and len(text) > 2:
            found.append(exact)
        wanted = fold(text)
        english = [(i, fold(web.names.english_name(i) or "")) for i in grid.dex().info]
        found += [i for i, n in english if n.startswith(wanted) and i not in found]
        found += [i for i, n in english if wanted in n and not n.startswith(wanted) and i not in found]
    except Exception:  # no names list yet
        log.exception("dexGRID search")
    return found[:limit]


@router.get("/grid/search")
def grid_search(request: Request, q: str = "", square: int = 0, user=Depends(current_user)):
    _on()
    if not grid.ready():
        return HTMLResponse("")
    d = grid.dex()
    results = [{"dex": i, "name": _name(i), "gen": d.info[i]["gen"], "sprite": _sprite(i)} for i in search(q)]
    return templates.TemplateResponse(request, "_grid_results.html", {"results": results, "square": square, "q": q})


@router.post("/grid/answer")
def grid_answer(request: Request, square: int = Form(...), dex: int = Form(...), user=Depends(current_user)):
    """A pick for a square. With htmx: a wrong pick answers into the sheet, a right one reloads the grid."""
    _on()
    if not grid.ready():
        raise HTTPException(409, "dexGRID is still getting the Pokémon list. Try again in a minute.")
    result = grid.answer(conn, user["id"], display.today(), square, dex, grid.dex(), _name(dex))
    if request.headers.get("HX-Request"):
        if result["ok"]:
            return Response(status_code=204, headers={"HX-Refresh": "true"})
        return templates.TemplateResponse(request, "_grid_message.html", {"result": result})
    return RedirectResponse(f"/grid?m={quote(result['message'])}", status_code=303)


@router.post("/account/dexgrid")
def account_dexgrid(request: Request, on: str = Form(""), user=Depends(admin_user)):
    """Turn dexGRID on or off for everyone on this server. Results are kept either way."""
    grid.set_enabled(conn, bool(on))
    return _account_page(request, user, "dexGRID is on." if on else "dexGRID is off. Everyone's results are kept.")
