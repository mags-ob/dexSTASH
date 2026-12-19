"""Binder covers and picture pockets (#59 PR 5).

A picture is a card's own picture (kept as the card's id, no file) or a file: Pokémon art fetched once from the
PokeAPI sprites the themes already use, or a picture pasted or uploaded from the phone. Files live in the card
photos folder, re-saved by the app (never stored as sent). Art by and Found on are only kept and shown: the app
never reads the page a picture was found on (rules/core.md, rule 3).

A picture fills a block of pockets on one page. Its top-left pocket holds the block's cols and rows; the other
pockets it covers hold the same picture with 0 and 0, so every pocket rule (push along, Place all, Lay out)
steps around them."""

import io
import re
import sqlite3
import uuid
from pathlib import Path
from urllib.parse import quote, urlsplit

from . import binder_pockets, db, handmade

SIDE = 1600  # a whole page's picture still looks sharp on a big screen
POKEMON_ART = {
    "sprite": ("Sprite", "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/{id}.png"),
    "shiny": ("Shiny sprite", "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/shiny/{id}.png"),
    "artwork": ("Official artwork",
                "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/other/official-artwork/{id}.png"),
}
SIZES = {"1x1": (1, 1), "2x1": (2, 1), "1x2": (1, 2), "2x2": (2, 2), "row": (0, 1), "page": (0, 0)}
SIZE_LABELS = {"1x1": "One pocket", "2x1": "Two wide", "1x2": "Two tall", "2x2": "Two by two", "row": "The whole row",
               "page": "The whole page"}
COLOURS = {"red": "#d64545", "orange": "#e8833a", "yellow": "#e3b51e", "green": "#3f9c5a", "teal": "#2a9d8f",
           "blue": "#3a6fd8", "purple": "#7b4fd6", "pink": "#d6508f", "grey": "#7a7f87"}
_NAME = re.compile(r"[0-9a-f]{32}\.(?:jpg|png)")


def folder() -> Path:
    return handmade.FOLDER


def links(pokemon: str) -> list[tuple[str, str]]:
    """Sites to look for art on, opened in the browser (the app never reads them). With a Pokémon: its search."""
    name = pokemon.strip()
    if not name:
        return [("PokéOS art archive", "https://www.pokeos.com/archive/art"),
                ("Pokémon Database artwork", "https://pokemondb.net/artwork")]
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return [(f"PokéOS art for {name}", f"https://www.pokeos.com/archive/art/search?q={quote(name.upper())}"),
            (f"Pokémon Database: {name}", f"https://pokemondb.net/artwork/{quote(slug)}")]


def crop_box(text: str) -> tuple[float, float, float, float] | None:
    """'x,y,w,h' as parts of the picture (0 to 1), as Check before saving sends it, or None when it's missing or
    makes no sense (then the whole picture is kept)."""
    try:
        x, y, w, h = (float(v) for v in (text or "").split(","))
    except ValueError:
        return None
    if not (0 <= x < 1 and 0 <= y < 1 and 0.01 <= w and 0.01 <= h and x + w <= 1.001 and y + h <= 1.001):
        return None
    return x, y, min(w, 1 - x), min(h, 1 - y)


def save_file(data: bytes, crop: tuple[float, float, float, float] | None = None) -> str:
    """Re-save a picture (pasted, uploaded or fetched) in the photos folder and give back its file name, cut to
    `crop` (parts of the picture: x, y, width, height) when given. Refuses anything that isn't a picture, or is
    bigger than a photo may be."""
    if len(data) > handmade.MAX_BYTES:
        raise ValueError("That picture is too big.")
    from PIL import Image, ImageOps
    try:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))
        image.load()
    except Exception:
        raise ValueError("That file isn't a picture.")
    if crop:
        x, y, w, h = crop
        width, height = image.size
        image = image.crop((round(x * width), round(y * height), max(round((x + w) * width), round(x * width) + 1),
                            max(round((y + h) * height), round(y * height) + 1)))
    image.thumbnail((SIDE, SIDE))
    here = folder()
    here.mkdir(parents=True, exist_ok=True)
    clear = image.mode in ("RGBA", "LA", "P") and "A" in image.convert("RGBA").getbands()
    if clear:  # sprites and artwork keep their see-through background
        name = f"{uuid.uuid4().hex}.png"
        image.convert("RGBA").save(here / name, "PNG", optimize=True)
    else:
        name = f"{uuid.uuid4().hex}.jpg"
        image.convert("RGB").save(here / name, "JPEG", quality=88)
    return name


