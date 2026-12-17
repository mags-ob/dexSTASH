"""Scan a card into a binder (#59): start at an empty pocket, take a photo of the card that goes there, and it's
placed; then the next pocket. The photo is read like any scan (its own scan batch). A copy already in this binder
is just placed, one Not in a binder moves in, one only in other binders asks "that copy or a new one", and a card
not in the stash is added. Where it is (binder, pocket, the photo being read, the tally) is kept per binder."""
import json
import sqlite3

from . import binder_pockets, binders, db, scans

TALLY = ("placed", "moved", "added", "skipped")


def _key(binder_id: int) -> str:
    return f"binder_scan:{binder_id}"


def state(conn: sqlite3.Connection, binder_id: int) -> dict | None:
    """{'batch', 'at', 'scan' (the photo being read, or None), 'tally', 'note'}, or None when not scanning."""
    row = conn.execute("SELECT value FROM app_meta WHERE key = ?", (_key(binder_id),)).fetchone()
    try:
        return json.loads(row[0]) if row else None
    except ValueError:
        return None


def _save(conn: sqlite3.Connection, binder_id: int, st: dict | None) -> None:
    with db.transaction(conn):
        if st is None:
            conn.execute("DELETE FROM app_meta WHERE key = ?", (_key(binder_id),))
        else:
            conn.execute("INSERT INTO app_meta (key, value) VALUES (?, ?) ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                         (_key(binder_id), json.dumps(st)))


def start(conn: sqlite3.Connection, collection_id: int, user_id: int, binder_id: int, at: int) -> dict:
    """Start (or go on) scanning into this binder from pocket `at`."""
    binder_pockets._check(conn, collection_id, binder_id)
    st = state(conn, binder_id)
    if st is None or scans.get_batch(conn, collection_id, st["batch"]) is None:
        batch = scans.create_batch(conn, collection_id, user_id, None, "auto")
        st = {"batch": batch, "scan": None, "tally": dict.fromkeys(TALLY, 0)}
    st.update(at=max(0, at), scan=None, note={"tag": "Ready", "head": "Scan the card in this pocket",
                                              "body": "Cards already in this binder are just placed. Nothing is added twice.",
                                              "tone": "n"})
    _save(conn, binder_id, st)
    return st


def stop(conn: sqlite3.Connection, binder_id: int) -> None:
    _save(conn, binder_id, None)


def photo_taken(conn: sqlite3.Connection, binder_id: int, scan_id: int) -> None:
    st = state(conn, binder_id)
    if st is not None:
        st["scan"], st["note"] = scan_id, None
        _save(conn, binder_id, st)


def _next_free(spots: dict, at: int) -> int:
    """The next pocket after `at` that a card can go in (a picture or a chase is stepped over)."""
    at += 1
    while at < binder_pockets.MAX_POCKET and at in spots and (spots[at].get("picture_id") is not None
                                                             or binder_pockets.is_chase(spots[at])):
        at += 1
    return at


def skip(conn: sqlite3.Connection, collection_id: int, binder_id: int) -> dict | None:
    """Skip pocket: leave it as it is and go on (a photo being read is dropped)."""
    st = state(conn, binder_id)
    if st is None:
        return None
    _drop(conn, collection_id, st)
    st["tally"]["skipped"] += 1
    st["note"] = {"tag": "Skipped", "head": "That pocket is left as it is",
                  "body": "Like an empty sleeve in the real binder.", "tone": "n"}
    st["at"] = _next_free(binder_pockets.rows(conn, binder_id), st["at"])
    _save(conn, binder_id, st)
    return st


def discard(conn: sqlite3.Connection, collection_id: int, binder_id: int) -> None:
    """Not this card: the photo is dropped and the same pocket waits for another."""
    st = state(conn, binder_id)
    if st is not None:
        _drop(conn, collection_id, st)
        st["note"] = {"tag": "Ready", "head": "Scan the card in this pocket", "body": "Try again with the card flat "
                      "and in good light.", "tone": "n"}
        _save(conn, binder_id, st)


def _drop(conn: sqlite3.Connection, collection_id: int, st: dict) -> None:
    scan = scans.get_scan(conn, collection_id, st["scan"]) if st.get("scan") else None
    if scan is not None:
        scans.skip(conn, scan)
    st["scan"] = None


def outcome(conn: sqlite3.Connection, collection_id: int, binder_id: int, scan: dict, card_id: str | None) -> dict:
    """What a matched photo means here: kind 'here' (a copy is in this binder), 'free' (one is Not in a binder),
    'other' (copies only in other binders; where names the first) or 'new' (not in the stash), with the line
    to use."""
    spots = binders.placement(conn, collection_id)
    lines = scans.owned_lines(conn, collection_id, card_id)
    for kind, wanted in (("here", binder_id), ("free", None)):
        for line in lines:
            if spots.get(line["id"], {}).get(wanted):
                return {"kind": kind, "line": line["id"], "from": wanted}
    for line in lines:
        for where, qty in spots.get(line["id"], {}).items():
            if qty and where not in (None, binder_id):
                found = binders.get(conn, collection_id, where)
                return {"kind": "other", "line": line["id"], "from": where, "where": found["name"] if found else "another binder"}
    return {"kind": "new", "line": None, "from": None}


def place(conn: sqlite3.Connection, collection_id: int, binder_id: int, line: int, from_binder: int | None,
          kind: str, name: str) -> dict:
    """Put one copy of `line` in the current pocket (from this binder: its own pocket empties, or it leaves Not
    placed yet; from elsewhere it moves in first) and go on to the next pocket. The photo is done with."""
    st = state(conn, binder_id)
    if st is None:
        raise ValueError("Scanning into this binder has stopped.")
    at = st["at"]
    spots = binder_pockets.rows(conn, binder_id)
    if spots.get(at, {}).get("inventory_id") != line:  # already sitting in this pocket: nothing to move
        pocket = None
        if from_binder == binder_id:
            waiting = binder_pockets.not_placed(conn, binder_id).get(line, 0)
            if not waiting:
                pocket = next((p for p, r in sorted(spots.items()) if r.get("inventory_id") == line), None)
        elif not binders.move(conn, collection_id, line, 1, binder_id, from_binder):
            raise ValueError("That card isn't there any more.")
        binder_pockets.place(conn, collection_id, binder_id, at, pocket=pocket, line=None if pocket is not None else line,
                             how="swap", name=name)
    if kind != "new":  # a new copy's photo was used to add it; any other is done with
        _drop(conn, collection_id, st)
    st["scan"] = None
    st["tally"]["placed"] += 1
    if kind in ("free", "other"):
        st["tally"]["moved"] += 1
    if kind == "new":
        st["tally"]["added"] += 1
    st["note"] = {"here": {"tag": "Already in this binder", "body": "Placed in this pocket. Nothing added.", "tone": "ok"},
                  "free": {"tag": "Moved from Not in a binder", "body": "Now in this binder, in its pocket.", "tone": "ok"},
                  "other": {"tag": "Moved from another binder", "body": "Out of that binder, into this pocket.", "tone": "ok"},
                  "new": {"tag": "Added to your stash", "body": "It's added and placed.", "tone": "new"}}[kind] | {"head": name}
    st["at"] = _next_free(binder_pockets.rows(conn, binder_id), at)
    _save(conn, binder_id, st)
    return st
