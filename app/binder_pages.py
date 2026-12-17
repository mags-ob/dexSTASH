"""Binders as pages you flip through, like a real binder. Each copy takes one pocket, in the
binder's own order (its layout and sort are kept on the binder; Not in a binder keeps its own in app_meta).
After the last card the last page shows empty sleeves. The grid view (My Stash' usual grid, with search,
Filter and bulk select) is a toggle away; each login's last choice is remembered."""

import json
import sqlite3

from .display import fold

LAYOUTS = (4, 9, 12)
SORTS = {"mine": "My order", "set": "Set and number", "dex": "Pokédex number", "newest": "Newest added",
         "price": "Price high first", "name": "Name"}
SORTED_BY = {"mine": "in your order", "set": "sorted by set and number", "dex": "sorted by Pokédex number", "newest": "newest added first",
             "price": "highest price first", "name": "sorted by name"}
VIEWS = ("pages", "grid", "map")
# Lay out (#59): fills pockets once in one of these. "Set and number" is newest set first, as the binder order.
LAYOUT_ORDERS = {"set": "Set and number", "oldest": "Oldest set first", "name": "Name", "price": "Value, high first",
                 "dex": "Pokédex number", "newest": "Date added, newest first"}


def _loose_key(collection_id: int) -> str:
    return f"loose_binder:{collection_id}"


def settings(conn: sqlite3.Connection, collection_id: int, binder_id: int | None) -> dict:
    """{'layout', 'sort'} for a binder, or Not in a binder (None)."""
    if binder_id is None:
        row = conn.execute("SELECT value FROM app_meta WHERE key = ?", (_loose_key(collection_id),)).fetchone()
        try:
            saved = json.loads(row[0]) if row else {}
        except ValueError:
            saved = {}
    else:
        row = conn.execute("SELECT layout, sort, first_side FROM binders WHERE id = ? AND collection_id = ?",
                           (binder_id, collection_id)).fetchone()
        saved = dict(row) if row else {}
    sort = saved.get("sort") if saved.get("sort") in SORTS else "set"
    if binder_id is None:  # Not in a binder has no pockets of its own, and Order is gone (#59 round 2)
        sort = "set"
    return {"layout": saved.get("layout") if saved.get("layout") in LAYOUTS else 9, "sort": sort,
            "first_side": "left" if saved.get("first_side") == "left" else "right"}


def save(conn: sqlite3.Connection, collection_id: int, binder_id: int | None, layout: int, sort: str,
         first_side: str = "right") -> None:
    """Pockets a page and order; for a real binder also which side page 1 is on. Leaving My order keeps the
    pockets (binder_pockets), so choosing it again brings the arrangement back."""
    if layout not in LAYOUTS or sort not in SORTS or (sort == "mine" and binder_id is None):
        raise ValueError("Pick a layout and an order from the list.")
    if binder_id is None:
        conn.execute("INSERT INTO app_meta (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                     (_loose_key(collection_id), json.dumps({"layout": layout, "sort": sort})))
    else:
        conn.execute("UPDATE binders SET layout = ?, sort = ?, first_side = ? WHERE id = ? AND collection_id = ?",
                     (layout, sort, "left" if first_side == "left" else "right", binder_id, collection_id))
    conn.commit()


def view(conn: sqlite3.Connection, user_id: int, asked: str = "") -> str:
    """'pages' (the default) or 'grid': what was asked for, remembered for this login, else the last choice."""
    if asked in VIEWS:
        conn.execute("INSERT INTO user_prefs (user_id, key, value) VALUES (?, 'binder_view', ?) "
                     "ON CONFLICT (user_id, key) DO UPDATE SET value = excluded.value", (user_id, asked))
        conn.commit()
        return asked
    row = conn.execute("SELECT value FROM user_prefs WHERE user_id = ? AND key = 'binder_view'", (user_id,)).fetchone()
    return row[0] if row and row[0] in VIEWS else "pages"


def spread(conn: sqlite3.Connection, user_id: int, binder_id: int, asked: str = "") -> bool:
    """One page (False) or Spread (True) on a phone for this binder: what was asked for ('1' or '0'), remembered
    for this login and binder (#59 round 2)."""
    key = f"binder_spread:{binder_id}"
    if asked in ("0", "1"):
        conn.execute("INSERT INTO user_prefs (user_id, key, value) VALUES (?, ?, ?) "
                     "ON CONFLICT (user_id, key) DO UPDATE SET value = excluded.value", (user_id, key, asked))
        conn.commit()
        return asked == "1"
    row = conn.execute("SELECT value FROM user_prefs WHERE user_id = ? AND key = ?", (user_id, key)).fetchone()
    return bool(row and row[0] == "1")


def ordered(rows: list[dict], sort: str | None, dex_of=lambda r: None) -> list[dict]:
    """The rows in the binder's order (None, or My order, which binder_pockets places: as they are)."""
    rows = list(rows)
    if sort is None or sort == "mine":
        return rows
    if sort == "dex":
        rows.sort(key=lambda r: (r["sort_number"], r["number"]))
        rows.sort(key=lambda r: (dex_of(r) or 99999, r["release_date"] or ""))
    elif sort == "newest":
        rows.sort(key=lambda r: -(r["added_order"] or 0))
    elif sort == "price":
        rows.sort(key=lambda r: (r["price"] is None, -(r["price"] or 0), fold(r["name"] or "")))
    elif sort == "name":
        rows.sort(key=lambda r: (fold(r["name"] or ""), r["release_date"] or ""))
    elif sort == "oldest":  # oldest set first, then card number
        rows.sort(key=lambda r: (r["sort_number"], r["number"], r["variant"]))
        rows.sort(key=lambda r: (r["release_date"] or "9999", r["set_id"]))
    else:  # set and number, newest set first, as My Stash' "Set & number"
        rows.sort(key=lambda r: (r["sort_number"], r["number"], r["variant"]))
        rows.sort(key=lambda r: (r["release_date"] or "", r["set_id"]), reverse=True)
    return rows


def pockets(rows: list[dict], sort: str | None, dex_of=lambda r: None) -> list[dict]:
    """One pocket per copy, in order."""
    return [r for r in ordered(rows, sort, dex_of) for _ in range(max(int(r["quantity"] or 0), 0))]


def pages(pocket_list: list, layout: int) -> list[list]:
    """The pockets in pages of `layout`, the last one filled with empty sleeves (None). An empty binder
    still has one page of empty sleeves."""
    out = [pocket_list[i:i + layout] for i in range(0, len(pocket_list), layout)] or [[]]
    out[-1] = out[-1] + [None] * (layout - len(out[-1]))
    return out


def page_of(pocket_list: list, layout: int, matches) -> tuple[int, int] | None:
    """(page number from 1, pocket index) of the first pocket matches(row) is true for."""
    for i, r in enumerate(pocket_list):
        if r is not None and matches(r):
            return i // layout + 1, i
    return None