def path_of(name: str) -> Path | None:
    if not _NAME.fullmatch(name or ""):
        return None
    path = folder() / name
    return path if path.exists() else None


def media_type(path: Path) -> str:
    return "image/png" if path.suffix == ".png" else "image/jpeg"


def fetch_pokemon(species_id: int, kind: str, get=None) -> str:
    """Pokémon art, fetched once from the PokeAPI sprites (through the sites queue) and kept as a file."""
    from . import sites
    if kind not in POKEMON_ART or not 0 < species_id < 2000:
        raise ValueError("Pick a Pokémon and a picture.")
    get = get or (lambda url: sites.get(url, timeout=30, follow_redirects=True))
    resp = get(POKEMON_ART[kind][1].format(id=species_id))
    if resp.status_code != 200:
        raise ValueError("That picture couldn't be fetched. Try another, or try later.")
    return save_file(resp.content)


def _clean_link(found_on: str) -> str | None:
    text = found_on.strip()
    if not text:
        return None
    parts = urlsplit(text if "://" in text else "https://" + text)
    if parts.scheme not in ("http", "https") or not parts.hostname or "." not in parts.hostname:
        raise ValueError("Found on should be a web address, like https://www.pokeos.com/...")
    return parts.geturl()[:500]


def create(conn: sqlite3.Connection, collection_id: int, *, card_id: str | None = None, file: str | None = None,
           art_by: str = "", found_on: str = "") -> int:
    """A new picture: a card's (card_id) or a saved file. Gives back its id."""
    link = _clean_link(found_on)
    if card_id:
        if conn.execute("SELECT 1 FROM cards WHERE id = ?", (card_id,)).fetchone() is None:
            raise ValueError("That card isn't there any more.")
        kind = "card"
    elif file and path_of(file):
        kind = "file"
    else:
        raise ValueError("Pick a picture first.")
    with db.transaction(conn):
        cur = conn.execute("INSERT INTO binder_pictures (collection_id, kind, card_id, file, art_by, found_on) "
                           "VALUES (?, ?, ?, ?, ?, ?)", (collection_id, kind, card_id if kind == "card" else None,
                                                         file if kind == "file" else None, art_by.strip()[:120] or None, link))
    return cur.lastrowid


def get(conn: sqlite3.Connection, collection_id: int, picture_id: int | None) -> dict | None:
    if picture_id is None:
        return None
    row = conn.execute("SELECT * FROM binder_pictures WHERE id = ? AND collection_id = ?", (picture_id, collection_id)).fetchone()
    return dict(row) if row else None


def pictures_of(picture: dict, file_url, card_pics) -> list[tuple[str, str]]:
    """Addresses to try for a picture, best first: file_url(picture) for a saved file, card_pics(card id) for a
    card's (its own pictures, the way grids show them)."""
    if picture["kind"] == "file":
        return [(file_url(picture), "")]
    return list(card_pics(picture["card_id"]) or [])


def rows_for(conn: sqlite3.Connection, collection_id: int, ids, pics_of) -> dict[int, dict]:
    """picture id -> a row to draw it with: picture, pics (pics_of(picture)), src, name, number, art_by,
    found_on, found_host."""
    out = {}
    for pid in set(ids):
        pic = get(conn, collection_id, pid)
        if not pic:
            continue
        card = conn.execute("SELECT name, number FROM cards WHERE id = ?", (pic["card_id"],)).fetchone() if pic["card_id"] else None
        pics = pics_of(pic)
        out[pid] = {"picture": True, "picture_id": pid, "pics": pics, "src": pics[0][0] if pics else None,
                    "name": card["name"] if card else "Picture", "number": card["number"] if card else "",
                    "art_by": pic["art_by"], "found_on": pic["found_on"],
                    "found_host": urlsplit(pic["found_on"] or "").hostname or "", "card_id": pic["card_id"],
                    "inventory_id": None}
    return out


