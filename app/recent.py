"""Recently viewed cards: the last cards each login opened (#120: per login, no longer shared by everyone on the
server), shown on an empty Find. Only the last KEEP are kept for each login."""

import sqlite3

from . import clock

KEEP = 50
SHOWN = 9  # Three rows of three


def record(conn: sqlite3.Connection, user_id: int, card_id: str, name: str | None, number: str | None,
           image_url: str | None, href: str) -> None:
    """A card page or preview was opened: it moves to the front of that login's list."""
    conn.execute("INSERT OR REPLACE INTO card_views (user_id, card_id, name, number, image_url, href, viewed_at) "
                 "VALUES (?, ?, ?, ?, ?, ?, ?)", (user_id, card_id, name or "", number or "", image_url, href, clock.now()))
    conn.execute("DELETE FROM card_views WHERE user_id = ? AND card_id NOT IN (SELECT card_id FROM card_views "
                 "WHERE user_id = ? ORDER BY viewed_at DESC, rowid DESC LIMIT ?)", (user_id, user_id, KEEP))
    conn.commit()


def latest(conn: sqlite3.Connection, user_id: int, limit: int = SHOWN) -> list[dict]:
    """The cards this login opened last, newest first."""
    return [dict(r) for r in conn.execute(
        "SELECT card_id, name, number, image_url, href FROM card_views WHERE user_id = ? "
        "ORDER BY viewed_at DESC, rowid DESC LIMIT ?", (user_id, limit))]
