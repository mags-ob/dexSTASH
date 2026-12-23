"""A binder's own pocket order (#59): which copy, or chase, sits in which pocket.

Being in a binder (binder_copies) and having a pocket (binder_pockets) are two facts. A copy in a binder without
a pocket is Not placed yet; nothing is stored for that. Pockets count from 0 across the binder, so a page is
pocket // layout, and a change of pockets a page keeps every pocket's number. Gaps are kept, like a real binder.

Each change saves the pockets as they were and a fingerprint of how it left them, so Undo can put them back
only while nothing else has changed since."""

import hashlib
import json
import sqlite3

from . import db

MAX_POCKET = 12 * 1000  # far more pages than any binder; stops a typo'd number making a huge empty binder


class NeedChoice(ValueError):
    """The pocket asked for is full: swap the two, or push the rest along."""


def _check(conn: sqlite3.Connection, collection_id: int, binder_id: int) -> None:
    if not conn.execute("SELECT 1 FROM binders WHERE id = ? AND collection_id = ?", (binder_id, collection_id)).fetchone():
        raise ValueError("That binder isn't there any more.")


def spot(inventory_id: int | None = None, card_id: str | None = None, variant: str | None = None,
         picture_id: int | None = None, cols: int = 1, rows: int = 1) -> dict:
    """One used pocket: a card (inventory_id), a chase (card_id and variant), or a picture (picture_id; the
    picture's top-left pocket has its block's cols and rows, the other pockets it covers have 0)."""
    return {"inventory_id": inventory_id, "card_id": card_id, "variant": variant, "picture_id": picture_id,
            "cols": cols, "rows": rows}


def is_chase(r: dict | None) -> bool:
    return r is not None and r["inventory_id"] is None and r.get("picture_id") is None and bool(r["card_id"])


def rows(conn: sqlite3.Connection, binder_id: int) -> dict[int, dict]:
    """pocket -> spot() for every used pocket."""
    return {r["pocket"]: spot(r["inventory_id"], r["card_id"], r["variant"], r["picture_id"], r["cols"], r["rows"])
            for r in conn.execute("SELECT pocket, inventory_id, card_id, variant, picture_id, cols, rows FROM binder_pockets "
                                  "WHERE binder_id = ?", (binder_id,))}


def has_any(conn: sqlite3.Connection, binder_id: int) -> bool:
    return conn.execute("SELECT 1 FROM binder_pockets WHERE binder_id = ? LIMIT 1", (binder_id,)).fetchone() is not None