def _grid(layout: int) -> tuple[int, int]:
    """(columns, rows) of a page."""
    return (2, 2) if layout == 4 else (3, layout // 3)


def block(pocket: int, cols: int, rows: int, layout: int) -> list[int]:
    """The pockets a picture at `pocket` cols wide and rows tall fills, or ValueError when it won't fit on that
    page (a picture never crosses to the next page or the facing one)."""
    ncols, nrows = _grid(layout)
    first, k = (pocket // layout) * layout, pocket % layout
    col, row = k % ncols, k // ncols
    if cols < 1 or rows < 1 or col + cols > ncols or row + rows > nrows:
        raise ValueError("That size doesn't fit on the page from this pocket. Pick a smaller one, or start further up or left.")
    return [first + (row + r) * ncols + col + c for r in range(rows) for c in range(cols)]


def size_of(size: str, pocket: int, layout: int) -> tuple[int, int]:
    """cols and rows for a size: a name from SIZES, or 'CxR' as tapping the block's far corner gives it. A whole
    row starts at the row's left, so it's worked out from there."""
    ncols, nrows = _grid(layout)
    named = re.fullmatch(r"([1-9])x([1-9])", size or "")
    cols, rows = (int(named[1]), int(named[2])) if named else SIZES.get(size, (1, 1))
    return (cols or ncols, rows or nrows)


def corner_grid(spots: dict, pocket: int, layout: int) -> dict:
    """The page a block starts on, for choosing its size by tapping its far corner: columns, and one cell a
    pocket with the size it gives ('CxR', None before or left of the start) and whether something that stops a
    block (a chase or another picture) is there."""
    ncols, _ = _grid(layout)
    first, k = (pocket // layout) * layout, pocket % layout
    col, row = k % ncols, k // ncols
    mine = (spots.get(pocket) or {}).get("picture_id")
    cells = []
    for n in range(layout):
        c, r = n % ncols, n // ncols
        here = spots.get(first + n) or {}
        stops = (here.get("picture_id") is not None and here.get("picture_id") != mine) or bool(here and binder_pockets.is_chase(here))
        size = f"{c - col + 1}x{r - row + 1}" if c >= col and r >= row else None
        cells.append({"pocket": first + n, "size": size, "start": n == k, "stops": bool(stops),
                      "card": here.get("inventory_id") is not None})
    return {"cols": ncols, "cells": cells}


def start_of(size: str, pocket: int, layout: int) -> int:
    """The top-left pocket for a size: a whole row starts at its left edge, the whole page at its first pocket."""
    ncols, _ = _grid(layout)
    first, k = (pocket // layout) * layout, pocket % layout
    if size == "page":
        return first
    if size == "row":
        return first + (k // ncols) * ncols
    return pocket


def place(conn: sqlite3.Connection, collection_id: int, binder_id: int, pocket: int, picture_id: int, size: str,
          layout: int) -> str:
    """Put a picture in a block of pockets from `pocket` (or move/resize the one already there). Cards in the way
    wait under Not placed yet; a chase or another picture in the way stops it. Returns the Undo text."""
    binder_pockets._check(conn, collection_id, binder_id)
    if get(conn, collection_id, picture_id) is None:
        raise ValueError("That picture isn't there any more.")
    top = start_of(size, pocket, layout)
    cols, rows = size_of(size, top, layout)
    cells = block(top, cols, rows, layout)
    before = binder_pockets.rows(conn, binder_id)
    spots = {p: r for p, r in before.items() if r.get("picture_id") != picture_id}  # resizing: the old block goes
    moved = 0
    for p in cells:
        r = spots.get(p)
        if r is None:
            continue
        if r.get("picture_id") is not None:
            raise ValueError("Another picture is in the way. Remove it or pick a smaller size.")
        if binder_pockets.is_chase(r):
            raise ValueError("A chase pocket is in the way. Pick a smaller size, or remove the chase first.")
        del spots[p]  # a card goes to Not placed yet
        moved += 1
    for p in cells:
        spots[p] = binder_pockets.spot(picture_id=picture_id, cols=cols if p == top else 0, rows=rows if p == top else 0)
    text = "Put the picture in" + (f"; {moved} card{'s' if moved != 1 else ''} moved to Not placed yet" if moved else "")
    return binder_pockets._change(conn, binder_id, before, spots, text)


def picture_at(conn: sqlite3.Connection, binder_id: int, pocket: int) -> tuple[int, int] | None:
    """(picture id, its top-left pocket) for any pocket a picture fills."""
    spots = binder_pockets.rows(conn, binder_id)
    r = spots.get(pocket)
    if not r or r.get("picture_id") is None:
        return None
    top = min(p for p, x in spots.items() if x.get("picture_id") == r["picture_id"])
    return r["picture_id"], top


def reset_spans(conn: sqlite3.Connection, binder_id: int) -> int:
    """After pockets a page change, each picture goes back to one pocket (its top-left one): a block can't
    survive the reflow. Gives back how many pictures changed."""
    spots = binder_pockets.rows(conn, binder_id)
    changed = {r["picture_id"] for r in spots.values() if r.get("picture_id") is not None and (r["cols"], r["rows"]) != (1, 1)}
    if not changed:
        return 0
    keep = {p: r for p, r in spots.items() if r.get("picture_id") not in changed or r["cols"]}
    for p, r in keep.items():
        if r.get("picture_id") in changed:
            keep[p] = binder_pockets.spot(picture_id=r["picture_id"])
    with db.transaction(conn):
        binder_pockets._write(conn, binder_id, keep)
        conn.execute("UPDATE binders SET undo_pockets = NULL WHERE id = ?", (binder_id,))
    return len(changed)


def has_spans(conn: sqlite3.Connection, binder_id: int) -> bool:
    return conn.execute("SELECT 1 FROM binder_pockets WHERE binder_id = ? AND picture_id IS NOT NULL AND (cols > 1 OR rows > 1) "
                        "LIMIT 1", (binder_id,)).fetchone() is not None


def set_cover(conn: sqlite3.Connection, collection_id: int, binder_id: int, picture_id: int | None) -> None:
    binder_pockets._check(conn, collection_id, binder_id)
    with db.transaction(conn):
        conn.execute("UPDATE binders SET cover_picture = ? WHERE id = ?", (picture_id, binder_id))
    clean_up(conn, collection_id)


def set_colour(conn: sqlite3.Connection, collection_id: int, binder_id: int, colour: str) -> None:
    binder_pockets._check(conn, collection_id, binder_id)
    with db.transaction(conn):
        conn.execute("UPDATE binders SET colour = ? WHERE id = ?", (colour if colour in COLOURS else None, binder_id))


def clean_up(conn: sqlite3.Connection, collection_id: int) -> int:
    """Forget pictures nothing uses any more (no pocket, cover or Undo points at them) and delete their files
    when no other picture uses the same file. Gives back how many went."""
    used = {r[0] for r in conn.execute("SELECT bp.picture_id FROM binder_pockets bp JOIN binders b ON b.id = bp.binder_id "
                                       "WHERE b.collection_id = ? AND bp.picture_id IS NOT NULL", (collection_id,))}
    used |= {r[0] for r in conn.execute("SELECT cover_picture FROM binders WHERE collection_id = ? AND cover_picture IS NOT NULL",
                                        (collection_id,))}
    import json
    for (saved,) in conn.execute("SELECT undo_pockets FROM binders WHERE collection_id = ? AND undo_pockets IS NOT NULL",
                                 (collection_id,)):
        for row in json.loads(saved).get("rows", []):
            if len(row) > 4 and row[4] is not None:
                used.add(row[4])  # Undo could still bring it back
    gone = [dict(r) for r in conn.execute("SELECT id, file FROM binder_pictures WHERE collection_id = ?", (collection_id,))
            if r["id"] not in used]
    if not gone:
        return 0
    with db.transaction(conn):
        conn.executemany("DELETE FROM binder_pictures WHERE id = ?", [(g["id"],) for g in gone])
    for g in gone:
        if g["file"] and not conn.execute("SELECT 1 FROM binder_pictures WHERE file = ?", (g["file"],)).fetchone():
            path = path_of(g["file"])
            if path:
                path.unlink(missing_ok=True)
    return len(gone)


def in_binder(conn: sqlite3.Connection, binder_id: int, picture_id: int) -> bool:
    """True when the binder shows this picture (a pocket or its cover): what a visitor may load."""
    return conn.execute("SELECT 1 FROM binder_pockets WHERE binder_id = ? AND picture_id = ? UNION "
                        "SELECT 1 FROM binders WHERE id = ? AND cover_picture = ?",
                        (binder_id, picture_id, binder_id, picture_id)).fetchone() is not None
