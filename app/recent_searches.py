"""Find's recent searches (#120): the last searches that found something and the last set pages opened, per login,
kept in the settings table (user_prefs) like saved searches, shown on an empty Find above Recently viewed."""

import json
from urllib.parse import urlencode

KEY = "recent_searches"
KEEP = 30
SHOWN = 9  # Three rows of three
KEPT = ("q", "lang", "set", "rarity", "kind", "owned", "sort", "tag", "by")  # what a recent search remembers
KINDS = ("words", "set", "artist")


def _load(conn, user_id: int) -> list[dict]:
    row = conn.execute("SELECT value FROM user_prefs WHERE user_id = ? AND key = ?", (user_id, KEY)).fetchone()
    try:
        items = json.loads(row[0]) if row else []
    except ValueError:
        return []
    return [x for x in items if isinstance(x, dict) and x.get("href") and x.get("label")]


def _store(conn, user_id: int, items: list[dict]) -> None:
    conn.execute("INSERT INTO user_prefs (user_id, key, value) VALUES (?, ?, ?) "
                 "ON CONFLICT(user_id, key) DO UPDATE SET value = excluded.value", (user_id, KEY, json.dumps(items)))
    conn.commit()


def search_href(params: dict) -> str:
    """Find's address for a search, with only what a recent search remembers, in a fixed order (so the same
    search twice is the same address)."""
    return "/search?" + urlencode([(k, params[k]) for k in KEPT if params.get(k)])


def record(conn, user_id: int, href: str, label: str, sub: str = "", kind: str = "words") -> None:
    """A search that found something, or a set page opened: it moves to the front."""
    label = " ".join((label or "").split())[:60]
    if not href or not label:
        return
    item = {"href": href, "label": label, "sub": (sub or "")[:40], "kind": kind if kind in KINDS else "words"}
    items = _load(conn, user_id)
    if items and items[0] == item:
        return  # the same search again: nothing to write
    same = href.casefold()  # 'pikachu' and 'Pikachu' are the same search
    _store(conn, user_id, [item] + [x for x in items if x["href"].casefold() != same][:KEEP - 1])


def latest(conn, user_id: int, limit: int = SHOWN) -> list[dict]:
    """The newest recent searches first."""
    return _load(conn, user_id)[:limit]


def remove(conn, user_id: int, href: str) -> None:
    items = _load(conn, user_id)
    kept = [x for x in items if x["href"] != href]
    if len(kept) != len(items):
        _store(conn, user_id, kept)


def clear(conn, user_id: int) -> None:
    conn.execute("DELETE FROM user_prefs WHERE user_id = ? AND key = ?", (user_id, KEY))
    conn.commit()