def _write(conn: sqlite3.Connection, binder_id: int, spots: dict[int, dict]) -> None:
    conn.execute("DELETE FROM binder_pockets WHERE binder_id = ?", (binder_id,))
    conn.executemany("INSERT INTO binder_pockets (binder_id, pocket, inventory_id, card_id, variant, picture_id, cols, rows) "
                     "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [(binder_id, p, *_flat(r)) for p, r in spots.items()])


def _flat(r: dict) -> tuple:
    return (r["inventory_id"], r["card_id"], r["variant"], r.get("picture_id"), r.get("cols", 1), r.get("rows", 1))


def _fingerprint(spots: dict[int, dict]) -> str:
    flat = sorted((p, *_flat(r)) for p, r in spots.items())
    return hashlib.sha256(json.dumps(flat).encode()).hexdigest()[:16]


def sections(conn: sqlite3.Connection, binder_id: int) -> list[dict]:
    """The binder's sections in page order: id, name, first_pocket, pockets."""
    return [dict(r) for r in conn.execute("SELECT id, name, first_pocket, pockets FROM binder_sections WHERE binder_id = ? "
                                          "ORDER BY first_pocket, position", (binder_id,))]


def _save_undo(conn: sqlite3.Connection, binder_id: int, before: dict[int, dict], after: dict[int, dict],
               text: str, sections_before: list[dict] | None = None) -> None:
    saved = {"rows": [[p, *_flat(r)] for p, r in before.items()],
             "after": _fingerprint(after), "text": text, "sections": sections_before}
    conn.execute("UPDATE binders SET undo_pockets = ? WHERE id = ?", (json.dumps(saved), binder_id))


def _change(conn: sqlite3.Connection, binder_id: int, before: dict[int, dict], after: dict[int, dict], text: str,
            new_sections: list[dict] | None = None) -> str:
    """Store the new pockets (and sections, when they move too) with their Undo, in one go. Returns text (what
    the Undo bar says)."""
    old_sections = sections(conn, binder_id) if new_sections is not None else None
    with db.transaction(conn):
        _write(conn, binder_id, after)
        if new_sections is not None:
            for sec in new_sections:
                conn.execute("UPDATE binder_sections SET first_pocket = ? WHERE id = ?", (sec["first_pocket"], sec["id"]))
        _save_undo(conn, binder_id, before, after, text, old_sections)
    cid = conn.execute("SELECT collection_id FROM binders WHERE id = ?", (binder_id,)).fetchone()[0]
    if conn.execute("SELECT 1 FROM binder_pictures WHERE collection_id = ? LIMIT 1", (cid,)).fetchone():
        from . import binder_pictures  # a picture nothing (not even Undo) uses any more goes, with its file
        binder_pictures.clean_up(conn, cid)
    return text


def undo_text(conn: sqlite3.Connection, binder_id: int) -> str | None:
    """What the last change was, while it can still be undone."""
    row = conn.execute("SELECT undo_pockets FROM binders WHERE id = ?", (binder_id,)).fetchone()
    if not row or not row[0]:
        return None
    saved = json.loads(row[0])
    return saved["text"] if saved["after"] == _fingerprint(rows(conn, binder_id)) else None


def undo(conn: sqlite3.Connection, collection_id: int, binder_id: int) -> bool:
    """Put the pockets back as they were before the last change, unless something changed them since."""
    _check(conn, collection_id, binder_id)
    if undo_text(conn, binder_id) is None:
        return False
    saved = json.loads(conn.execute("SELECT undo_pockets FROM binders WHERE id = ?", (binder_id,)).fetchone()[0])
    with db.transaction(conn):
        _write(conn, binder_id, {row[0]: spot(*row[1:]) for row in saved["rows"]})
        for sec in saved.get("sections") or []:  # a section move comes back too
            conn.execute("UPDATE binder_sections SET first_pocket = ? WHERE id = ? AND binder_id = ?",
                         (sec["first_pocket"], sec["id"], binder_id))
        conn.execute("UPDATE binders SET undo_pockets = NULL WHERE id = ?", (binder_id,))
    trim(conn)  # a copy that left the binder since can't come back into a pocket
    return True


def held(conn: sqlite3.Connection, binder_id: int) -> dict[int, int]:
    """inventory id -> copies of that line in the binder."""
    return {r[0]: r[1] for r in conn.execute("SELECT inventory_id, qty FROM binder_copies WHERE binder_id = ?", (binder_id,))}


def not_placed(conn: sqlite3.Connection, binder_id: int) -> dict[int, int]:
    """inventory id -> copies in the binder that have no pocket (Not placed yet)."""
    out = held(conn, binder_id)
    for r in rows(conn, binder_id).values():
        if r["inventory_id"] in out:
            out[r["inventory_id"]] -= 1
    return {i: n for i, n in out.items() if n > 0}


def trim(conn: sqlite3.Connection) -> None:
    """A line can't fill more pockets than it has copies in the binder: drop the extra ones, latest pocket first.
    An arranged page then shows the gap."""
    over = conn.execute(
        "SELECT bp.binder_id, bp.inventory_id, COUNT(*) - COALESCE(MAX(bc.qty), 0) AS extra FROM binder_pockets bp "
        "LEFT JOIN binder_copies bc ON bc.binder_id = bp.binder_id AND bc.inventory_id = bp.inventory_id "
        "WHERE bp.inventory_id IS NOT NULL GROUP BY bp.binder_id, bp.inventory_id HAVING extra > 0").fetchall()
    if not over:
        return
    with db.transaction(conn):
        for binder_id, inventory_id, extra in over:
            conn.execute("DELETE FROM binder_pockets WHERE rowid IN (SELECT rowid FROM binder_pockets WHERE binder_id = ? "
                         "AND inventory_id = ? ORDER BY pocket DESC LIMIT ?)", (binder_id, inventory_id, extra))


def start(conn: sqlite3.Connection, collection_id: int, binder_id: int, keep: bool, order: list[int]) -> None:
    """The first Arrange: every copy takes the pocket it shows in now (keep; order is one inventory id a copy, in
    today's order), or all go to Not placed yet. Either way the binder is in My order from now on."""
    _check(conn, collection_id, binder_id)
    before = rows(conn, binder_id)
    spots = {p: r for p, r in before.items() if not _is_card(r)}  # chase and picture pockets stay where they are
    if keep:
        room = dict(held(conn, binder_id))
        at = 0
        for inventory_id in order:
            if room.get(inventory_id, 0) > 0:
                room[inventory_id] -= 1
                while at in spots:
                    at += 1
                spots[at] = _card(inventory_id)
    if before:  # an arrangement is replaced: Undo can bring it back
        _change(conn, binder_id, before, spots, "Started again")
        with db.transaction(conn):
            conn.execute("UPDATE binders SET sort = 'mine' WHERE id = ?", (binder_id,))
        return
    with db.transaction(conn):
        _write(conn, binder_id, spots)
        conn.execute("UPDATE binders SET sort = 'mine', undo_pockets = NULL WHERE id = ?", (binder_id,))


def retire_order(conn: sqlite3.Connection, collection_id: int, binder_id: int, order: list[int]) -> None:
    """A binder kept in an order that's no longer a setting moves to My order: back to the
    arrangement it already has, or, never arranged, with each copy in the pocket it shows in today (order)."""
    if any(_is_card(r) for r in rows(conn, binder_id).values()):
        _check(conn, collection_id, binder_id)
        with db.transaction(conn):
            conn.execute("UPDATE binders SET sort = 'mine' WHERE id = ?", (binder_id,))
        return
    start(conn, collection_id, binder_id, True, order)


def _card(inventory_id: int) -> dict:
    return spot(inventory_id)


def _is_card(r: dict | None) -> bool:
    return r is not None and r["inventory_id"] is not None


def place(conn: sqlite3.Connection, collection_id: int, binder_id: int, to: int, *, pocket: int | None = None,
          line: int | None = None, how: str = "", name: str = "") -> str:
    """Put what's held (a pocket's card or chase, or one Not placed yet copy of a line) into pocket `to`.
    An empty pocket just takes it; a full one needs how: 'swap' (the two change places; from Not placed yet, the
    card there goes to Not placed yet) or 'push' (each later card moves one pocket, up to the next empty one,
    stepping over chase pockets; with none empty, the last goes after the last pocket). Returns the Undo text."""
    _check(conn, collection_id, binder_id)
    if not 0 <= to < MAX_POCKET:
        raise ValueError("That pocket isn't in this binder.")
    before = rows(conn, binder_id)
    spots = dict(before)
    if pocket is not None:
        if pocket not in spots:
            raise ValueError("That pocket is empty now.")
        if spots[pocket].get("picture_id") is not None:
            raise ValueError("A picture stays where it is: change its size or remove it instead.")
        moving = spots.pop(pocket)
    elif line is not None:
        if not_placed(conn, binder_id).get(line, 0) < 1:
            raise ValueError("That card is already in a pocket.")
        moving = _card(line)
    else:
        raise ValueError("Pick a card to move first.")
    if pocket == to:
        return ""
    there = spots.get(to)
    if is_chase(there) and pocket is None:  # from Not placed yet: there's no pocket to swap the chase back into
        got = conn.execute("SELECT card_id, variant FROM inventory WHERE id = ?", (line,)).fetchone()
        if got and (got[0], got[1]) == (there["card_id"], there["variant"]):
            there = None  # the very card the chase waited for: it fills the pocket
        elif how == "swap":
            raise ValueError("That pocket is saved for a chase. Push the rest along, or pick an empty pocket.")
    if there is not None and there.get("picture_id") is not None and how != "push":
        raise ValueError("A picture is in that pocket. Remove it first.")
    if there is None:
        spots[to] = moving
    elif how == "swap":
        spots[to] = moving
        if pocket is not None:
            spots[pocket] = there
    elif how == "push":
        if there.get("picture_id") is not None:
            raise ValueError("A picture is in that pocket. Remove it first.")
        spots[to], carry, at = moving, there, to + 1
        while carry is not None:
            if at >= MAX_POCKET:
                raise ValueError("This binder is full.")
            here = spots.get(at)
            if here is not None and not _is_card(here):  # a chase or picture stays where it was put
                at += 1
                continue
            spots[at], carry = carry, here
            at += 1
    else:
        raise NeedChoice("That pocket is full.")
    return _change(conn, binder_id, before, spots, f"Moved {name}" if name else "Moved")


def remove(conn: sqlite3.Connection, collection_id: int, binder_id: int, pocket: int, name: str = "") -> str:
    """Empty a pocket: a card goes to Not placed yet (it stays in the binder), a chase pocket just empties."""
    _check(conn, collection_id, binder_id)
    before = rows(conn, binder_id)
    if pocket not in before:
        return ""
    spots = dict(before)
    picture = spots[pocket].get("picture_id")
    if picture is not None:  # a picture leaves its whole block
        spots = {p: r for p, r in spots.items() if r.get("picture_id") != picture}
        return _change(conn, binder_id, before, spots, "Removed the picture")
    del spots[pocket]
    return _change(conn, binder_id, before, spots, f"Took {name} out of its pocket" if name else "Emptied the pocket")


def fill(conn: sqlite3.Connection, collection_id: int, binder_id: int, where: str, order: list[int]) -> str:
    """Place all: every Not placed yet copy, in `order` (inventory ids, a line may repeat), into the empty pockets
    from the first page on ('gaps'), or after the last used pocket ('end')."""
    _check(conn, collection_id, binder_id)
    before = rows(conn, binder_id)
    spots = dict(before)
    waiting = not_placed(conn, binder_id)
    queue = []
    for inventory_id in list(dict.fromkeys(order)) + sorted(waiting):
        while waiting.get(inventory_id, 0) > 0:
            queue.append(inventory_id)
            waiting[inventory_id] -= 1
    if not queue:
        return ""
    at = 0 if where == "gaps" else (max(spots) + 1 if spots else 0)
    for inventory_id in queue:
        while at in spots:
            at += 1
        spots[at] = _card(inventory_id)
    n = len(queue)
    return _change(conn, binder_id, before, spots, f"Placed {n} card{'s' if n != 1 else ''}")


def pocket_list(spots: dict[int, dict], lines: dict[int, dict], layout: int, chases: dict | None = None,
                pictures: dict | None = None) -> list:
    """The binder's pockets in order for binder_pages.pages: each a line's row, a chase's row (chase_rows, with
    chase set), a picture's row (binder_pictures.rows_for, with picture, cols, rows and covered set) or None."""
    size = max(spots) + 1 if spots else 0
    out: list = [None] * size
    for p, r in spots.items():
        if r["inventory_id"] is not None:
            out[p] = lines.get(r["inventory_id"])
        elif r.get("picture_id") is not None:
            out[p] = (pictures or {}).get(r["picture_id"]) and dict(pictures[r["picture_id"]], cols=r["cols"], rows=r["rows"],
                                                                     covered=not r["cols"])
        elif chases:
            out[p] = chases.get((r["card_id"], r["variant"]))
    return out


def chase_rows(conn: sqlite3.Connection, spots: dict[int, dict]) -> dict[tuple, dict]:
    """(card id, printing) -> a row to draw each chase pocket with: name, number, set name, picture, chase."""
    from .inventory import VARIANTS
    keys = {(r["card_id"], r["variant"]) for r in spots.values() if is_chase(r)}
    out = {}
    for card_id, variant in keys:
        row = conn.execute("SELECT c.id AS card_id, c.name, c.number, c.image_url, c.twin_name, s.name AS set_name "
                           "FROM cards c LEFT JOIN sets s ON s.set_id = c.set_id WHERE c.id = ?", (card_id,)).fetchone()
        if row:
            out[(card_id, variant)] = dict(row, variant=variant, variant_label=VARIANTS.get(variant, variant), chase=True,
                                           inventory_id=None)
    return out


def side(page: int, count: int, first_side: str) -> dict:
    """Where page `page` (from 1) of `count` sits in a real binder: its side, sheet and spread.
    Page 1 on the right (most binders) means it faces the inside cover alone."""
    if first_side == "left":
        here, sheet, spread, spreads = ("left" if page % 2 else "right"), page // 2 + 1, (page + 1) // 2, (count + 1) // 2
    else:
        here, sheet, spread, spreads = ("right" if page % 2 else "left"), (page + 1) // 2, page // 2 + 1, count // 2 + 1
    return {"side": here, "sheet": sheet, "spread": spread, "spreads": spreads}


def lay_out(conn: sqlite3.Connection, collection_id: int, binder_id: int, order: list[int], scope: str = "all",
            keep_chases: bool = True, section: dict | None = None, label: str = "") -> str:
    """Lay out: fill pockets once, in `order` (one inventory id a copy, already sorted). scope 'all' lays out
    every card from the first pocket (chase pockets stay put unless keep_chases is off, when they go); 'waiting'
    puts only Not placed yet into the empty pockets; 'section' re-orders the cards inside one section's pockets.
    The binder is in My order after. Returns the Undo text."""
    _check(conn, collection_id, binder_id)
    before = rows(conn, binder_id)
    if scope == "waiting":
        text = fill(conn, collection_id, binder_id, "gaps", order)
    else:
        spots = dict(before)
        if scope == "section" and section:
            lo, hi = section["first_pocket"], section["first_pocket"] + section["pockets"]
            inside = [p for p in sorted(spots) if lo <= p < hi and _is_card(spots[p])]
            here = {spots[p]["inventory_id"] for p in inside}
            mine = [spots.pop(p)["inventory_id"] for p in inside]
            queue = [i for i in order if i in here]
            for i in mine:  # copies the order didn't name keep their turn at the end
                if queue.count(i) < mine.count(i):
                    queue.append(i)
            queue = _fit(queue, mine)
            at = lo
        else:
            spots = {p: r for p, r in spots.items() if r.get("picture_id") is not None or (is_chase(r) and keep_chases)}
            room = held(conn, binder_id)
            queue = []
            for i in order:
                if room.get(i, 0) > 0:
                    queue.append(i)
                    room[i] -= 1
            at = 0
        for inventory_id in queue:
            while at in spots:
                at += 1
            spots[at] = _card(inventory_id)
        n = len(queue)
        text = _change(conn, binder_id, before, spots, label or f"Laid out {n} card{'s' if n != 1 else ''}")
    conn.execute("UPDATE binders SET sort = 'mine' WHERE id = ?", (binder_id,))
    conn.commit()
    return text


def _fit(queue: list[int], have: list[int]) -> list[int]:
    """queue cut to exactly the copies in have (a line appears as often as it does there)."""
    left = {}
    for i in have:
        left[i] = left.get(i, 0) + 1
    out = []
    for i in queue:
        if left.get(i, 0) > 0:
            out.append(i)
            left[i] -= 1
    return out


def spread_start(page: int, first_side: str) -> int:
    """The first page from `page` on that is a left page, so a section starting there opens as one spread. Page 1
    is kept as asked: it is the binder's first page whichever side it is, and nothing comes before it."""
    if page == 1:
        return page
    while side(page, page, first_side)["side"] != "left":
        page += 1
    return page


MAX_SECTION_PAGES = 100  # more than any real binder holds, so a mistyped length can't make a huge binder


def last_start(reach: int, first_side: str) -> int:
    """The last page a section may start on: the last left page up to reach."""
    return reach if side(reach, reach, first_side)["side"] == "left" else reach - 1


def _check_reach(first_page: int, pages: int, reach: int | None, first_side: str | None) -> None:
    """A section starts no later than the empty spread after the last card or section (reach, the last page the
    owner sees), and covers at most MAX_SECTION_PAGES, so one typo can't add hundreds of empty pages."""
    if pages > MAX_SECTION_PAGES:
        raise ValueError(f"A section can cover up to {MAX_SECTION_PAGES} pages.")
    if reach is not None and first_page > reach:
        raise ValueError(f"Start it on page {last_start(reach, first_side or 'right')} or before, the empty spread "
                         "after your last card or section.")


class SectionClash(ValueError):
    """The pages asked for are already in other sections: the owner picks Take them or Move them along."""

    def __init__(self, names: list[str], pages: str, can_bump: bool):
        super().__init__(f"{pages} {'is' if ' and ' not in pages and ' to ' not in pages else 'are'} in {' and '.join(names)}.")
        self.names, self.pages, self.can_bump = names, pages, can_bump


def _pages_text(lo: int, hi: int, layout: int) -> str:
    """'Page 4', 'Pages 4 and 5' or 'Pages 4 to 7' for pockets lo up to (not including) hi."""
    a, b = lo // layout + 1, (hi - 1) // layout + 1
    return f"Page {a}" if a == b else f"Pages {a} and {b}" if b == a + 1 else f"Pages {a} to {b}"


def _make_room(conn: sqlite3.Connection, binder_id: int, lo: int, n: int, layout: int, first_side: str,
               overlap: str, leave_out: int | None) -> None:
    """Clear pockets lo..lo+n of other sections. With no overlap choice, a clash raises SectionClash. "take": the
    other sections give up those pages and keep the rest (one left with none goes; its cards stay put). "bump": the first section
    in the way and everything after it (sections, cards, chases, pictures) move along by whole spreads, with Undo;
    only when every section in the way starts inside the new pages, after the one being edited."""
    others = [x for x in sections(conn, binder_id) if x["id"] != leave_out]
    clash = [x for x in others if lo < x["first_pocket"] + x["pockets"] and x["first_pocket"] < lo + n]
    if not clash:
        return
    s0 = min(x["first_pocket"] for x in clash)
    mine = next((x for x in sections(conn, binder_id) if x["id"] == leave_out), None)
    can_bump = s0 >= lo and (mine is None or mine["first_pocket"] + mine["pockets"] <= s0)
    if overlap == "take":
        with db.transaction(conn):
            for x in clash:
                start, end = x["first_pocket"], x["first_pocket"] + x["pockets"]
                if start < lo:  # keep the part before the new pages
                    conn.execute("UPDATE binder_sections SET pockets = ? WHERE id = ?", (lo - start, x["id"]))
                elif end > lo + n:  # keep the part after
                    conn.execute("UPDATE binder_sections SET first_pocket = ?, pockets = ? WHERE id = ?",
                                 (lo + n, end - lo - n, x["id"]))
                else:
                    conn.execute("DELETE FROM binder_sections WHERE id = ?", (x["id"],))
        return
    if overlap == "bump" and can_bump:
        pages = -(-(lo + n - s0) // layout)
        pages += pages % 2  # whole spreads, so every page keeps its side
        shift = pages * layout
        before = rows(conn, binder_id)
        if before and max(before) + shift >= MAX_POCKET:
            raise ValueError("There's no room to move them along.")
        spots = {p + shift if p >= s0 else p: r for p, r in before.items()}
        moved = [dict(x, first_pocket=x["first_pocket"] + shift) for x in others if x["first_pocket"] >= s0]
        _change(conn, binder_id, before, spots, f"Moved {moved[0]['name']} along", moved)
        return
    raise SectionClash([x["name"] for x in clash], _pages_text(max(lo, s0), min(lo + n, max(x["first_pocket"] + x["pockets"] for x in clash)), layout), can_bump)


def add_section(conn: sqlite3.Connection, collection_id: int, binder_id: int, name: str, first_page: int, pages: int,
                layout: int, first_side: str | None = None, reach: int | None = None, overlap: str = "") -> None:
    """A named run of pages, which may lie past the last card. Sections can't overlap. With first_side given (the
    app always gives it), the section begins on page 1 or the next left page, so it opens as one spread. reach: the last
    page it may start on (see _check_reach)."""
    _check(conn, collection_id, binder_id)
    if first_side and first_page >= 1:
        first_page = spread_start(first_page, first_side)
    name = " ".join((name or "").split())[:40]
    if not name:
        raise ValueError("Give the section a name.")
    if first_page < 1 or pages < 1 or first_page + pages > 1000:
        raise ValueError("Pick the pages it covers.")
    _check_reach(first_page, pages, reach, first_side)
    lo, n = (first_page - 1) * layout, pages * layout
    _make_room(conn, binder_id, lo, n, layout, first_side or "right", overlap, None)
    with db.transaction(conn):
        conn.execute("INSERT INTO binder_sections (binder_id, position, name, first_pocket, pockets) VALUES "
                     "(?, (SELECT COALESCE(MAX(position), -1) + 1 FROM binder_sections WHERE binder_id = ?), ?, ?, ?)",
                     (binder_id, binder_id, name, lo, n))


def edit_section(conn: sqlite3.Connection, collection_id: int, binder_id: int, section_id: int, name: str,
                 first_page: int, pages: int, layout: int, first_side: str, reach: int | None = None,
                 overlap: str = "") -> None:
    """Rename a section and set the pages it covers. It starts on page 1 or the next left page, may cover pages with no
    cards yet, and is refused when it would reach into another section or start past reach; nothing else moves."""
    _check(conn, collection_id, binder_id)
    name = " ".join((name or "").split())[:40]
    if not name:
        raise ValueError("Give the section a name.")
    first_page = spread_start(max(first_page, 1), first_side)
    if pages < 1 or first_page + pages > 1000:
        raise ValueError("Pick the pages it covers.")
    _check_reach(first_page, pages, reach, first_side)
    lo, n = (first_page - 1) * layout, pages * layout
    _make_room(conn, binder_id, lo, n, layout, first_side, overlap, section_id)
    with db.transaction(conn):
        conn.execute("UPDATE binder_sections SET name = ?, first_pocket = ?, pockets = ? WHERE id = ? AND binder_id = ?",
                     (name, lo, n, section_id, binder_id))


def pages_shown(last_page: int, first_side: str) -> int:
    """How many pages the owner sees: up to the end of the spread holding last_page (the last card
    or the last section page), then one whole empty spread to carry cards onto."""
    last_page = max(last_page, 1)
    if side(last_page, last_page, first_side)["side"] == "left":
        last_page += 1
    return last_page + 2


def delete_section(conn: sqlite3.Connection, collection_id: int, binder_id: int, section_id: int) -> None:
    """The name goes; its pages and cards stay where they are."""
    _check(conn, collection_id, binder_id)
    with db.transaction(conn):
        conn.execute("DELETE FROM binder_sections WHERE id = ? AND binder_id = ?", (section_id, binder_id))


def move_section(conn: sqlite3.Connection, collection_id: int, binder_id: int, section_id: int, up: bool) -> str:
    """Swap a section, with its pages and everything in them, with the one before (up) or after it. Pages between
    the two stay between them."""
    _check(conn, collection_id, binder_id)
    secs = sections(conn, binder_id)
    i = next((n for n, sec in enumerate(secs) if sec["id"] == section_id), None)
    j = None if i is None else i - 1 if up else i + 1
    if i is None or j is None or not 0 <= j < len(secs):
        return ""
    a, b = (secs[j], secs[i]) if up else (secs[i], secs[j])  # a comes first in the binder
    a_lo, a_n, b_lo, b_n = a["first_pocket"], a["pockets"], b["first_pocket"], b["pockets"]
    mid_lo, mid_n = a_lo + a_n, b_lo - (a_lo + a_n)
    # New order of the stretch: b, then what was between, then a.
    shift = {}
    for k in range(b_n):
        shift[b_lo + k] = a_lo + k
    for k in range(mid_n):
        shift[mid_lo + k] = a_lo + b_n + k
    for k in range(a_n):
        shift[a_lo + k] = a_lo + b_n + mid_n + k
    before = rows(conn, binder_id)
    spots = {shift.get(p, p): r for p, r in before.items()}
    moved = [dict(b, first_pocket=a_lo), dict(a, first_pocket=a_lo + b_n + mid_n)]
    return _change(conn, binder_id, before, spots, f"Moved {secs[i]['name']}", moved)


# --- Chase pockets (#59 PR 4) --------------------------------------------------------------------------------------

def save_chase(conn: sqlite3.Connection, collection_id: int, binder_id: int, pocket: int, card_id: str, variant: str) -> str:
    """Save an empty pocket for one exact printing. It counts toward neither cards nor value."""
    _check(conn, collection_id, binder_id)
    if not 0 <= pocket < MAX_POCKET:
        raise ValueError("That pocket isn't in this binder.")
    if conn.execute("SELECT 1 FROM cards WHERE id = ?", (card_id,)).fetchone() is None:
        raise ValueError("That card isn't there any more.")
    before = rows(conn, binder_id)
    if pocket in before:
        raise ValueError("That pocket isn't empty any more.")
    spots = dict(before)
    spots[pocket] = spot(card_id=card_id, variant=variant or "normal")
    return _change(conn, binder_id, before, spots, "Saved the pocket for a chase")


def chase_count(conn: sqlite3.Connection, binder_id: int) -> int:
    return conn.execute("SELECT COUNT(*) FROM binder_pockets WHERE binder_id = ? AND inventory_id IS NULL AND picture_id IS NULL",
                        (binder_id,)).fetchone()[0]


def fill_chases(conn: sqlite3.Connection, collection_id: int, card_id: str, variant: str) -> int:
    """A copy of card_id in that printing just came in Not in a binder: each chase pocket waiting for it (the
    first binder on the list first, then the first pocket) takes one such copy into its binder. Copies put
    straight into a binder never come here. Returns how many pockets filled."""
    from . import binders  # binders uses this module too
    waiting = conn.execute(
        "SELECT bp.binder_id, bp.pocket FROM binder_pockets bp JOIN binders b ON b.id = bp.binder_id "
        "WHERE b.collection_id = ? AND bp.inventory_id IS NULL AND bp.picture_id IS NULL AND bp.card_id = ? AND bp.variant = ? "
        "ORDER BY b.position IS NULL, b.position, b.id, bp.pocket", (collection_id, card_id, variant)).fetchall()
    if not waiting:
        return 0
    filled = 0
    for binder_id, pocket in waiting:
        spots = binders.placement(conn, collection_id)
        line = next((r[0] for r in conn.execute(
            "SELECT id FROM inventory WHERE user_id = ? AND card_id = ? AND variant = ? ORDER BY id",
            (collection_id, card_id, variant)) if spots.get(r[0], {}).get(None, 0) > 0), None)
        if line is None:
            break
        binders.move(conn, collection_id, line, 1, binder_id, None)
        with db.transaction(conn):
            conn.execute("UPDATE binder_pockets SET inventory_id = ?, card_id = NULL, variant = NULL "
                         "WHERE binder_id = ? AND pocket = ? AND inventory_id IS NULL", (line, binder_id, pocket))
        filled += 1
    return filled


# --- Arrange pocket by pocket (#59 PR 4) ---------------------------------------------------------------------------

def guide_at(conn: sqlite3.Connection, binder_id: int) -> int:
    """The pocket the guided arrange stopped at; the first empty pocket when it hasn't started."""
    stopped = guide_stopped(conn, binder_id)
    return first_empty(conn, binder_id) if stopped is None else stopped


def guide_stopped(conn: sqlite3.Connection, binder_id: int) -> int | None:
    """The pocket the guided arrange stopped at, or None when it hasn't been used in this binder."""
    row = conn.execute("SELECT arrange_at FROM binders WHERE id = ?", (binder_id,)).fetchone()
    return row[0] if row and row[0] is not None else None


def first_empty(conn: sqlite3.Connection, binder_id: int) -> int:
    """The first pocket from page 1 with nothing in it (no card, chase or picture)."""
    used = rows(conn, binder_id)
    at = 0
    while at in used:
        at += 1
    return at


def set_guide_at(conn: sqlite3.Connection, collection_id: int, binder_id: int, at: int) -> int:
    """Save where the guided arrange is (per binder, so both logins carry on from the same pocket)."""
    _check(conn, collection_id, binder_id)
    at = max(0, min(at, MAX_POCKET - 1))
    with db.transaction(conn):
        conn.execute("UPDATE binders SET arrange_at = ? WHERE id = ?", (at, binder_id))
    return at


def where_label(pocket: int, layout: int) -> dict:
    """Page and place of a pocket in plain words: {'page': 2, 'row': 1, 'place': 'right'}."""
    cols = 2 if layout == 4 else 3
    k = pocket % layout
    places = ["left", "right"] if cols == 2 else ["left", "middle", "right"]
    return {"page": pocket // layout + 1, "row": k // cols + 1, "place": places[k % cols], "pocket": k + 1}
